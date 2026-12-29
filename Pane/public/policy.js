// Pure import decisions, shared by the sidebar and its offline tests.
const label = s => typeof s === "string" && s.length >= 3 && s.length <= 80 &&
  /^\p{L}[\p{L}\p{M} .,'’()&/-]*$/u.test(s);
const header = s => (s || "").trim().toLocaleLowerCase();
const coordinate = (r,c) => r+":"+c;
// Keep the supported currency codes in sync with finance._ISO.
const iso = "(?:USD|EUR|GBP|JPY|CNY|CAD|AUD|CHF|INR|HKD|NZD|SGD|SEK|NOK|DKK|MXN|BRL|ZAR|PLN|CZK|HUF|RON|KRW|RUB)";
const scale = "(?:bps?|pct|[kmbt]|mm|mn|bn|thousands?|millions?|billions?|trillions?)";
const unitWords = new RegExp("\\b(?:"+iso+scale+"?|"+scale+")\\b|R\\$|[%‰\\p{Sc}]","giu");
const unitHeader = /\b(?:currenc(?:y|ies)|ccy|units?|scale|exchange rates?|basis points?|percent(?:age)?s?|dollars?|euros?|pounds?|sterling|yen|yuan|rupees?|francs?|valut[ae]|divis[ae]|unità|migliaia|milion[ei]|miliard[io]|percentual[ei]|mln|mld|bln)(?!\p{L})/iu;
function correctable(s) {
  if (!label(s)) return false;
  const normalized=s.normalize("NFKC");
  return !unitHeader.test(normalized) && !normalized.match(unitWords);
}
const directNames = {pdf:"PDF text", "pdf-ocr":"Scanned PDF", html:"HTML table", tsv:"Copied cells"};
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
      if (!r || !correctable(s) || !correctable(table.cells[0][c])) return;
      const key = JSON.stringify([header(table.cells[0][c]),c,s]);
      const pos = coordinate(r,c);
      table.originalLabels.set(pos,key);
      if (correctable(this.entries.get(key))) {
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
        const [originalHeader,,original]=JSON.parse(key);
        const currentHeader=table.cells[0][c];
        if (!correctable(original) || !correctable(now) || !correctable(originalHeader) ||
            !correctable(currentHeader) || header(currentHeader)!==originalHeader || original===now)
          this.entries.delete(key);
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
const currencyToken = "(?:R\\$|\\p{Sc}|"+iso+")";
const unitToken = new RegExp("^(?:[()+%‰\\p{Sc}-]+|(?:in)?"+currencyToken+"?(?:%|‰|"+scale+")?)$","iu");
function unit(s) {
  const token = (/\(([^()]+)\)$/.exec(s)?.[1] || s).toLowerCase();
  return token!=="in" && unitToken.test(token) ? token : "";
}
const digits = s => /\p{Nd}/u.test(s);
const headingUnits = raw => (raw.normalize("NFKC").match(unitWords)||[]).join(" ").toLowerCase();

// A damaged leading glyph may obscure part of the number. A separate reader
// must confirm the plain figure, including every surviving digit in the crop.
function damagedPrefix(figure, noisy) {
  if (/^\(\)[.,]\d+$/.test(noisy)) return figure==="0"+noisy.slice(2);
  const tail = /^[OoIlP](\d{2,})$/.exec(noisy)?.[1];
  return !!tail && figure.endsWith(tail) && /^(?:\d|19|20)$/.test(figure.slice(0,-tail.length));
}
export function material(item) {
  const first = compact(item.vision), second = compact(item.second);
  // When OCR flagged a gap next to punctuation, defer to the typed
  // amount check in equivalentAmount() before calling it cosmetic.
  if (first===second) return item.uncertain===true &&
    [item.vision,item.second].some(s=>/\d [.,]\d|\d[.,] \d|\d %/.test(s));
  if (!first || !second) {
    if (!digits(first+second)) return !/^-+$/.test(first+second) &&
      (!!unit(first+second) || /\p{L}/u.test(first+second));
    // Blank and zero have different worksheet meanings. Neither a confidence
    // flag nor a retry count supplies a missing second reading.
    return !!item.contested || compact(item.chosen)!==first+second || item.corroborated!==true;
  }
  const left = symbols(first), right = symbols(second);
  // Equivalent digits don't justify dropping the only printed currency.
  if (left!==right && ((left && right) || symbols(compact(item.chosen))!==(left || right))) return true;
  const a = amount(first), b = amount(second);
  if (!digits(a+b)) {
    const u = unit(first), v = unit(second);
    return u!==v || headingUnits(item.vision)!==headingUnits(item.second);
  }
  if (a===b) return false;
  if (item.contested) return true;
  if (!digits(a) || !digits(b)) return true;
  if (item.corroborated && !left && !right &&
      ((item.chosen===item.vision && damagedPrefix(a,b)) ||
       (item.chosen===item.second && damagedPrefix(b,a)))) return false;
  // Suffixes, annotations and fiscal periods need not parse as Excel numbers.
  return a.toLowerCase()!==b.toLowerCase() || /\d[kmbt]$/i.test(a);
}

// Read evidence only for the actual selected cell. Never use a previous
// decision after editing or let the number of retries stand in for agreement.
function confirmed(t,r,c) {
  const key=coordinate(r,c), decision=t.decisions?.[key];
  return !!decision && !decision.contested && !decision.reviewConflict && !decision.targetedRetry &&
    !t.edited?.has(key) && decision.value===t.cells[r][c] && (decision.cropConfirmed===true || decision.corroborated===true);
}

// Keep the original disagreement available. A separate resolution belongs
// to this draft and conversion only, never to a saved OCR decision.
export function needsReview(f) {
  return f.numberWarning===true || f.labelWarning===true || (!f.resolution &&
    Boolean(f.decided===false || f.uncertain || f.contested || material(f)));
}

// Stable order for worksheet highlights and for the key that binds a
// manual confirmation to the same warning categories and coordinates.
export const numericWarnings = Object.freeze([
  "issues","caution","ambiguous","unconverted","mixedPercent","mixedCurrency","scaleRisk","groupingReview"
]);

// A header like "2024 2023" or a pair like "4,071 2,653" can mean two
// columns collapsed into one. Only in such a column also call out "247 361",
// which by itself could legitimately be a single space-grouped amount.
export function joinedAmounts(table) {
  if (table.source && table.source!=="pdf-ocr") return [];
  const pairs=[], suspect=new Set();
  table.cells.forEach((row,r)=>row.forEach((raw,c)=>{
    if (raw.length>64 || !/\s/.test(raw) || table.masks.has(coordinate(r,c))) return;
    const parts=raw.trim().replace(/(\p{Sc})\s+/gu,"$1").split(/\s+/);
    if (parts.length!==2 || !parts.every(s=>/^[+−(\-]?\p{Sc}?\d+(?:[.,]\d+)*%?\)?$/u.test(s))) return;
    pairs.push([r,c]);
    // A missing decimal mark may also produce a one- or two-digit tail.
    const [first,second]=parts;
    const grouped=/^[+−(\-]?\p{Sc}?\d{1,3}$/u.test(first) && /^\d{3}(?:[.,]\d+)?%?\)?$/.test(second);
    if (!grouped && !/^\d{1,2}$/.test(second)) suspect.add(c);
  }));
  return pairs.filter(([,c])=>suspect.has(c));
}

export function warningCells(report,joined=[]) {
  const cells=new Set(joined.map(([r,c])=>coordinate(r,c)));
  for (const key of numericWarnings)
    for (const [r,c] of report?.[key] || []) cells.add(coordinate(r,c));
  return cells;
}

const groupedInteger = /^(?:\$ ?)?(?:[1-9]\d{0,2}(?:,\d{3}){1,4}|\([1-9]\d{0,2}(?:,\d{3}){1,4}\))$/;
const signedAmount = raw => Number(raw.replace(/^\$ ?/,"").replaceAll(",","").replace(/^\((.+)\)$/,"-$1"));

function unchangedReading(t,f,allowGridlineRetry=false) {
  const {r,c,key,vision,second,chosen} = f, decision = t.decisions?.[key];
  return f.decided && c>0 && key===coordinate(r,c) && !t.source && !t.fallback &&
    !t.thirdReaderWarning && (t.checkStatus==="complete" || t.checkStatus==="partial") &&
    !t.edited?.has(key) && !t.masks.has(key) && !f.contested && !decision?.contested &&
    !decision?.reviewConflict && !decision?.separatorRetry && !decision?.signRetry &&
    (allowGridlineRetry || !decision?.targetedRetry) && decision?.value===chosen && (chosen===vision || chosen===second) &&
    chosen===t.cells[r]?.[c] && second===t.checks?.[r]?.[c];
}

// An additional crop only supports the exact string that was reread. Two
// passes by Tesseract are still one reader. Require Vision or PP-OCRv5 to
// agree as well, and never accept a stale confirmation after an edit.
function repeatedReading(t,f) {
  const {r,c,key,chosen,vision,second}=f, d=t.decisions?.[key];
  return !!chosen && f.decided && c>0 && key===coordinate(r,c) && !t.source && !t.fallback &&
    !t.thirdReaderWarning && !t.masks.has(key) && !t.edited?.size && !t.reused?.size &&
    (chosen===vision || chosen===second) && t.cells[r]?.[c]===chosen && t.checks?.[r]?.[c]===second &&
    d?.value===chosen && !d.reviewConflict && !d.signRetry && !d.targetedRetry && d.cropRepeat===chosen &&
    (chosen===vision || d.crossCheck===chosen || d.corroborated===true);
}

function uniformGroups(chosen,other) {
  const a=chosen.replace(/^\$ /,"$"), b=other.replace(/^\$ /,"$");
  return b===a.replaceAll(",",".") || b===a.replaceAll(",","") ||
    b===a.replaceAll(","," ");
}

function groupingCandidate(t,f) {
  const {chosen,vision,second}=f;
  if (!unchangedReading(t,f) || chosen!==vision || !groupedInteger.test(chosen) ||
      t.decisions[f.key].corroborated!==true) return false;
  // Only a uniform convention may differ. Mixed groups can contain
  // a real decimal suffix in either locale, even with space grouping.
  return uniformGroups(chosen,second);
}

// A detached currency symbol can survive on just one reading. Count the
// pair as a *peer* only if the chosen amount keeps it and every digit,
// separator and sign already matched. Never clear a currency disagreement.
function dollarPeer(t,f) {
  if (!unchangedReading(t,f) || needsReview(f) || !f.chosen.startsWith("$")) return false;
  const other=f.chosen===f.vision ? f.second : f.vision;
  return other.replace(/^\$ ?/,"")===f.chosen.replace(/^\$ ?/,"");
}

// Small type can turn a trailing 1 into a bracket. Only consider the
// intact, independently repeated amount. Reject any other printed digit,
// currency, sign, date, footnote or plausible alternate number.
function clippedOne(t,f) {
  const {r,c,key,chosen,vision,second}=f;
  if (!unchangedReading(t,f) || t.decisions[key].corroborated!==true ||
      !r || chosen!==vision || !/^(?:[1-9]\d1|[1-9]\d{0,2}(?:,\d{3}){0,3},\d\d1)$/.test(chosen) ||
      !(second.endsWith("]") || (second.endsWith("|") && t.decisions[key].cropConfirmed===true))) return false;
  const partial=second.slice(0,-1).replace(/ $/,"");
  if (partial!==chosen.slice(0,-1)) return false;
  const row=t.cells[r];
  return correctable(row[0]) && !/\b(?:code|no|id|account|year|date|per|number|sku)\b/i.test(row[0]) &&
    [c-1,c+1].some(i=>i>0 && (/^(?:[1-9]\d{0,2}|\([1-9]\d{0,2}\))$/.test(row[i]) || groupedInteger.test(row[i])) &&
      row[i]===t.checks[r][i] && !t.edited?.has(coordinate(r,i)) && !t.masks.has(coordinate(r,i)));
}

// For exact equations only, recognize amounts with the same explicit
// decimal digits but missing thousands punctuation, or a clipped closing
// parenthesis. Both openings must still be present. Never synthesize a sign
// or use the equation's result as the proposed value.
function balancedAmount(t,f) {
  if (!unchangedReading(t,f) || t.edited?.size || t.masks.size || t.checkStatus!=="complete" ||
      t.decisions[f.key].corroborated!==true) return;
  const {vision,second,chosen}=f, other=chosen===vision ? second : vision;
  if (chosen.length>24 || other.length>24) return;
  const negative=chosen.startsWith("(");
  if (negative!==chosen.endsWith(")")) return;
  const decimal=/([.,])\d{1,2}\)?$/.exec(chosen)?.[1];
  const group=decimal==="," ? "." : ",";
  const clipped=negative && other===chosen.slice(0,-1);
  // 1,234.50 vs 1234.50 or 1.234.50. A malformed second decimal
  // additionally needs a matching crop. Never move the decimal itself.
  const grouped=decimal && chosen.includes(group) &&
    (chosen.replaceAll(group,"")===other ||
     (t.decisions[f.key].cropConfirmed && chosen.replaceAll(group,decimal)===other));
  if (!clipped && !grouped) return;
  const printed=decimal==="," ? chosen.replace(/[.,]/g,s=>s==="," ? "." : ",") : chosen;
  const amount=printed.replace(/^\(?[$€£]?/,"").replace(/\)$/,"");
  if (!/^(?:0|[1-9]\d{0,11}|[1-9]\d{0,2}(?:,\d{3}){1,3})(?:\.\d{1,2})?$/.test(amount)) return;
  return (negative ? -1 : 1)*Number(amount.replaceAll(",",""));
}

function sameLabel(t,f) {
  // Printed dot leaders often extend past the last word of a row label.
  // Keep every word. A period read as a comma before the next word is
  // cosmetic only in plain labels with no figures or units.
  if (f.c!==0 || !f.decided || f.contested || t.decisions?.[f.key]?.separatorRetry ||
      !correctable(f.vision) || !correctable(f.second) || material(f)) return false;
  const text = s => s.trim().replace(/[. ]+$/,"").replace(/\.(?= )/g,",").toLowerCase();
  return text(f.vision).length>=3 && text(f.vision)===text(f.second);
}

// A second crop can repeat a spelling mistake or drop a diacritic.
// Keep changed words visible unless a third reader agrees, or the
// original spelling is stable on both the page and the isolated crop.
function unsupportedLabel(t,f) {
  // Any cell may contain a label, including abbreviations too short to
  // learn as corrections. Keep figures and unit conflicts on their own path.
  if (!f.vision || !f.second || digits(f.vision) || digits(f.second) || material(f)) return false;
  const letters=s=>s.normalize("NFC").toLowerCase().replace(/[^\p{L}\p{M}]/gu,"");
  const first=letters(f.vision), second=letters(f.second);
  if (!first || !second || first===second) return false;
  const d=t.decisions?.[f.key];
  return !d || !f.decided || f.contested || d.value!==f.chosen || t.cells[f.r]?.[f.c]!==f.chosen ||
    !(d.corroborated===true || (f.chosen===f.vision && d.cropConfirmed===true));
}

// A trailing comma or period on a month and day is cosmetic. Only
// authorize identical dates in a header, never a missing year or a
// different day, even if another reader prefers the selected label.
const monthDay=/^(?:(?:fiscal )?years? ended )?(?:january|february|march|april|may|june|july|august|september|october|november|december) (?:0?[1-9]|[12]\d|3[01])$/i;
function sameDate(t,f) {
  if (f.r>1 || !f.decided || t.edited?.has(f.key) || t.decisions?.[f.key]?.separatorRetry ||
      t.cells[f.r]?.[f.c]!==f.chosen || t.checks?.[f.r]?.[f.c]!==f.second) return false;
  const normalize=s=>s.replace(/[.,]$/,"").toLowerCase();
  const date=normalize(f.vision);
  return monthDay.test(date) && date===normalize(f.second);
}

// A superscript reference can look like stray quotation marks in the
// second crop. Keep it highlighted. It can only become a nonblocking
// label check when every visible amount in the row balances exactly.
function footnoteLabel(t,f,exact) {
  if (f.c!==0 || !f.r || !f.decided || f.contested || f.chosen!==f.vision ||
      t.decisions?.[f.key]?.corroborated!==true || t.decisions[f.key].value!==f.chosen ||
      t.decisions[f.key].separatorRetry || t.cells[f.r][0]!==f.chosen ||
      t.checks[f.r]?.[0]!==f.second || !exact.size || f.vision.length>96 || f.second.length>96) return false;
  const main=/^(.+) \([1-9]\)$/.exec(f.vision)?.[1];
  if (!main || !correctable(main)) return false;
  const second=f.second.replace(/ ['"‘’“”*!)]{1,4}$/,"");
  if (main!==second.replace(/\.(?= )/g,",")) return false;
  const row=t.cells[f.r];
  return row.length>=3 && row.every((s,c)=>!c || (s && exact.has(coordinate(f.r,c))));
}

// Validate a signed, explicitly printed amount against the typed number.
// Never parse ambiguous separators as decimals here. Grouping needs
// separate, verified conversion evidence from this same table.
function typedFigure(raw,value,grouped) {
  if (!Number.isFinite(value) || !raw || raw.length>24) return false;
  const negative=raw.startsWith("(");
  if (negative!==raw.endsWith(")")) return false;
  let amount=negative ? raw.slice(1,-1) : raw;
  amount=amount.replace(/^[$€£¥] ?/,"");
  if (/(?:,\d{1,2})$/.test(amount)) amount=amount.replace(/[.,]/g,s=>s==="," ? "." : ",");
  if (amount.includes(",") && !amount.includes(".") && !grouped) return false;
  if (!/^(?:0|[1-9]\d{0,11}|[1-9]\d{0,2}(?:,\d{3}){1,3})(?:\.\d{1,2})?$/.test(amount)) return false;
  return (negative ? -1 : 1)*Number(amount.replaceAll(",",""))===value;
}

// Compare printed fixed-point amounts without guessing the locale. The
// rightmost mark must have one or two fractional digits. The integer
// part must be ungrouped or use one different mark in groups of three.
// Keep every sign, currency, trailing zero, and percent mark in the key.
const prefixUnit=new RegExp("^(?:R\\$ ?|[$€£¥₹₩₽] ?|"+iso+" )");
const suffixUnit=new RegExp("(?: ?[$€£¥₹₩₽]| "+iso+")$");
const fixedPoint=/^(0|[1-9]\d{0,11}|[1-9]\d{0,2}([.,' ])\d{3}(?:\2\d{3}){0,2})([.,])(\d{1,2})$/;
function decimalReading(raw,percent) {
  if (!raw || raw.length>32) return;
  let s=raw.replace(/[\u00a0\u2009\u202f]/g," ").replace(/’/g,"'").replace(/−/g,"-");
  const parens=s.startsWith("(") && s.endsWith(")");
  const sign=parens ? "()" : s.startsWith("-") ? "-" : "";
  if (parens) s=s.slice(1,-1);
  else if (sign) s=s.slice(1);
  if (percent!==s.endsWith("%")) return;
  if (percent) s=s.slice(0,-1);
  const prefix=percent ? "" : s.match(prefixUnit)?.[0] || "";
  const suffix=percent || prefix ? "" : s.match(suffixUnit)?.[0] || "";
  const parts=fixedPoint.exec(s.slice(prefix.length,s.length-suffix.length));
  if (!parts || parts[2]===parts[3]) return;
  const [,integer,group,point,decimal]=parts;
  const number=integer.replace(/\D/g,"")+"."+decimal;
  const value=Number((sign ? "-" : "")+number+(percent ? "e-2" : ""));
  return {value,point,group,key:sign+prefix.trim()+number+suffix.trim()+(percent ? "%" : "")};
}

function typedPercent(raw,value) {
  return /^-?(?:0|[1-9]\d{0,8})(?:[.,]\d{1,2})? ?%$/.test(raw) &&
    value===Number(raw.replace(",",".").replace(/ ?%$/,"e-2"));
}

// A single dot before three digits might separate thousands. Require
// a leading zero or an undisputed decimal typed in the same column.
function gridlineAmount(raw,value,percent,grouped,decimalColumn) {
  if (!Number.isFinite(value)) return false;
  if (percent===true) return typedPercent(raw,value);
  if (percent!==false) return false;
  if (/^[−-]\d/.test(raw)) return value<0 && typedFigure(raw.slice(1),-value,grouped);
  if (/^(?:0|[1-9]\d{0,7})\.\d{3,6}$/.test(raw))
    return !grouped && (raw.startsWith("0.") || decimalColumn) && Number(raw)===value;
  return typedFigure(raw,value,grouped);
}

// Only an unreadable crop or the exact same digits after an opening stroke.
// Never overrule a sign, unit, missing-value marker, or alternative number.
function supportedCrop(t,{r,c,chosen,second},headers,excluded,values) {
  const token=second.replace(/[|\[ ]/g,"");
  const noise=/^[A-Za-z|\[ ]{1,6}$/.test(second) && token.length<=3 && /[a-z]/.test(token) &&
    !unit(token) && !headingUnits(token) && !/^(?:na|nil|nan)$/i.test(token);
  const bracket=second==="["+chosen && /^[1-9]\d{1,7}$/.test(chosen);
  return (noise || bracket) && (headers.has(c) ||
    t.cells[r].some((s,i)=>i && i!==c && Number.isFinite(values?.[i]) && s && t.checks[r][i]===s &&
      !t.decisions[coordinate(r,i)] && !excluded.has(coordinate(r,i))));
}

// A stroke touching a digit could be a 1. Require a separate row with
// a detached line on the same side of the same column. This establishes
// the border only. Each amount needs its own independent confirmation.
function resolveGridlines(t,data,offset,grouped,excluded) {
  if (t.estimated || t.recovered || t.layoutWarning || t.edited?.size || t.masks.size) return;
  const candidates=t.flags.filter(f=>f.vision && f.second && !f.numberWarning && (!f.r || f.chosen===f.vision) &&
    (f.second.includes("|") || t.decisions?.[f.key]?.reviewRepeat) &&
    unchangedReading(t,f,true) && t.decisions[f.key].previousCheck===undefined);
  const lines=new Set(candidates.filter(f=>f.second.replace(/^\| ?| ?\|$/g,"")===f.vision));
  const left=new Map(), right=new Map(), decimal=new Map();
  const headers=new Set(), measured=new Map(), repeated=new Set();
  const disagrees=(d,value)=>[d.crossCheck,d.cropRepeat,d.reviewRepeat].some(s=>s && s!==value);
  for (const f of lines) {
    const {r,c,key,chosen,vision,second}=f, d=t.decisions[key];
    if (!r && (second.startsWith("| ") || second.endsWith(" |"))) headers.add(c);
    if (chosen!==vision) continue;
    if (second.startsWith("| ")) left.set(c,(left.get(c)||0)+1);
    if (second.endsWith(" |")) right.set(c,(right.get(c)||0)+1);
    // Both readers agree verbatim apart from a separate stroke. Require a
    // measured border on that same edge in another checked amount, too.
    if (!r || d.detachedRule!==second || d.targetedRetry || /^\d$/.test(chosen) ||
        disagrees(d,chosen) ||
        !gridlineAmount(chosen,data.values?.[r+offset]?.[c],data.percent?.[r+offset]?.[c],grouped.has(key))) continue;
    const edge=second==="| "+chosen ? "left" : second===chosen+" |" ? "right" : "";
    if (!edge) continue;
    const id=edge+c;
    if (measured.has(id)) {
      repeated.add(measured.get(id));
      repeated.add(f);
    } else measured.set(id,f);
  }
  for (const f of candidates) {
    if (!f.r || f.resolution) continue;
    const {r,c,key,chosen,second}=f, d=t.decisions[key];
    if (disagrees(d,chosen)) continue;
    // Two new crops can support a printed amount only after removing a
    // measured border. Never transfer this evidence to the insertion gate.
    const eligible=!d.reviewConflict && !d.targetedRetry && t.checkStatus==="complete" &&
      /^(?:[1-9]\d{0,7}|[1-9]\d{0,2}(?:,\d{3}){1,3})(?:\.\d{1,2})?$/.test(chosen);
    const cleanCrop=eligible && d.reviewRepeat===chosen;
    if (!lines.has(f)) {
      if (!cleanCrop || !supportedCrop(t,f,headers,excluded,data.values?.[r+offset])) continue;
    } else {
      // A second Vision pass alone cannot resolve a disagreement. For
      // detached rules, the other reader must show the same amount and
      // the same edge must be visible in a separate row.
      const repeatedEdge=eligible && d.crossCheck===chosen && !/^\d$/.test(chosen) &&
        ((second==="| "+chosen && left.get(c)>=2) || (second===chosen+" |" && right.get(c)>=2));
      if (!(d.corroborated===true || d.cropConfirmed===true || d.cropRepeat===chosen ||
            (cleanCrop && !/^\d$/.test(chosen)) || repeatedEdge || repeated.has(f))) continue;
    }
    // Retain isolated strokes, single-digit identifiers, and any retry
    // with a history of different printed digits, signs, or units.
    const attached=/^\|\S|\S\|$/.test(second);
    if (lines.has(f) && (d.targetedRetry || attached)) {
      if (t.checkStatus!=="complete" || /^\d$/.test(chosen) ||
          (second.startsWith("|") && (left.get(c)||0)<=Number(second.startsWith("| "))) ||
          (second.endsWith("|") && (right.get(c)||0)<=Number(second.endsWith(" |")))) continue;
    }
    if (/^[1-9]\d*\.\d{3,6}$/.test(chosen) && !decimal.has(c))
      decimal.set(c,t.cells.some((row,i)=>i && /^\d+\.\d{1,2}$/.test(row[c]) &&
        t.checks[i]?.[c]===row[c] && !t.decisions[coordinate(i,c)] && !excluded.has(coordinate(i,c)) &&
        data.percent?.[i+offset]?.[c]===false && data.values?.[i+offset]?.[c]===Number(row[c])));
    // Two further crops must repeat the whole amount beside a separate line.
    // A single separator before three digits still needs independent context.
    const rechecked=lines.has(f) && !attached && !d.targetedRetry &&
      t.checkStatus==="complete" && d.cropRepeat===chosen;
    const thousands=rechecked && chosen.indexOf(",")!==chosen.lastIndexOf(",");
    const precise=rechecked && /\.\d{4,6}$/.test(chosen);
    if (!gridlineAmount(chosen,data.values?.[r+offset]?.[c],data.percent?.[r+offset]?.[c],
        grouped.has(key) || thousands,decimal.get(c) || precise)) continue;
    f.gridline=true;
    f.resolution=lines.has(f) ?
      "Two readers confirm this amount. The crop differs only by a vertical line at the cell edge." :
      "Two enlarged crops match the original amount after excluding the table border.";
  }
}

function equivalentAmount(t,f,value,percent) {
  if (!unchangedReading(t,f) || !f.r || t.checkStatus!=="complete" || t.masks.size ||
      t.layoutWarning || t.edited?.size || !Number.isFinite(value)) return "";
  const d=t.decisions[f.key], chosen=f.chosen;
  if (d.previousCheck!==undefined || d.corroborated!==true) return "";
  const other=chosen===f.vision ? f.second : f.vision;
  // Two or more identical thousands marks make *both* readings
  // unambiguous. A lone separator or a mix of dots and commas never
  // qualifies. Keep the single-group rules and their peer checks below.
  if (percent===false && chosen===f.vision && chosen.length<=24 && chosen.length===other.length) {
    const commas=chosen.includes(",") ? chosen : other;
    const dots=commas===chosen ? other : chosen;
    if (groupedInteger.test(commas) && commas.indexOf(",")!==commas.lastIndexOf(",") &&
        dots===commas.replaceAll(",",".") && value===signedAmount(commas))
      return "Both readers show the same groups of three digits and the converted amount matches.";
  }
  // Percent spacing alone does not change the printed precision. The
  // converter must still have used percent scale, including for integers.
  if (percent===true && chosen!==other && typedPercent(chosen,value) &&
      chosen.replace(" %","%")===other.replace(" %","%"))
    return "The percentage and its converted scale agree.";
  const a=decimalReading(chosen,percent);
  if (!a || a.value!==value) return "";
  const b=decimalReading(other,percent);
  const repeated=d.cropConfirmed===true || d.crossCheck===chosen;
  // An enlarged crop can introduce one space next to a printed separator.
  // Never remove spaces between digits or infer missing punctuation.
  if (!b && repeated && other.length===chosen.length+1 &&
      other.replace(/ ([.,])|([.,]) /,"$1$2")===chosen)
    return "A separate reading confirms the amount and separator positions.";
  if (a.key===b?.key && (a.point===b.point || repeated))
    return "The printed digits, units, and decimal places agree with the converted value.";
  // An enlarged reading and the third reader can confirm a damaged
  // grouping mark. Do not reinterpret a valid alternative decimal.
  if (!b && repeated && [",","."].includes(a.group) &&
      (chosen.replaceAll(a.group,a.point)===other || chosen.replace(a.point,a.group)===other))
    return "The close-up and third reader confirm the printed thousands mark and decimal places.";
  return "";
}

// Keep a clipped digit, unit, or sign in review. Only compare damaged
// print when every intact digit matches and the selected number retains
// all punctuation. A readable alternative number never qualifies.
function damagedPrint(chosen,other) {
  if (other.length!==chosen.length || !/\d/.test(other)) return false;
  const shapes={"0":"OC", "1":"Il]", "5":"S", "8":"B"};
  let changes=0;
  for (let i=0;i<chosen.length;i++) {
    if (chosen[i]===other[i]) continue;
    if (!i || !shapes[chosen[i]]?.includes(other[i]) || ++changes>1) return false;
  }
  return changes===1;
}

// Same amount with the currency printed before vs after the number.
// Do not apply this to absent or conflicting symbols, codes or units.
function alignedCurrency(a,b) {
  return /^[$€£¥] ?\d[\d,.]*$/.test(a) && /^\d[\d,.]* ?[$€£¥]$/.test(b) &&
    a[0]===b.at(-1) && a.slice(1).trim()===b.slice(0,-1).trim();
}

function confirmedAmount(t,f,value,eligible,balanced,peers) {
  if (!unchangedReading(t,f) || !typedFigure(f.chosen,value,eligible || balanced)) return "";
  const {chosen,vision,second,key}=f, d=t.decisions[key];
  if (alignedCurrency(vision,second) || alignedCurrency(second,vision))
    return "Both readings retain the same amount and currency.";
  if (!d.corroborated) return "";
  const other=chosen===vision ? second : vision;
  // Both openings and the entire amount are present; the closing mark
  // is damaged. No missing opening or conflicting sign is resolved.
  if (chosen.startsWith("(") && chosen.endsWith(")") && other===chosen.slice(0,-1)+"]")
    return "Independent readings confirm the complete accounting parentheses.";
  if (!(d.cropConfirmed || d.crossCheck===chosen || balanced)) return "";
  if ((balanced || peers>=2) && damagedPrint(chosen,other))
    return "The local third reader confirms the printed digit and the converted amount.";
  if (eligible && groupedInteger.test(chosen) && balanced && other===chosen+",")
    return "The local third reader and exact total confirm the amount before the trailing comma.";
  if (chosen.startsWith("$") && other==="S"+chosen.slice(1) && balanced &&
      t.cells[f.r].some((s,i)=>i>0 && i!==f.c && /^\$\d+\.\d{2}$/.test(s) && t.checks[f.r][i]===s))
    return "The dollar amount agrees with the local third reader, nearby amounts and an exact check.";
  return "";
}

// Additional exact rereads never supply peer votes. This prevents a
// column of equally noisy crops from certifying itself. Retain the
// original and enlarged alternatives for inspection in the pane.
function repeatedResolution(t,f,value,eligible,balanced,peers) {
  if (!repeatedReading(t,f) || !typedFigure(f.chosen,value,eligible || balanced)) return "";
  const {chosen,vision,second,key}=f, d=t.decisions[key];
  const other=chosen===vision ? second : vision;
  const independent=d.crossCheck===chosen || d.corroborated===true;
  if (d.separatorRetry) {
    // A retry can have replaced the second reading. Check the discarded
    // reading, including its currency, as well as both displayed choices.
    if (!d.previousCheck || !independent || !groupedInteger.test(chosen) ||
        !uniformGroups(chosen,d.previousCheck) || !eligible || peers<2 ||
        f.contested || d.contested) return "";
    const keptDollar=chosen.startsWith("$") && chosen.replace(/^\$ ?/,"")===other;
    if (other!==chosen && !keptDollar && !uniformGroups(chosen,other)) return "";
  } else if (eligible && groupedInteger.test(chosen) && uniformGroups(chosen,other)) {
    if (peers<2 || ((f.contested || d.contested) && d.crossCheck!==chosen)) return "";
  } else {
    if (f.contested || d.contested) return "";
    // Eligible only when the original Vision reading, two high-confidence
    // Tesseract crops and the third reader agree verbatim. The single damaged
    // glyph cannot be a sign, a unit, a separator, or another plausible digit.
    // Keep the full history in View resolved. No new digits are synthesized.
    if (chosen===vision && d.corroborated && d.crossCheck===chosen &&
        !t.layoutWarning && !t.edited?.size && !t.masks.size && !t.reused?.size &&
        !d.previousCheck && !d.signRetry && !d.targetedRetry && !d.separatorRetry &&
        t.checkStatus==="complete" && (balanced || peers>=2) && other.length===chosen.length &&
        /^\d[\d,.]{2,17}$/.test(chosen) && /^\d[\d,.]*[?\uFFFD][\d,.]*$/.test(other)) {
      const i=other.search(/[?\uFFFD]/);
      if (/\d/.test(chosen[i]) && other.slice(0,i)===chosen.slice(0,i) && other.slice(i+1)===chosen.slice(i+1))
        return "Three readers agree on the printed amount after enlargement.";
    }
    if (!other) return "Separate readers confirmed the printed amount on the close-up.";
    if ((other==="| "+chosen || other===chosen+" |") && independent)
      return "The close-up confirms the printed number apart from a detached vertical mark.";
    const clipped=chosen.startsWith("(") && chosen.endsWith(")") &&
      (other===chosen.slice(0,-1) || other===chosen.slice(0,-1)+"]");
    if (clipped && independent) return "Separate readers confirmed the complete accounting parentheses.";
    if (independent && damagedPrint(chosen,other) && (balanced || peers>=2))
      return "Separate readers confirmed the printed digit and the converted amount.";
    return "";
  }
  return "Separate readers and other amounts in this column confirm the thousands separator.";
}

// If the only eligible amount in a column is a subtotal, two neighboring
// fiscal years can provide the same evidence. Require consecutive years,
// a single convention, and exact, independently read peers of the same
// measure. Do not use a rounded sum itself to decide a separator.
function annualPeers(t,f,verified) {
  if (!t.decisions[f.key].cropConfirmed || t.edited?.size || t.masks.size ||
      t.checkStatus!=="complete" || !f.r || !verified.has(f.key)) return false;
  const years=t.cells[0], amounts=new Set();
  if (years.length<4 || years.length>32 || !year.test(years[1])) return false;
  const step=Number(years[2])-Number(years[1]);
  if (Math.abs(step)!==1) return false;
  for (let c=1;c<years.length;c++) {
    const key=coordinate(f.r,c), peer=t.cells[f.r][c];
    if (!year.test(years[c]) || years[c]!==t.checks[0]?.[c] ||
        Number(years[c])!==Number(years[1])+(c-1)*step || !verified.has(key) ||
        (c!==f.c && (peer!==t.checks[f.r][c] || t.decisions[key])) ||
        peer.startsWith("$")!==f.chosen.startsWith("$")) return false;
    amounts.add(Math.abs(signedAmount(peer)));
  }
  return amounts.size>=3;
}

// An unconfirmed number supplied only by the secondary crop may be part
// of a neighboring cell. Prioritize it alongside conflicting figures.
const figureToken = new RegExp("^"+iso+"?[+()\\p{Sc}\\p{Nd}.,'%‰-]+(?:"+iso+"|"+scale+")?$","iu");
const numeric = s => digits(s) && figureToken.test(s);
function markConflicts(t) {
  const high = new Set([...(t.arithmetic?.issues || []), ...(t.arithmetic?.scaleRisk || [])]
    .map(([r,c])=>coordinate(r,c)));
  for (const f of t.flags) {
    const d=t.decisions?.[f.key];
    const a=compact(f.vision), b=compact(f.second);
    const cropOnly=!a && numeric(b) && f.chosen===f.second &&
      !d?.corroborated && !d?.cropConfirmed && d?.cropRepeat!==f.chosen;
    f.critical=needsReview(f) && (cropOnly || high.has(f.key) || d?.reviewConflict===true ||
      (numeric(a) && numeric(b) && a!==b && material(f)));
  }
}

export function resolveReadings(t,data,offset=0) {
  const report=t.arithmetic, excluded=warningCells(report,t.joined);
  for (const f of t.flags) {
    // Even a harmless OCR difference can accompany a separate conversion
    // warning. Keep that cell in the queue until the value checks out.
    f.numberWarning=excluded.has(f.key);
    f.labelWarning=unsupportedLabel(t,f);
    f.labelCheck=false;
    f.gridline=false;
    const decision=t.decisions?.[f.key];
    if (decision?.targetedRetry || decision?.reviewConflict) {
      f.resolution="";
      f.uncertain=true;
      continue;
    }
    f.resolution = !f.numberWarning && sameLabel(t,f) ?
      "The label matches apart from capitalization or punctuation." :
      !f.numberWarning && sameDate(t,f) ? "Both readings show the same date." : "";
  }
  // Incomplete and misaligned tables still block Auto-insert in assessment().
  // A missing reading elsewhere does not invalidate a checked pair. Missing
  // peers never count toward the three independent amounts below.
  if (!data || !report || t.fallback || t.thirdReaderWarning ||
      !["complete","partial"].includes(t.checkStatus) || t.reused?.size || report.different || report.caution?.length ||
      report.mixedCurrency?.length || report.mixedPercent?.length) return markConflicts(t);
  // An exact equation is additional evidence only for cells that actually
  // participated. Edits, rounded totals and unrelated equations don't count.
  const balanced=report.exact>0 && report.balanced?.length>=3 && !t.edited?.size && !t.masks.size &&
    !excluded.size && t.checkStatus==="complete" ? report.balanced : [];
  const readings = t.readings || new Map(t.flags.map(f=>[f.key,f]));
  for (const [r,c] of balanced) {
    const f=readings.get(coordinate(r,c));
    if (!f || data.percent?.[r+offset]?.[c]!==false) continue;
    const value=balancedAmount(t,f);
    if (Number.isFinite(value) && data.values?.[r+offset]?.[c]===value)
      f.resolution="The local third reader confirms the amount and its printed figures balance exactly.";
  }
  // Only consider a value the local converter actually returned as a
  // grouped integer in Automatic mode. Count distinct, confirmed peers,
  // excluding the candidate itself, edits and alternative crop retries.
  const peers = new Map(), candidates = new Set(), verified=new Set();
  const groupedUS=report.groupedUS || [];
  const grouped=new Set(groupedUS.map(([r,c])=>coordinate(r,c)));
  for (const [r,c] of [...groupedUS,...balanced]) {
    const key=coordinate(r,c), f=readings.get(key), raw=t.cells[r]?.[c];
    if (!c || excluded.has(key) || t.masks.has(key) || t.edited?.has(key) || !groupedInteger.test(raw) ||
        data.percent?.[r+offset]?.[c]!==false) continue;
    const value=signedAmount(raw);
    if (data.values?.[r+offset]?.[c]!==value) continue;
    if (f) {
      if (groupingCandidate(t,f) && (grouped.has(key) || t.decisions[key].cropConfirmed===true))
        candidates.add(f);
      else if (!dollarPeer(t,f)) continue;
    } else if (t.checks?.[r]?.[c]!==raw || t.decisions?.[key]) continue;
    if (grouped.has(key)) verified.add(key);
    // A disputed grouping may qualify for an annual comparison but
    // cannot cast a vote for another disputed cell in this column.
    if (candidates.has(f)) continue;
    if (!peers.has(c)) peers.set(c,new Set());
    peers.get(c).add(Math.abs(value));
  }
  function peerCount(f,value) {
    const amounts=peers.get(f.c);
    return amounts ? amounts.size-Number(amounts.has(Math.abs(value))) : 0;
  }
  for (const f of candidates) {
    if (peerCount(f,signedAmount(f.chosen))>=2)
      f.resolution="The local third reader and other amounts in this column confirm the thousands separator.";
    else if (annualPeers(t,f,verified))
      f.resolution="The local third reader, a separate crop and neighboring years confirm the thousands separator.";
  }
  const exact=new Set(balanced.map(([r,c])=>coordinate(r,c)));
  for (const f of t.flags) {
    if (f.resolution || f.numberWarning || t.decisions?.[f.key]?.targetedRetry) continue;
    const value=data.values?.[f.r+offset]?.[f.c];
    const percent=data.percent?.[f.r+offset]?.[f.c];
    f.resolution=equivalentAmount(t,f,value,percent);
    if (f.resolution || percent!==false) continue;
    if (!f.c) {
      f.labelCheck=value===f.chosen && footnoteLabel(t,f,exact);
      continue;
    }
    if (value===Number(f.chosen) && year.test(f.chosen) && headingMark.test(f.second) &&
        unchangedReading(t,f) && corroboratedMark(t,f))
      f.resolution="A separate reading and neighboring years confirm this year.";
    const args=[t,f,value,grouped.has(f.key),exact.has(f.key),peerCount(f,value)];
    if (!f.resolution) f.resolution=confirmedAmount(...args) || repeatedResolution(...args);
  }
  // A damaged crop must never supply evidence for a second disputed cell.
  for (const f of t.flags) {
    if (f.numberWarning || f.resolution || !clippedOne(t,f) || peerCount(f,signedAmount(f.chosen))<2) continue;
    const {r,c,key,chosen}=f;
    if ((chosen.includes(",") && !grouped.has(key)) || data.percent?.[r+offset]?.[c]!==false ||
        data.values?.[r+offset]?.[c]!==signedAmount(chosen)) continue;
    f.resolution="The local third reader confirms the final digit and the converted amount matches.";
  }
  // Resolve only the cell highlight. This evidence cannot certify a peer
  // or authorize an automatic write that previously needed review.
  resolveGridlines(t,data,offset,grouped,excluded);
  markConflicts(t);
}

const year = /^(?:19|20)\d{2}$/;
const headingMark = /^["'_][ \u00a0]*/;
const dollarMark = /^S[ \u00a0]+/;
const yearLabel = /^(?:(?:fiscal )?(?:years?|periods?))?$/i;
const monetary = /\b(?:assets?|liabilities|cash|revenue|sales|income|earnings|profit|loss|expenses?|costs?)\b/i;
const printedAmount = /^(?:[1-9]\d{0,2}(?:,\d{3}){1,3}(?:\.\d{1,2})?|(?:0|[1-9]\d{0,8})\.\d{1,2})$/;

// "Basic" and "Diluted" sometimes share an earnings heading. Require
// both readers to see the heading, its label and the empty heading row.
function earningsRow(t,r) {
  const label=t.cells[r][0];
  if (!/^(?:basic|diluted)$/i.test(label) || t.checks[r][0]!==label ||
      t.edited?.has(coordinate(r,0)) || t.reused?.size) return false;
  const previous=t.cells[r-1];
  if (!previous || previous.length>64 || !/^(?:earnings|net income) per share:?$/i.test(previous[0])) return false;
  return previous.every((s,i)=>(!i || !s) && t.checks[r-1]?.[i]===s &&
      !t.masks.has(coordinate(r-1,i)) && !t.edited?.has(coordinate(r-1,i)));
}

function corroboratedMark(t,f) {
  const {r,c,vision,second,chosen}=f;
  if (!Number.isInteger(r) || !Number.isInteger(c) || c<0 || f.contested || f.key!==coordinate(r,c) ||
      t.cells[r]?.[c]!==chosen || t.checks?.[r]?.[c]!==second ||
      t.edited?.has(f.key) || t.masks.has(f.key)) return false;
  const row=t.cells[r], checks=t.checks[r];
  const repeated=confirmed(t,r,c);
  if (!vision || !second) return repeated && chosen===(vision || second) &&
    (digits(chosen) || (label(chosen) && !unit(compact(chosen)) && !headingUnits(chosen)));
  if (!c || chosen!==vision) return false;
  // A quoted year is a heading only alongside a matching sequence of years.
  if ((r<=1 || (r===2 && t.cells[r-1][c] && monthDay.test(t.cells[r-1][c].replace(/[.,]$/,"")) &&
      !t.cells[r-1][0].trim())) && yearLabel.test(row[0].trim()) && year.test(chosen) && repeated &&
      second.replace(headingMark,"")===chosen) {
    return [c-1,c+1].some(i=>year.test(row[i]) && Math.abs(+row[i]-Number(chosen))===1 &&
      (checks[i]===row[i] || (checks[i]?.replace(headingMark,"")===row[i] && confirmed(t,r,i))));
  }
  // A detached S in an accounting row can be the dollar glyph. Require
  // identical printed digits AND separators. Never discard an attached S,
  // replace an amount, infer a sign, or change the currency of a cell.
  if (!printedAmount.test(chosen) || second.replace(dollarMark,"")!==chosen ||
      !(monetary.test(row[0]) || earningsRow(t,r)) || !/^[a-z ,&:-]+$/i.test(row[0]) ||
      headingUnits(row[0]).replace(/\busd\b/g,"").trim()) return false;
  let dollars=0, repeatedPeer=false;
  for (const i of [c-2,c-1,c+1,c+2]) {
    if (i<1 || i>=row.length || t.masks.has(coordinate(r,i)) || t.edited?.has(coordinate(r,i))) continue;
    const peer=row[i], other=checks[i];
    if (typeof other!=="string" || t.decisions?.[coordinate(r,i)]?.contested) continue;
    if (/[^$]/.test(symbols(peer+other))) return false;
    const figure=peer.replace(/^\$\s*/,"");
    if (!printedAmount.test(figure)) continue;
    if (dollarMark.test(other) && other.replace(dollarMark,"")===figure && peer===figure &&
        confirmed(t,r,i)) repeatedPeer=true;
    if (other.startsWith("$") && other.replace(/^\$\s*/,"")===figure) dollars++;
  }
  return dollars>=2 || (repeated && (dollars>0 || repeatedPeer));
}

// Some statement exports put a sign or each parenthesis in a separate
// alignment cell. Never merge columns or silently change an amount's sign.
const signHeading = /^(?:sign|segno|[+]\/?-|±|dr\/cr|debit\/credit|dare\/avere)$/i;
const amountHeading = /^(?:(?:fy)?(?:19|20)\d\d|amounts?|balances?|values?|totals?|actual|budget|import[oi]|sald[oi]|valor[ei])$/i;
// Sign, unit, and amount can occupy up to three separate cells, in
// either order. Match any currency the converter can type as a number.
const standaloneUnit = new RegExp("^"+currencyToken+"$","iu");
const edgeUnits = new RegExp("^"+currencyToken+"|"+currencyToken+"$","giu");
const unsigned = raw => !!raw && raw.length<=64 &&
  /^(?:\d[\d.,']*|[.,]\d+)%?$/.test(compact(raw).replace(edgeUnits,""));

function splitAccountingRow({cells:rows, flags=[], edited}) {
  const evidence=new Map();
  // A border detector can prefer a blank to a printed minus. Keep that
  // possible sign for review until the user explicitly resolves the cell.
  const omitted=new Map();
  for (const {key,vision,second} of flags) {
    if ((!vision || !second) && !edited?.has(key)) omitted.set(key,vision || second);
  }
  function signColumn(c) {
    if (evidence.has(c)) return evidence.get(c);
    // A dash under a year or another data header is usually a placeholder.
    // The same is true if that column holds ordinary values in other rows.
    let kind="empty";
    for (const row of rows) {
      const token=compact(row[c]);
      if (!token || /^-+$/.test(token)) continue;
      if (signHeading.test(token) || standaloneUnit.test(token) ||
          /^[+()\-]$/.test(token.replace(edgeUnits,""))) kind="sign";
      else { kind="data"; break; }
    }
    evidence.set(c,kind);
    return kind;
  }
  for (const [r,row] of rows.entries()) for (let c=0;c<row.length;c++) {
    const raw=row[c] || (omitted.size && omitted.get(coordinate(r,c)));
    if (!raw || raw.length>12 || !/[()（）\-－−‐‑‒–—]/.test(raw)) continue;
    const mark=compact(raw).replace(edgeUnits,"");
    if (mark!=="(" && mark!==")" && mark!=="-") continue;
    for (const direction of mark==="(" ? [1] : mark===")" ? [-1] : [1,-1]) {
      let next=c+direction;
      if (standaloneUnit.test(compact(row[next]))) next+=direction;
      if (!unsigned(row[next])) continue;
      if (mark!=="-") return r;
      const kind=signColumn(c);
      if (kind==="data") continue;
      // An explicit sign column or a parallel dollar/plus marker supports
      // a separate minus. For an otherwise empty column require a nearby
      // amount header or the actual mathematical minus, not a dash alone.
      if (kind==="sign" || raw.trim()==="−" ||
          (r>0 && !rows[0][c].trim() && amountHeading.test(compact(rows[0][next])) &&
           !/[–—]/.test(raw))) return r;
    }
  }
  return -1;
}

// Build the other draft from the raw scan, before OCR choices mutate the cells.
// Only the title can change. Every piece of body evidence moves with its row.
export function alternateTitle(t) {
  const {count,lines}=t.titleOption || {};
  if (t.layoutWarning!==true || t.fallback || t.source || t.page || t.rowsByPage || t.redacted?.length ||
      ![1,2].includes(count) || !Array.isArray(lines) || lines.length!==3-count ||
      t.cells.length<=count) return;
  const width=t.cells[0].length, delta=lines.length-count;
  const title=t.cells.slice(0,count).map(row=>row[0]);
  const text=parts=>parts.join(" ").trim().replace(/\s+/gu," ");
  if (width<2 || (t.cells.length+delta)*width>30000 ||
      ![...lines,...title].every(s=>typeof s==="string" && s.length<=512 &&
        /^\p{L}/u.test(s.trim()) && !/[\p{N}\p{C}\p{Sc}%‰]/u.test(s)) ||
      text(lines)!==text(title) ||
      t.cells.slice(0,count).some((row,r)=>row.some((cell,c)=>
        (c && cell!=="") || (t.checks?.[r]?.[c]!=null && t.checks[r][c]!==cell)))) return;
  const bodyRow=r=>Number.isInteger(r) && r>=count && r<t.cells.length;
  const alt={...t,titleOption:{count:lines.length,lines:title},
    cells:[...lines.map(line=>[line,...Array(width-1).fill("")]),
      ...t.cells.slice(count).map(row=>row.slice())]};
  // The rearranged title has no independent cell-by-cell reading.
  if (t.checks) {
    if (!Array.isArray(t.checks) || t.checks.length!==t.cells.length ||
        t.checks.some(row=>!Array.isArray(row) || row.length!==width)) return;
    alt.checks=[...lines.map(()=>Array(width).fill(null)),...t.checks.slice(count)];
  }
  for (const field of ["reviewRow","reviewLastRow"]) {
    if (t[field]==null) continue;
    if (!bodyRow(t[field])) return;
    alt[field]=t[field]+delta;
  }
  for (const field of ["decisions","snippets"]) {
    if (!t[field]) continue;
    alt[field]={};
    for (const [key,value] of Object.entries(t[field])) {
      const [r,c]=key.split(":").map(Number);
      if (!bodyRow(r) || !Number.isInteger(c) || c<0 || c>=width || key!==coordinate(r,c)) return;
      alt[field][coordinate(r+delta,c)]=value;
    }
  }
  if (t.arithmetic) {
    alt.arithmetic={...t.arithmetic};
    for (const [key,pairs] of Object.entries(t.arithmetic)) {
      if (!Array.isArray(pairs)) continue;
      if (pairs.some(p=>!Array.isArray(p) || p.length!==2 || !bodyRow(p[0]) ||
          !Number.isInteger(p[1]) || p[1]<0 || p[1]>=width)) return;
      alt.arithmetic[key]=pairs.map(([r,c])=>[r+delta,c]);
    }
  }
  if (t.styles) {
    if (!Array.isArray(t.styles) || t.styles.some(s=>!Number.isInteger(s?.r))) return;
    alt.styles=t.styles.filter(s=>s.r===0 || s.r>=count).map(s=>s.r ? {...s,r:s.r+delta} : s);
  }
  return alt;
}

// Even a malformed layout suggestion must block automatic insertion.
export function requiresLayoutReview(t) {
  return t?.layoutWarning || t?.titleOption!=null || t?.reviewRow!=null || t?.reviewLastRow!=null;
}

export function assessment(t,beforeConversion=false) {
  if (t.skippedPages?.length) return ["review","Skipped PDF pages "+t.skippedPages.join(", ")+". Check the source file."];
  if (t.thirdReaderWarning) return ["review","The optional reader could not be verified. Check the scan before inserting."];
  if (requiresLayoutReview(t)) return ["review","Check the table layout. Rows or columns may be missing or misaligned."];
  if (t.arithmetic?.different) return ["review","A check exceeds the rounding allowance."];
  if (t.arithmetic?.caution?.length) return ["review","A close-up conflicts with the original readings."];
  const split=splitAccountingRow(t);
  if (split>=0) return ["review","Row "+(split+1)+" may have a separate accounting sign. Check the amount before inserting."];
  if (t.source === "pdf" || t.source === "pdf-ocr")
    return ["review","Check the PDF pages and column alignment before inserting."];
  if (t.source === "tsv" || t.source === "html") return ["ready","Copied directly from the table."];
  if ((t.estimated && !t.recovered) || t.fallback) return ["review","Only an estimated layout is available."];
  if (t.checkStatus !== "complete" || t.checked + t.masks.size !== t.cells.length*t.cells[0].length ||
      t.flags.some(f=>!f.decided)) return ["review","Some cells could not be checked. Verify row and column alignment, including unmarked cells."];
  if (Object.values(t.decisions || {}).some(d=>d?.targetedRetry))
    return ["review","Compare the recovered amount with the picture before inserting."];
  // Conversion may resolve a numeric disagreement. When spelling already
  // blocks insertion, prioritize the conflicting amount in both summaries.
  const spelling=t.flags.some(f=>f.labelWarning);
  if ((!beforeConversion || spelling) && t.flags.some(f=>f.critical))
    return ["review","Check each figure or unit marked in red against the picture."];
  if (spelling)
    return ["review","Check the highlighted spelling against the picture before inserting."];
  // A crop at another magnification is still the same reader. The two
  // displayed choices may now look equivalent despite the earlier conflict.
  if (t.flags.some(f=>t.decisions?.[f.key]?.separatorRetry && !f.resolution &&
      !(beforeConversion && repeatedReading(t,f))))
    return ["review","Compare the reread amounts with the picture before inserting."];
  // Only the initial scan may defer a conversion-dependent decision. The final
  // pre-write assessment requires a resolution from the typed payload.
  const conflicts=t.flags.filter(f=>!f.resolution && !f.labelCheck && material(f) &&
    !(beforeConversion && (t.decisions?.[f.key]?.corroborated || repeatedReading(t,f))));
  if (conflicts.some(f=>!corroboratedMark(t,f))) return ["review","The readers disagree on a figure or unit."];
  if (t.flags.some(f=>f.gridline)) return ["review","Check column alignment near vertical lines before inserting."];
  // Both readers can drop the space in a mixed fraction or read a rule
  // as part of a heading. Keep the text as printed in the preview.
  for (const [r,row] of t.cells.entries()) {
    for (const raw of row) {
      const value=raw.trim();
      if (/^[+−-]?\d+(?:\s+\d+)?\s*[/⁄]\s*\d+$/.test(value))
        return ["review","Check the fraction or short date in row "+(r+1)+". A space may be missing."];
      if (value.startsWith("|") || value.endsWith("|"))
        return ["review","Check row "+(r+1)+". A table border may have been read as text."];
    }
  }
  // An agreed grid can lose its layout warning. Keep automatic writes off
  // for reconstructed images even when all individual readings agree.
  if (t.recovered) return ["review","Check the reconstructed rows and columns against the picture before inserting."];
  if (conflicts.length) return ["check","Compare the highlighted cells with the source."];
  if (t.reused?.size || t.flags.some(needsReview)) return ["check","Yellow marks cells to check in Excel."];
  return ["ready","No unresolved conflicts."];
}

// Only fixed, locally generated formats reach Excel. Never forward an HTML
// number format, CSS formula, cell style name or arbitrary text as a format.
const isoAmount = new RegExp("\\b"+iso+"\\b");
export function numberFormat(raw, value, isPercent, places) {
  if (!Number.isFinite(value)) return;
  const s = raw.normalize("NFKC").trim();
  const currency = s.match(/R\$|[$€£¥₹₩₽]/)?.[0] || s.match(isoAmount)?.[0];
  const accounting = s.includes("(") && s.includes(")");
  const digits = s.replace(/[^\d,.]/g,"");
  const decimal = /[.,](\d+)$/.exec(digits);
  const grouped = decimal?.[1].length===3 && Math.abs(value)>=1000 &&
    Number(digits.replace(/[.,]/g,""))===Math.abs(value);
  const precision = Math.min(14,isPercent ? places : grouped ? 0 : decimal?.[1].length || 0);
  const grouping = grouped || (digits.match(/[.,]/g)||[]).length>1 || /\d[ '’]\d{3}(?!\d)/.test(s);
  if (!currency && !accounting && !precision && !grouping && !isPercent) return;
  const format = (currency ? '"'+currency+(currency.length>1 ? ' "' : '"') : "") + (grouping ? "#,##0" : "0") +
    (precision ? "."+"0".repeat(precision) : "") + (isPercent ? "%" : "");
  return accounting ? format+";("+format+")" : format;
}

export function decorate(data,sources,formatting,fit) {
  const styles=[], generalFormats=[], highlights=[], widths=Array(data.values[0].length).fill(52);
  let offset=0;
  for (const table of sources) {
    const marked = warningCells(table.arithmetic,table.joined);
    for (const f of table.flags) if (needsReview(f)) marked.add(f.key);
    for (const key of table.unverified || []) marked.add(key);
    for (const key of table.reused || []) marked.add(key);
    const mapped = new Map((table.styles||[]).map(s=>[coordinate(s.r,s.c),s]));
    const head = table.cells.length>1 && table.cells[0].every((v,c)=>
      !v.trim() || (/\p{L}/u.test(v) && !Number.isFinite(data.values[offset][c])) || /^(19|20)\d\d$/.test(v.trim()));
    table.cells.forEach((row,r)=>{
      const total = /^(?:grand total|subtotal|total|totale|subtotale|sous-total|summe|gesamtsumme|zwischensumme|totalt|insgesamt)\b/i.test(row[0].trim());
      row.forEach((raw,c)=>{
        const key = coordinate(r,c), rr=r+offset;
        if (table.masks.has(key)) return;
        const value = data.values[rr][c];
        if (marked.has(key)) highlights.push({r:rr,c});
        const percent=data.percent?.[rr]?.[c];
        const format=numberFormat(raw,value,percent,data.percentDigits?.[rr]?.[c] ?? 2);
        if (!formatting) {
          // Currency and percent are part of the value. Excel handles
          // percentages separately. Plain numbers defer to the template.
          if (format && !percent) {
            const list = format.startsWith('"') ? styles : generalFormats;
            list.push({r:rr,c,numFormat:format});
          }
          return;
        }
        const style = {...mapped.get(key), r:rr,c};
        delete style.numFormat;
        if ((r===0 && head) || total) style.bold=true;
        if (total && !style.top) style.top="single";
        if (format) style.numFormat=format;
        if (Object.keys(style).length>2) styles.push(style);
        widths[c]=Math.min(270,Math.max(widths[c],16+raw.length*(style.bold ? 7 : 6.5)+10*(style.indent||0)));
      });
    });
    offset+=table.cells.length+1;
  }
  if (styles.length) data.styles=styles;
  if (generalFormats.length) data.generalFormats=generalFormats;
  if (formatting && fit) data.widths=widths.map(Math.ceil);
  if (highlights.length) data.highlights=highlights;
  return data;
}

// Conversion and validation always see independent blocks. Only the final
// write may omit generated spacers. Never filter empty rows from the scan.
export function omitSpacers(data,sources) {
  const skip=new Set();
  let end=0;
  for (const [i,table] of sources.entries()) {
    if (i) skip.add(end++);
    end+=table.cells.length;
  }
  const invalid=new Error("The table boundaries changed. Check the preview and try again.");
  for (const key of ["values","percent","percentDigits"]) {
    if (key==="percentDigits" && data[key]===undefined) continue;
    if (data[key]?.length!==end) throw invalid;
    for (const r of skip) {
      const blank=key==="values" ? "" : key==="percent" ? false : 0;
      if (!data[key][r].every(v=>v===blank)) throw invalid;
    }
  }
  const rows=[];
  let next=0;
  for (let r=0;r<end;r++) if (!skip.has(r)) rows[r]=next++;
  const result={...data};
  for (const key of ["values","percent","percentDigits"])
    if (data[key]) result[key]=data[key].filter((_,r)=>!skip.has(r));
  for (const key of ["styles","generalFormats","highlights"])
    if (data[key]) result[key]=data[key].map(item=>{
      if (!Number.isInteger(rows[item.r])) throw invalid;
      return {...item,r:rows[item.r]};
    });
  return result;
}
