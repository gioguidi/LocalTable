// Pure import decisions, shared by the sidebar and its offline tests.
const label = s => typeof s === "string" && s.length >= 3 && s.length <= 80 &&
  /^\p{L}[\p{L}\p{M} .,'’()&/-]*$/u.test(s);
const header = s => (s || "").trim().toLocaleLowerCase();
const coordinate = (r,c) => r+":"+c;
const directNames = {pdf:"PDF text", html:"HTML table", tsv:"Copied cells"};
export function sourceName(table) {
  return directNames[table.source] || (table.fallback ? "Image fallback" : "Image recognition");
}

// Corrections are opt-in and scoped to this pane. Never learn numeric entries,
// a series of unrelated keystrokes, or anything from a structured import.
export class Corrections {
  entries = new Map();
  clear() { this.entries.clear(); }
  capture(table) {
    if (table.source || table.fallback) return;
    table.originalLabels = new Map();
    table.reused = new Set();
    table.cells.forEach((row,r) => row.forEach((s,c) => {
      if (!r || !label(s) || !label(table.cells[0][c])) return;
      const key = JSON.stringify([header(table.cells[0][c]),c,s]);
      const pos = coordinate(r,c);
      table.originalLabels.set(pos,key);
      if (this.entries.has(key)) {
        // A spelling correction must never clear failed totals or close-up warnings.
        row[c] = this.entries.get(key);
        table.reused.add(pos);
      }
    }));
  }
  learn(tables) {
    for (const table of tables) {
      for (const [pos,key] of table.originalLabels || []) {
        if (!table.edited?.has(pos)) continue;
        const [r,c] = pos.split(":").map(Number);
        const now = table.cells[r][c].trim();
        if (!label(now) || JSON.parse(key)[2] === now) this.entries.delete(key);
        else this.entries.set(key,now);
        if (this.entries.size > 100) this.entries.delete(this.entries.keys().next().value);
      }
    }
  }
}

// Compare the original readings, independently of the retry's confidence.
// Never parse a figure into a float here. Separators and leading zeros matter.
const compact = s => (s || "").normalize("NFKC").replace(/\s/g,"")
  .replace(/[−‐‑‒–—]/g,"-").replace(/’/g,"'");
const amount = s => s.replace(/[$£€¥]/g,"").replace(/^\((.+)\)$/,"-$1");
const numeric = s => /^(?:[A-Z]{3})?[+-]?(?:\d[\d.,']*|[.,]\d+)(?:E[+-]?\d+|[%‰×XKMBT]|MM|BN|BPS?)?$/i.test(s);
const markers = s => s.replace(/\(\)/g,"").replace(/[^()+%‰\-]/g,"");
function material(item) {
  const first = compact(item.vision), second = compact(item.second);
  const a = amount(first), b = amount(second);
  if (!/\d/.test(a+b)) return false;
  const left = first.match(/[$£€¥]/)?.[0], right = second.match(/[$£€¥]/)?.[0];
  if (left && right && left!==right) return true;
  if (a===b) return false;
  if (item.contested) return true;
  if (!a || !b) return item.uncertain && !item.corroborated && !/^0([.,]0+)?$/.test(a+b);
  if (/^[-+%‰]+$/.test(a) || /^[-+%‰]+$/.test(b)) return true;
  const figureA = numeric(a), figureB = numeric(b);
  if (figureA && figureB) return true;
  if (figureA || figureB) {
    if (markers(a)!==markers(b)) return true;
    // A separate reader may confirm an amount over a garbled token, but
    // never waive a different plausible figure or a missing sign or unit.
    const confirmed = item.corroborated && item.chosen===(figureA ? item.vision : item.second);
    return !confirmed && /\d/.test(figureA ? b : a);
  }
  return item.uncertain && /\d/.test(a) && /\d/.test(b);
}
export function assessment(t) {
  if (t.skippedPages?.length) return ["review","Skipped PDF pages "+t.skippedPages.join(", ")+". Check the source file."];
  if (t.arithmetic?.different) return ["review","A check exceeds the rounding allowance."];
  if (t.arithmetic?.caution?.length) return ["review","A close-up conflicts with the original readings."];
  if (t.source === "pdf") return ["check","Check the PDF column alignment."];
  if (t.source === "tsv" || t.source === "html") return ["ready","Copied directly from the table."];
  if ((t.estimated && !t.recovered) || t.fallback) return ["review","Only an estimated layout is available."];
  if (t.checkStatus !== "complete" || t.checked + t.masks.size !== t.cells.length*t.cells[0].length ||
      t.flags.some(f=>!f.decided)) return ["review","Some cells could not be checked."];
  if (t.flags.some(material)) return ["review","The readers disagree on a figure."];
  if (t.reused?.size || t.flags.some(f=>f.uncertain || f.contested)) return ["check","Yellow marks cells to check in Excel."];
  if (t.estimated) return ["check","The table layout was reconstructed."];
  return ["ready","No unresolved conflicts."];
}

// Only fixed, locally generated formats reach Excel. Never forward an HTML
// number format, CSS formula, cell style name or arbitrary text as a format.
export function numberFormat(raw, value, isPercent, places) {
  if (typeof value !== "number") return;
  const s = raw.normalize("NFKC").trim();
  const currency = s.match(/[$€£]/)?.[0];
  const accounting = s.includes("(") && s.includes(")");
  const digits = s.replace(/[^\d,.]/g,"");
  const decimal = /[.,](\d+)$/.exec(digits);
  const grouped = decimal?.[1].length===3 && Math.abs(value)>=1000 &&
    Number(digits.replace(/[.,]/g,""))===Math.abs(value);
  const precision = Math.min(14,isPercent ? places : grouped ? 0 : decimal?.[1].length || 0);
  const grouping = grouped || (digits.match(/[.,]/g)||[]).length>1;
  if (!currency && !accounting && !precision && !grouping && !isPercent) return;
  const format = (currency ? '"'+currency+'"' : "") + (grouping ? "#,##0" : "0") +
    (precision ? "."+"0".repeat(precision) : "") + (isPercent ? "%" : "");
  return accounting ? format+";("+format+")" : format;
}

export function decorate(data,sources,formatting,fit) {
  const styles=[], highlights=[], widths=Array(data.values[0].length).fill(52);
  let offset=0;
  for (const table of sources) {
    const marked = new Set([...table.flags.filter(f=>f.uncertain || f.contested || material(f)).map(f=>f.key),
      ...(table.reused || [])]);
    for (const [r,c] of [...(table.arithmetic?.issues||[]),...(table.arithmetic?.caution||[]),
                         ...(table.arithmetic?.ambiguous||[])])
      marked.add(coordinate(r,c));
    const mapped = new Map((table.styles||[]).map(s=>[coordinate(s.r,s.c),s]));
    const head = table.cells.length>1 && table.cells[0].every(v=>
      !v.trim() || /[A-Za-z]/.test(v) || /^(19|20)\d\d$/.test(v.trim()));
    table.cells.forEach((row,r)=>{
      const total = /^(?:grand total|subtotal|total|totale|subtotale)\b/i.test(row[0].trim());
      row.forEach((raw,c)=>{
        const key = coordinate(r,c), rr=r+offset;
        if (table.masks.has(key)) return;
        const value = data.values[rr][c];
        if (marked.has(key)) highlights.push({r:rr,c});
        if (!formatting) return;
        const style = {...mapped.get(key), r:rr,c};
        if ((r===0 && head) || total) style.bold=true;
        if (total && !style.top) style.top="single";
        const format=numberFormat(raw,value,data.percent[rr][c],data.percentDigits?.[rr]?.[c] ?? 2);
        if (format) style.numFormat=format;
        if (Object.keys(style).length>2) styles.push(style);
        widths[c]=Math.min(270,Math.max(widths[c],16+raw.length*(style.bold ? 7 : 6.5)+10*(style.indent||0)));
      });
    });
    offset+=table.cells.length+1;
  }
  if (styles.length) data.styles=styles;
  if (formatting && fit) data.widths=widths.map(Math.ceil);
  if (highlights.length) data.highlights=highlights;
  return data;
}
