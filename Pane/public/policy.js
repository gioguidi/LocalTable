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

// Compare printed tokens before financial conversion, in parallel with
// choose_reading.py. Preserve superscript notes through Unicode normalization.
const compact = s => (s || "").replace(/([⁰¹²³⁴⁵⁶⁷⁸⁹₀-₉]+)/g,"[$1]")
  .normalize("NFKC").replace(/(\d)\s+(?=\d)(?!\d{3}(?!\d))/g,"$1|")
  .replace(/\s/g,"").replace(/[−‐‑‒–—]/g,"-").replace(/’/g,"'");
const amount = s => s.replace(/^([(+\-]?)[$£€¥]/,"$1").replace(/[$£€¥](\)?)$/,"$1")
  .replace(/^\((.+)\)$/,"-$1");
const symbols = s => (s.match(/\p{Sc}/gu)||[]).join("");
function unit(s) {
  const token = (/\(([^()]+)\)$/.exec(s)?.[1] || s).toLowerCase();
  return token!=="in" && /^(?:[()+%‰$£€¥\-]+|(?:in)?(?:usd|eur|gbp|jpy|cny|cad|aud|chf|inr|[$£€¥])?(?:%|‰|bps?|pct|[kmbt]|mm|mn|bn|thousands?|millions?|billions?|trillions?)?)$/.test(token) ? token : "";
}
const markers = s => s.replace(/[^()+%‰\-]/g,"");
const digits = s => /\p{Nd}/u.test(s);

// A damaged leading glyph may obscure part of the number. A separate reader
// must confirm the plain figure, including every surviving digit in the crop.
function damagedPrefix(figure, noisy) {
  if (/^\(\)[.,]\d+$/.test(noisy)) return figure==="0"+noisy.slice(2);
  const tail = /^[OoIlP](\d{2,})$/.exec(noisy)?.[1];
  return !!tail && figure.endsWith(tail) && /^(?:\d|19|20)$/.test(figure.slice(0,-tail.length));
}
export function material(item) {
  const first = compact(item.vision), second = compact(item.second);
  if (first===second) return false;
  if (!first || !second) {
    if (!digits(first+second)) return false;
    return !!item.contested || !!item.uncertain && !item.corroborated &&
      !/^0([.,]0+)?$/.test(amount(first+second));
  }
  const left = symbols(first), right = symbols(second);
  if (left && right && left!==right) return true;
  const a = amount(first), b = amount(second);
  if (!digits(a+b)) {
    const u = unit(first), v = unit(second);
    return !!u && !!v && u!==v;
  }
  if (a===b) return false;
  if (item.contested) return true;
  if (!digits(a) || !digits(b)) return !!unit(first) || !!unit(second) || markers(a)!==markers(b);
  if (item.corroborated && !left && !right &&
      ((item.chosen===item.vision && damagedPrefix(a,b)) ||
       (item.chosen===item.second && damagedPrefix(b,a)))) return false;
  // Suffixes, annotations and fiscal periods need not parse as Excel numbers.
  return a.toLowerCase()!==b.toLowerCase() || /\d[kmbt]$/i.test(a);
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
  if (t.flags.some(material)) return ["review","The readers disagree on a figure or unit."];
  if (t.reused?.size || t.flags.some(f=>f.uncertain || f.contested)) return ["check","Yellow marks cells to check in Excel."];
  if (t.estimated) return ["check","The table layout was reconstructed."];
  return ["ready","No unresolved conflicts."];
}

// Only fixed, locally generated formats reach Excel. Never forward an HTML
// number format, CSS formula, cell style name or arbitrary text as a format.
export function numberFormat(raw, value, isPercent, places) {
  if (typeof value !== "number") return;
  const s = raw.normalize("NFKC").trim();
  const currency = s.match(/[$€£¥]/)?.[0];
  const accounting = s.includes("(") && s.includes(")");
  const digits = s.replace(/[^\d,.]/g,"");
  const decimal = /[.,](\d+)$/.exec(digits);
  const grouped = decimal?.[1].length===3 && Math.abs(value)>=1000 &&
    Number(digits.replace(/[.,]/g,""))===Math.abs(value);
  const precision = Math.min(14,isPercent ? places : grouped ? 0 : decimal?.[1].length || 0);
  const grouping = grouped || (digits.match(/[.,]/g)||[]).length>1 || /\d \d{3}(?!\d)/.test(s);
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
                         ...(table.arithmetic?.ambiguous||[]),...(table.arithmetic?.unconverted||[]),
                         ...(table.arithmetic?.mixedPercent||[])])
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
