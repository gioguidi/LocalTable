// Each request uses the original File object. Neither the helper nor the
// sidebar needs a file path, an upload cache, or a cross-request session.
export function selectedPages(text, count) {
  if (!Number.isInteger(count) || count < 1 || count > 1_000_000)
    throw new Error("Choose a readable PDF.");
  const pages = new Set();
  const invalid = new Error("Use page numbers from 1 to "+count+", e.g., 1, 3-5.");
  if (text.length > 128) throw invalid;
  for (const token of text.split(",")) {
    const match = /^\s*(\d{1,7})(?:\s*[-–]\s*(\d{1,7}))?\s*$/.exec(token);
    if (!match) throw invalid;
    const a=Number(match[1]), b=Number(match[2] ?? a);
    if (a < 1 || b < a || b > count) throw invalid;
    for (let i=a;i<=b;i++) {
      pages.add(i);
      if (pages.size>20) throw new Error("Select up to 20 pages at a time.");
    }
  }
  return Array.from(pages).sort((a,b)=>a-b);
}

// Join only on explicit request. Do not infer that two unrelated tables are
// continuations just because they have the same width or first data row.
function header(table) {
  if (table.cells.length < 2 || table.cells[0].length < 2 ||
      table.layoutWarning || table.titleOption != null || table.reviewRow != null || table.reviewLastRow != null || table.fallback ||
      table.arithmetic?.caution?.some(([r])=>r===0) ||
      table.redacted?.some(k=>k.startsWith("0:")) ||
      Object.keys(table.decisions || {}).some(k=>k.startsWith("0:"))) return null;
  const first=table.cells[0];
  if (table.source==="pdf-ocr" && first.some((v,c)=>v!==table.checks?.[0]?.[c])) return null;
  const names = first.map(s=>s.trim().replace(/\s+/g," "));
  const filled = names.filter(Boolean);
  if (new Set(filled).size!==filled.length || filled.length<2 ||
      !table.cells.slice(1).some(row=>row.slice(1).some(v=>/\d/.test(v)))) return null;
  // Even a string beginning with a word can be an amount ("CHF 25.34").
  // A year-like value in the body may simply represent 2,023 units.
  if (filled.some(v=>/\p{N}/u.test(v))) {
    const years=names.slice(1);
    if (!/^(?:year|fiscal year|period|item|description|anno|esercizio|année|jahr|año)?$/iu.test(names[0])
        || years.length<2 || !years.every(y=>/^(?:19|20)\d\d$/.test(y))
        || !years.slice(1).every((y,i)=>Math.abs(+y-Number(years[i]))===1)) return null;
  } else if (!filled.every(v=>/\p{L}/u.test(v) && !/\p{Sc}/u.test(v)) ||
      !filled.some(v=>/^(?:item|account|year|amount|description|category|name|price|quantity|units|total|date|product|region|balance|descrizione|voce|importo|saldo|montant|betrag|importe|cantidad|valor)$/iu.test(v))) return null;
  return JSON.stringify(names);
}
function appendRows(target, next) {
  const by=target.cells.length-1;
  function rekey(key) {
    const [r,c]=key.split(":");
    return (Number(r)+by)+":"+c;
  }
  target.rowsByPage.push({page:next.page, start:by+1});
  if (target.source==="pdf-ocr" && next.checkStatus==="partial") target.checkStatus="partial";
  for (const field of ["cells","checks"]) {
    if (field==="checks" && !target.checks && !next.checks) continue;
    target[field] = (target[field] || Array(by+1).fill(null)).concat(
      next[field]?.slice(1) ?? Array(next.cells.length-1).fill(null));
  }
  for (const field of ["decisions","snippets"]) {
    for (const [key,value] of Object.entries(next[field] || {})) {
      if (!key.startsWith("0:")) (target[field] ??= {})[rekey(key)] = value;
    }
  }
  for (const key of next.redacted || []) (target.redacted ??= []).push(rekey(key));
  for (const s of next.styles || []) if (s.r>0) (target.styles ??= []).push({...s,r:s.r+by});
  target.thirdChecks=(target.thirdChecks || 0)+(next.thirdChecks || 0);
  target.thirdReaderWarning ||= next.thirdReaderWarning;
  // Validate the new table as a whole. Retain independent image warnings.
  const caution = (target.arithmetic?.caution || []).concat(
    (next.arithmetic?.caution || []).filter(([r])=>r>0).map(([r,c])=>[r+by,c]));
  target.arithmetic={caution};
}

// Only consecutive pages with one unambiguous table can form a continuation.
// Preserve page provenance for every row, even when the header is removed.
export function collectPages(results, join) {
  const tables=[], skippedPages=[], pagePreviews={};
  let previous=null, lastHeader=null;
  for (const result of results) {
    const {page,preview} = result;
    if (!result.tables.length || result.skippedPages?.length) {
      skippedPages.push(page);
      previous=null;
      continue;
    }
    if (typeof preview==="string" && preview.startsWith("data:image/png;base64,")) pagePreviews[page]=preview;
    const single=join && result.tables.length===1;
    for (const t of result.tables) {
      t.page=page;
      t.thirdReaderWarning ||= result.thirdReaderWarning;
      const match=single && header(t);
      if (match && match===lastHeader && previous?.source===t.source &&
          previous.rowsByPage.at(-1).page===page-1) {
        appendRows(previous,t);
      } else {
        t.rowsByPage=[{page,start:0}];
        tables.push(t);
        previous=single ? t : null;
        lastHeader=match;
      }
    }
  }
  if (!tables.length) {
    const preparing = results.find(page=>page.visionPreparing===true);
    throw new Error(preparing?.skipReason || "No tables found on the selected pages. Try a closer crop.");
  }
  for (const t of tables) t.skippedPages=skippedPages;
  return {tables,skippedPages,pagePreviews};
}

// Keep each page within its own recognition deadline and cap the combined preview.
export async function readPages(plan,signal,readSource,onPage) {
  const results=[];
  let cells=0, imageBytes=0;
  for (const [i,page] of plan.numbers.entries()) {
    if (signal.aborted) throw new Error("Recognition canceled.");
    onPage(page,i+1,plan.numbers.length);
    const result=await readSource({kind:"pdfPage",file:plan.file,page},signal)
      .catch(error=>{ throw new Error("Page "+page+". "+error.message); });
    if (result.page!==page || result.pageCount!==plan.count || !Array.isArray(result.tables))
      throw new Error("Couldn’t verify this PDF page. Reopen the file.");
    imageBytes+=(result.preview?.length || 0);
    for (const t of result.tables) {
      cells+=t.cells.reduce((sum,row)=>sum+row.length,0);
      imageBytes+=Object.values(t.snippets || {}).reduce((sum,s)=>sum+s.length,0);
      imageBytes+=t.reviewRowCrop?.length || 0;
      imageBytes+=t.reviewLastRowCrop?.length || 0;
    }
    if (cells>30000 || imageBytes>48_000_000)
      throw new Error("Select fewer pages to stay within the table and preview limits.");
    results.push(result);
  }
  return collectPages(results,plan.join);
}
