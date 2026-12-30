import {selectedPages, readPages} from "/document.js";
import {alternateTitle, assessment as scanAssessment, sourceName, Corrections, decorate, omitSpacers, joinedAmounts, material, needsReview, requiresLayoutReview, resolveReadings, warningCells} from "/policy.js";
import {applyReports, validationWarning, warningKey} from "/validation.js";

function assessment(t,beforeConversion=false) {
  const [level,message] = scanAssessment(t,beforeConversion);
  const warning = validationWarning(t);
  if (t.repair && level!=="review" && !warning)
    return ["review","Check the shifted cells and totals before inserting."];
  if (t.columnFormats?.size && level!=="review" && !warning)
    return ["review","Check the column format you chose before inserting."];
  if (level === "review" && warning && !t.checking && !t.validationError &&
      (t.arithmetic?.scaleRisk?.length || t.arithmetic?.groupingReview?.length || t.arithmetic?.mixedCurrency?.length))
    return ["review",message+" "+warning];
  return level === "review" || !warning ? [level,message] : ["review",warning];
}

const corrections = new Corrections();
const displayedInputs = new Map();
const $ = id => document.getElementById(id);
const token = location.pathname.split("/")[1];
let excel, address = "", pending = null, tables = [], selected = 0, writing = false;
let isExcel = null, selectionRevision = 0;
let confirmation = null, pdf = null, otherTitle = null;
// Auto-insert is opt-in for this open pane. No restored state can trigger a write.
$("autoInsert").checked = false;
$("stack").checked = false;
$("continuous").checked = false;
function sectionStarts() {
  let next=1;
  const starts=tables.map(t=>{
    const start=next;
    next+=t.cells.length;
    return start;
  });
  return "Without gaps, tables start on rows "+starts.slice(0,6).join(", ")+
    (starts.length>6 ? ", …" : "")+" of the import.";
}
$("continuous").onchange = () => {
  confirmation=null;
  refresh();
  notice($("continuous").checked ? sectionStarts() : "");
};
$("autoInsert").onchange = () => {
  $("stack").checked = $("autoInsert").checked;
  refresh();
  if (tables.length > 1) scheduleChecks(0);
};
$("stack").onchange = () => { refresh(); scheduleChecks(); };
$("formatting").onchange = refresh;
$("learn").onchange = () => {
  if (!$("learn").checked) corrections.clear();
  refresh();
};
$("forget").onclick = () => {
  corrections.clear();
  notice("Saved labels forgotten. The current preview is unchanged.");
  refresh();
};
$("undo").onclick = async () => {
  if (writing || pending || !excel?.canUndo?.()) return;
  confirmation = null;
  writing = true;
  refresh();
  try {
    const range = await excel.undo();
    notice("Undid the import at " + range + ".");
  } catch (error) {
    notice(error.message || "The last import could not be undone.",true);
  } finally {
    writing = false;
    refresh();
  }
};

function notice(message = "", warn = false) {
  $("notice").textContent = message;
  $("notice").hidden = !message;
  $("notice").classList.toggle("warn", warn);
}
// The readers don't report a completion percentage. Show actual elapsed
// time and only advance the label when the corresponding work begins.
let progressTimer = null;
function startProgress() {
  const start = performance.now();
  $("loadingText").textContent = "Reading table…";
  $("elapsed").textContent = "0.0 s";
  progressTimer = setInterval(() => {
    $("elapsed").textContent = ((performance.now()-start)/1000).toFixed(1)+" s";
  }, 100);
  document.querySelector("main").scrollTop = 0;
}

function refresh() {
  // Only an automatic import keeps the scan visible during a workbook write.
  if (progressTimer !== null && !pending && !writing) {
    clearInterval(progressTimer);
    progressTimer = null;
  }
  const active = progressTimer !== null;
  $("pages").hidden = active || !pdf;
  $("empty").hidden = active || !!pdf || tables.length > 0;
  $("review").hidden = active || !!pdf || !tables.length;
  $("loading").hidden = !active;
  $("cancel").hidden = !pending;
  // An early click while Office is connecting must never queue a later read.
  $("choose").disabled = writing || !!pending;
  $("paste").disabled = $("choose").disabled || isExcel === null;
  $("destination").textContent = address || "Select a cell";
  $("destination").title = address;
  $("autoInsert").disabled = !isExcel || !!pending || writing;
  $("stackOption").hidden = !$("autoInsert").checked && tables.length < 2;
  $("stack").disabled = !!pending || writing;
  const joinable = importingAll() && tables.every(t=>!t.source && !t.columnFormats.size &&
    t.cells[0].length===tables[0].cells[0].length);
  $("continuousOption").hidden = !joinable;
  $("continuous").disabled = !joinable || !!pending || writing;
  if (!joinable) $("continuous").checked=false;
  $("stackHint").textContent=$("continuous").checked ? "without gaps" : "with a blank row";
  const choosingFormat = !$("applyColumn").hidden && !$("applyColumn").disabled;
  $("insert").disabled = !address || !tables.length || !!pdf || !!pending || writing || !isExcel ||
    choosingFormat || !!tables[selected]?.headingOpen;
  $("insert").textContent = writing ? "Inserting…" : confirmation ? "Insert anyway" :
    importingAll() ? "Insert all tables" : "Insert table";
  $("review").inert = writing;
  $("undo").hidden = !excel?.canUndo?.();
  $("undo").disabled = !!pending || writing;
  $("preferences").hidden = active || !!pdf;
  $("numberSettings").hidden = active;
  $("numberNote").hidden = $("format").value === "automatic";
  $("fitOption").hidden = !$("formatting").checked;
  for (const id of ["format","formatting","fit","highlight","learn","forget"])
    $(id).disabled = !!pending || writing;
  $("forget").hidden = !corrections.entries.size;
}
async function post(route, body, signal, page) {
  const response = await fetch("/api/" + route, {
    method:"POST", mode:"cors", cache:"no-store", redirect:"error",
    headers:{"X-LocalTable-Token":token,...(page ? {"X-LocalTable-Page":String(page)} : {})}, body, signal
  });
  if (response.status === 413) throw new Error("This picture is too large. Crop the table and try again.");
  if (response.status === 503) throw new Error("LocalTable is busy. Wait a few seconds and try again.");
  if (response.status === 504) throw new Error("Recognition took too long. Please retry with a smaller crop.");
  if (!response.ok) throw new Error("LocalTable couldn’t process this request. Check that the Mac helper is running.");
  const result = await response.json();
  if (result.error) {
    const error = new Error(result.error);
    error.allowImageFallback = route === "paste" && result.allowImageFallback === true;
    throw error;
  }
  return result;
}
function columnName(n) {
  let value = "";
  for (n++; n; n = Math.floor((n-1) / 26)) value = String.fromCharCode(65 + (n-1) % 26) + value;
  return value;
}
function addHeading(row, label) {
  const th = row.appendChild(document.createElement("th"));
  th.textContent = label;
  return th;
}
// Disagreements are optional to inspect. A decision can only select a value
// that was actually read. Retain both originals even after choosing a winner.
// A recovered caption can have no individual cell crops. Leave the dotted
// line and mandatory layout review, without marking a table number as an amount.
function uncheckedCaption(table,r,c) {
  if (c!==0 || !table.recovered || !table.layoutWarning || table.checkStatus!=="partial" ||
      table.checks?.[r]?.some(value=>typeof value==="string") ||
      !Number.isInteger(table.reviewRow) || r>=table.reviewRow || !table.cells[table.reviewRow]) return false;
  const [text,...rest]=table.cells[r];
  return rest.length>0 && !rest.some(Boolean) && /^\p{L}/u.test(text) &&
    !/[\p{Sc}%‰]/u.test(text) && (text.match(/\p{L}{2,}/gu) || []).length>=2;
}

function prepareReview(table,manualTitleRows=0) {
  table.manualTitleRows=manualTitleRows;
  table.gap=table.repair=table.converted=null;
  table.headingOpen=false;
  table.flags = [];
  table.filter = "All";
  table.edited = new Set();
  table.columnFormats = new Map();
  table.cursor = 0;
  table.reviewing = false;
  table.checked = 0;
  // A timeout can affect individual cells, even on a later joined PDF page.
  // Flag the missing check without offering a fictitious blank as an alternative.
  table.unverified = new Set();
  const scanned = !table.source || table.source === "pdf-ocr";
  table.masks = new Set(table.redacted || []);
  table.labels = table.fallback ? ["First pass", "Second pass"] : ["Apple Vision", "Tesseract"];
  table.cells.forEach((row, r) => row.forEach((vision, c) => {
    const key = r + ":" + c;
    if (table.masks.has(key)) {
      row[c] = "";
      return;
    }
    const second = table.checks?.[r]?.[c];
    if (typeof second !== "string") {
      if (scanned && r>=manualTitleRows && /\p{Nd}/u.test(vision) && !uncheckedCaption(table,r,c))
        table.unverified.add(key);
      return;
    }
    table.checked++;
    if (vision === second) return;
    const result = table.decisions?.[key];
    const decided = !!result && (result.value === vision || result.value === second) &&
      typeof result.uncertain === "boolean" && typeof result.reason === "string" &&
      Number.isInteger(result.passes) && result.passes >= 0;
    if (decided) row[c] = result.value;
    const retry = result?.separatorRetry || result?.targetedRetry;
    const previous = retry && result.previousCheck;
    const original = typeof previous === "string" && previous !== second && previous !== vision
      ? " Earlier crop reading was “" + previous + "”." : "";
    table.flags.push({r, c, vision, second, key, decided, chosen:row[c], group:comparisonGroup(vision,second),
      uncertain: !decided || result.uncertain || !!retry,
      corroborated: result?.corroborated, contested: result?.contested, reviewConflict:result?.reviewConflict,
      reason: decided ? (result.reviewConflict ?
        "Another close-up shows different digits or punctuation. Check the picture." : result.reason) + original : "No automatic choice available. Kept the first reading."});
  }));
  // Accepting the existing choice dismisses its flag, but does not erase
  // independent evidence for other amounts in the same column.
  table.readings = new Map(table.flags.map(f=>[f.key,f]));
  table.hasGap = table.cells.some((row,r)=>row.some((v,c)=>!v && (row[c+1] || table.cells[r+1]?.[c])));
  // Edits can correct a value but cannot restore a missing row or column.
  table.joined = joinedAmounts(table);
  if (table.joined.length) table.layoutWarning = true;
  table.scanReport = table.arithmetic;
  if ($("learn").checked) corrections.capture(table);
  resolveReadings(table);
  return table;
}
function uncertainCount(table) {
  return table.flags.filter(needsReview).length;
}
function choices(table) {
  const uncertain=table.reviewing==="uncertain";
  const items=table.flags.filter(f=>needsReview(f)===uncertain);
  // Keep the original reading order within each priority and for exports.
  if (uncertain) items.sort((a,b)=>Number(!!b.critical)-Number(!!a.critical));
  if (!uncertain || table.filter==="All") return items;
  const filtered=items.filter(f=>Number.isInteger(table.filter) ?
    f.c===table.filter && category(f)==="Figures" : category(f)===table.filter || f.group===table.filter);
  if (filtered.length) return filtered;
  // Never hide the next kind of issue when a group is exhausted.
  table.filter="All";
  return items;
}
function category(f) {
  return f.numberWarning || /[\p{N}\p{Sc}%‰]|^\s*[-–—−]\s*$/u.test(f.vision+f.second) ? "Figures" : "Labels";
}
// Group only a single kind of visible difference. This is a navigation
// aid, never evidence that two values are equivalent or safe to accept.
function comparisonGroup(first,second) {
  const a=first.replace(/\s/g,""), b=second.replace(/\s/g,"");
  if (a===b || !/\p{Nd}/u.test(a+b)) return "";
  if (!a || !b) return "blank";
  for (const [pattern,name] of [[/[+()−–—-]/g,"sign"], [/[.,'’]/g,"separator"],
      [/[\p{Sc}%‰]/gu,"unit"], [/\p{Nd}/gu,"digit"]]) {
    if (a.replace(pattern,"")===b.replace(pattern,"")) return name;
  }
  return "";
}
const year = /^(?:19|20)\d{2}$/;
const periodRow = row=>row.filter((s,c)=>c && year.test(s)).length>1;
function visibleContext(table,item) {
  const name=item.c ? table.cells[item.r][0] : "";
  let first=item.r ? table.cells[0][item.c] : "";
  // Skip a title above a year row, without using an arbitrary body amount
  // as the heading. Include the coordinate so the cue can be checked.
  if (!first.trim() && item.c) {
    const row=table.cells.slice(0,Math.min(item.r,3)).findIndex(values=>
      year.test(values[item.c]) && periodRow(values));
    if (row>=0) first=columnName(item.c)+(row+1)+" "+table.cells[row][item.c];
  }
  const labels=[name,first].map(v=>v.trim()).filter(Boolean);
  return labels.length ? labels.join(" · ") : (category(item)==="Figures" ? "Check amount or unit" : "Check label");
}
function explanation(f) {
  if (f.critical && needsReview(f) && !f.vision.trim()) return "Confirm the figure against the picture. The first reading was blank.";
  if (f.critical && needsReview(f) && f.reason && !f.numberWarning) return f.reason;
  if (f.numberWarning) return "Check the number warning for this cell. " + f.reason;
  if (f.labelWarning) return "Check the spelling against the picture. " + f.reason;
  return f.resolution || (material(f) ? "Conflicting figures. " :
    f.uncertain ? "Uncertain. " : "") + f.reason;
}
function updateChoice(table,item,input) {
  const flagged = needsReview(item);
  input.parentElement.classList.toggle("flag",flagged);
  input.parentElement.classList.toggle("critical",flagged && !!item.critical);
  input.setAttribute("aria-describedby","summary");
  input.title = (flagged && item.critical ? "Check first. " : "") + table.labels[0] + " · " + (item.vision || "Blank") +
    "\n" + table.labels[1] + " · " + (item.second || "Blank") + "\n" + explanation(item);
  input.setAttribute("aria-description", input.title);
}
function selectChoice(table,item) {
  table.reviewing=needsReview(item) ? "uncertain" : "resolved";
  if (!choices(table).includes(item)) table.filter="All";
  table.cursor=choices(table).indexOf(item);
}
function convertedExample(data,r,c) {
  const number=data?.values?.[r]?.[c];
  if (Number.isFinite(number)) return data.percent?.[r]?.[c] ?
    Number((100*number).toPrecision(15))+"%" : String(number);
}
function updateReadings(sources,data,numbers) {
  let offset=0;
  for (const table of sources) {
    if (tables.length===1 && !table.source) table.converted=data;
    const current = table.reviewing && choices(table)[table.cursor];
    // A user-selected format is not independent evidence for a disputed digit.
    resolveReadings(table,numbers==="automatic" && !table.columnFormats.size ? data : null,offset);
    const point=table.arithmetic?.groupingReview?.[0];
    table.proposed = point && convertedExample(data,point[0]+offset,point[1]);
    offset+=table.cells.length+1;
    // Keep the same cell selected if validation finishes during review.
    if (current) selectChoice(table,current);
    if (table===tables[selected]) {
      for (const item of table.flags) updateChoice(table,item,displayedInputs.get(item.key));
    }
  }
}
// Keep a location cue visible when the conflicting cells scroll out of
// view. This cannot dismiss a choice or make the grid safe to insert.
function markColumns(table) {
  // Review a repeated problem together, without accepting a column in bulk.
  const groups = new Map();
  for (const f of table.flags) {
    if (!needsReview(f) || category(f)!=="Figures") continue;
    const group = groups.get(f.c) || {column:f.c, count:0, critical:0};
    group.count++;
    if (f.critical) group.critical++;
    groups.set(f.c, group);
  }
  const active = table.reviewing==="uncertain" && Number.isInteger(table.filter);
  const target = active ? groups.get(table.filter) : [...groups.values()]
    .filter(g=>g.count>=3).sort((a,b)=>b.critical-a.critical || b.count-a.count)[0];
  const jump=$("reviewColumn");
  jump.hidden=!target;
  jump.textContent=target ? (active ? "Show all choices" :
    "Review column "+columnName(target.column)+" ("+target.count+")") : "";
  jump.onclick=()=>{
    if (!target || table!==tables[selected]) return;
    table.reviewing="uncertain";
    table.filter=active ? "All" : target.column;
    table.cursor=0;
    showDifference(true);
  };
  const headers = $("grid").tHead?.rows[0];
  if (!headers) return;
  const columns = new Set(table.joined.map(([,c])=>c));
  for (const group of groups.values()) if (group.count>=3) columns.add(group.column);
  const report=table.arithmetic;
  for (const key of ["groupingReview","scaleRisk","mixedCurrency","mixedPercent"])
    for (const [,c] of report?.[key] || []) columns.add(c);
  const periods = table.cells.slice(0,3).map(periodRow);
  for (const f of table.flags) {
    if (periods[f.r] && f.c && needsReview(f) && year.test(f.vision) && year.test(f.second))
      columns.add(f.c);
  }
  for (let c=0; c<table.cells[0].length; c++) {
    const th = headers.cells[c+1];
    th.classList.toggle("checkColumn",columns.has(c));
    th.title = columns.has(c) ? "Compare the heading and values in column "+columnName(c)+" with the picture." : "";
    if (th.title) th.setAttribute("aria-label",th.title);
    else th.removeAttribute("aria-label");
  }
}

function examplePoints(table) {
  if (table.repair || table.headingOpen || $("format").value!=="automatic" || table.validationError || table.checking) return [];
  const report=table.arithmetic, positions=new Map();
  for (const kind of ["ambiguous","groupingReview"]) {
    for (const [r,c] of report?.[kind] || []) {
      const key=r+":"+c;
      if (!table.masks.has(key)) positions.set(key,[r,c]);
    }
  }
  for (const [c,{changes}] of table.columnFormats)
    for (const {r} of changes) positions.delete(r+":"+c);
  return [...positions.values()];
}

// A format choice is never an OCR decision. Keep other warnings, identifiers,
// percentages and edited or disputed cells out of the column action.
function columnCandidates(table,points) {
  const columns=new Map();
  if (table.source && table.source!=="pdf-ocr") return columns;
  const blocked=warningCells({...table.arithmetic,ambiguous:[],groupingReview:[]},table.joined);
  for (const [r,c] of points) {
    const key=r+":"+c, raw=table.cells[r][c];
    if (!r || table.columnFormats.has(c) || table.readings.has(key) || table.edited.has(key) ||
        blocked.has(key) || table.checks?.[r]?.[c]!==raw ||
        !/^[\s$€£¥₹₩₽(−–+-]*[1-9]\d{0,2}[.,]\d{3}[\s)$€£¥₹₩₽]*$/u.test(raw)) continue;
    if (!columns.has(c)) columns.set(c,[]);
    columns.get(c).push([r,c]);
  }
  return columns;
}

let formatRequest;
function closeFormats() {
  formatRequest?.abort();
  formatRequest=null;
  $("compareFormats").setAttribute("aria-expanded",false);
  $("compareFormats").textContent="Compare number formats";
  $("formatExamples").hidden=$("formatTable").hidden=$("columnOptions").hidden=true;
  $("applyColumn").hidden=$("applyColumn").disabled=true;
  $("applyColumn").onclick=$("formatColumn").onchange=null;
  $("formatRows").replaceChildren();
  $("formatStatus").textContent="";
  refresh();
}
$("columnMode").onchange=()=>{
  const mode=$("columnMode").value;
  $("formatTable").dataset.mode=mode;
  $("applyColumn").disabled=!$("applyColumn").onclick || !["us","italian"].includes(mode);
  refresh();
};
async function previewFormats(table,points,column) {
  formatRequest?.abort();
  const request=formatRequest=new AbortController();
  $("formatRows").replaceChildren();
  $("formatTable").hidden=$("applyColumn").hidden=true;
  $("applyColumn").onclick=null;
  $("columnMode").disabled=true;
  $("columnMode").value="";
  $("columnMode").onchange();
  $("formatStatus").textContent="Comparing formats…";
  const cells=points.map(([r,c])=>[table.cells[r][c]]);
  try {
    const readings=[];
    for (const numbers of ["us","italian"]) {
      const data=await post("convert",JSON.stringify({cells,numbers}),request.signal);
      if (request.signal.aborted) return;
      if (cells.some(([raw],i)=>data.values?.[i]?.[0]!==raw &&
          !(Number.isFinite(data.values?.[i]?.[0]) && typeof data.percent?.[i]?.[0]==="boolean")))
        throw new Error("Missing sample value");
      readings.push(data);
    }
    const changes=points.map(([r,c],i)=>{
      const row=$("formatRows").insertRow();
      addHeading(row,columnName(c)+(r+1)+" · "+cells[i][0]);
      for (const data of readings) row.insertCell().textContent=convertedExample(data,i,0) ?? "Text";
      return {r,raw:cells[i][0],us:readings[0].values[i][0],italian:readings[1].values[i][0]};
    });
    $("formatScroll").scrollTop=0;
    $("formatTable").hidden=false;
    $("formatStatus").textContent="Preview only. A dot marks decimals. The Numbers setting applies to all tables.";
    if (column===undefined || changes.some(({us,italian},i)=>!Number.isFinite(us) ||
        !Number.isFinite(italian) || us===italian || readings.some(d=>d.percent[i][0]))) return;
    $("formatStatus").textContent="Only the "+changes.length+(changes.length===1 ? " cell shown" : " cells shown")+
      " will use this format. A dot marks decimals. Check for a 1,000× difference.";
    $("columnMode").disabled=false;
    $("applyColumn").hidden=false;
    $("applyColumn").onclick=()=>{
      const mode=$("columnMode").value;
      if (request.signal.aborted || tables[selected]!==table || pending || writing ||
          !["us","italian"].includes(mode) || column!==Number($("formatColumn").value)) return;
      table.columnFormats.set(column,{mode,changes});
      showTitle();
      notice();
      scheduleChecks(0);
    };
  } catch {
    if (!request.signal.aborted) $("formatStatus").textContent="Couldn’t compare formats. Check the original.";
  }
}
$("compareFormats").onclick=()=>{
  if (formatRequest) return closeFormats();
  const table=tables[selected];
  if (!table || pending || writing) return;
  const points=examplePoints(table);
  if (!points.length) return;
  $("compareFormats").setAttribute("aria-expanded",true);
  $("compareFormats").textContent="Hide comparison";
  $("formatExamples").hidden=false;
  const columns=columnCandidates(table,points);
  $("columnOptions").hidden=!columns.size;
  if (!columns.size) return previewFormats(table,points.slice(0,5));
  const select=$("formatColumn");
  const eligible=new Set([...columns.values()].flat().map(([r,c])=>r+":"+c));
  const other=points.filter(([r,c])=>!eligible.has(r+":"+c));
  const options=[...columns.keys()].map(c=>new Option(columnName(c),String(c)));
  if (other.length) options.push(new Option("Other warnings","others"));
  select.replaceChildren(...options);
  select.value=String(columns.keys().next().value);
  select.onchange=()=>{
    if (select.value==="others") return previewFormats(table,other.slice(0,5));
    const c=Number(select.value);
    return previewFormats(table,columns.get(c),c);
  };
  return select.onchange();
};
$("resetColumns").onclick=()=>{
  const table=tables[selected];
  if (!table || pending || writing) return;
  table.columnFormats.clear();
  showTitle();
  notice();
  scheduleChecks(0);
};

function showTotals(table) {
  markColumns(table);
  $("columnChoices").hidden=!table.columnFormats.size;
  $("columnSummary").textContent=[...table.columnFormats].map(([c,{mode,changes}])=>
    columnName(c)+" · "+(mode==="us" ? "US" : "European")+" ("+changes.length+
    (changes.length===1 ? " cell)" : " cells)")).join("  /  ");
  $("compareFormats").hidden=!examplePoints(table).length;
  const report = table.arithmetic;
  const summary = $("totals");
  const marked = warningCells(report,table.joined);
  for (const key of table.marked || []) {
    if (!marked.has(key)) displayedInputs.get(key)?.parentElement.classList.remove("numericWarning");
  }
  for (const key of marked) displayedInputs.get(key)?.parentElement.classList.add("numericWarning");
  table.marked = marked;
  summary.hidden = !report || !(report.exact || report.rounded || report.different || marked.size);
  summary.textContent = "";
  if (summary.hidden) return;
  const parts = [];
  if (report.groupingReview?.length) {
    const [r,c] = report.groupingReview[0], raw=table.cells[r][c];
    parts.push("Check separators in "+report.groupingReview.length+
      (report.groupingReview.length===1 ? " cell (" : " cells (")+
      columnName(c)+(r+1)+"  "+raw+(table.proposed ? " → "+table.proposed : "")+")");
  }
  if (report.exact) parts.push(report.exact + (report.exact === 1 ? " check matches" : " checks match"));
  if (report.rounded) parts.push(report.rounded + " within rounding");
  if (report.different) {
    const where = report.issues.map(([r,c]) => columnName(c)+(r+1)).join(", ");
    parts.push(report.different + " outside rounding (" + where + ")");
  }
  for (const [key,label] of [["joined","Possible merged figures in the scan"],["scaleRisk","Check for a 1,000× error"],["mixedCurrency","Check currency units"],
       ["caution","Check close-up"],["ambiguous","Ambiguous separators"],
       ["unconverted","Kept as text"],["mixedPercent","Mixed percentage units"]]) {
    const coordinates = key==="joined" ? table.joined : report[key];
    if (coordinates?.length) parts.push(label + " (" +
      coordinates.slice(0,8).map(([r,c])=>columnName(c)+(r+1)).join(", ") +
      (coordinates.length>8 ? ", …" : "") + ")");
  }
  summary.classList.toggle("warn",report.different > 0 || !!marked.size);
  summary.textContent = parts.join(" · ");
}

function stackStatus(table, level) {
  const summary = $("stackWarnings");
  summary.replaceChildren();
  summary.hidden = true;
  if (!importingAll() || tables.some(t=>t.checking)) return level;
  for (const [i,t] of tables.entries()) {
    if (t===table) continue;
    const [severity, message] = assessment(t);
    if (severity==="ready") continue;
    if (severity==="review" || level==="ready") level=severity;
    const jump=summary.appendChild(document.createElement("button"));
    jump.className="link";
    jump.textContent="Table "+(i+1)+(t.page ? " · Page "+t.page : "")+" · "+message;
    jump.onclick=()=>selectTable(i);
    summary.hidden=false;
  }
  return level;
}
function showSummary(table) {
  showTotals(table);
  showRepair(table);
  if (otherTitle && (table.edited.size || table.flags.length!==table.readings.size)) {
    otherTitle=null;
    showTitle();
  }
  for (const {field,pair,values} of rowPanels) {
    if (pair.hidden) continue;
    const r=table[field];
    values.textContent=table.cells[r].map((s,c)=>
      table.masks.has(r+":"+c) ? "Masked" : s || "Blank").join("  ·  ");
  }
  const [level, message] = assessment(table);
  const status = $("confidence");
  const combined=stackStatus(table,level);
  status.dataset.level=combined;
  const title=document.createElement("strong");
  title.textContent = ({ready:"Ready",check:"Check",review:"Review needed"})[combined] +
    (combined!==level ? " · Stacked tables" : " · " + sourceName(table) + (table.rowsByPage?.length>1 ?
      " · Pages "+table.page+"–"+table.rowsByPage.at(-1).page : table.page ? " · Page " + table.page : ""));
  status.replaceChildren(title, document.createTextNode((combined!==level ?
    "Select a warning below to inspect that table." : message) +
    (table.thirdChecks ? " PP-OCRv5 checked "+table.thirdChecks+(table.thirdChecks===1 ? " cell." : " cells.") : "") +
    (table.reused?.size ? " Applied "+table.reused.size+" saved label edits." : "")));
  const pageNotes=[];
  if (table.skippedPages?.length && (combined!==level || !message.includes("Skipped PDF pages")))
    pageNotes.push("Skipped PDF pages "+table.skippedPages.join(", ")+". Check them in the original.");
  if (table.rowsByPage?.length>1)
    pageNotes.push("Joined pages "+table.rowsByPage.map(p=>p.page).join(", ")+". Check the shared headings.");
  $("pageWarnings").textContent=pageNotes.join(" ");
  $("pageWarnings").hidden=!pageNotes.length;
  const count = table.flags.length;
  // User-arranged titles have no OCR boxes. Count only the original cells.
  const total = (table.cells.length-table.manualTitleRows) * table.cells[0].length;
  const unchecked = table.source && table.source!=="pdf-ocr" ? 0 : total - table.checked - table.masks.size;
  const warnings = [];
  if (table.thirdReaderWarning) warnings.push(table.thirdReaderWarning);
  if (table.layoutWarning) warnings.push("Check row and column alignment, including unmarked cells."+
    ($("repair").hidden ? " If values shifted, crop one table and retry." : ""));
  if (table.fallback) warnings.push(table.visionPreparing === true ?
    "Apple Vision was still preparing on this Mac. Check the Tesseract result for missing rows, digits, and separators, or try again in a few minutes." :
    "Tesseract read the table without Apple Vision. Check for missing rows, digits, and separators, or retry when Vision is ready.");
  else if (!table.layoutWarning && table.estimated && !table.source) warnings.push("Estimated layout. Check column alignment.");
  if (unchecked > 0) {
    warnings.push(!table.checked ? "Second reading unavailable." :
      (unchecked===1 ? "1 cell lacks" : unchecked+" cells lack")+" a second reading.");
    if (table.unverified.size) warnings.push("Check the orange figures against the picture.");
    if (table.checked && unchecked>table.unverified.size) warnings.push("Dotted lines mark unchecked cells.");
  }
  if (table.masks.size) warnings.push(table.masks.size === 1 ?
    "One redacted cell left blank." : table.masks.size + " redacted cells left blank.");
  $("checked").classList.toggle("warn", !!warnings.length);
  $("checked").hidden = !warnings.length && (!!count || !!table.source || !!table.reused?.size);
  $("checked").textContent = warnings.length ? warnings.join(" ") :
    table.readings.size ? "All choices reviewed." : "Both readers agreed on all " + total + " cells.";
  $("choicesBar").hidden = !count;
  const weak = uncertainCount(table);
  const priority = table.flags.filter(f=>f.critical && needsReview(f)).length;
  $("hint").textContent = priority ?
    "Check red figures first ("+priority+")." + (weak>priority ? " Orange marks other readings to review." : "") :
    weak ? "Orange marks readings to check." : "Click to edit. Press Esc to leave the grid.";
  $("summary").textContent = weak ? weak + " uncertain" : "";
  if (!count) {
    table.reviewing = false;
    return;
  }
  $("reviewChoices").hidden = !weak;
  $("reviewChoices").textContent = table.reviewing==="uncertain" ? "Hide choices" : "Review choices";
  $("reviewChoices").setAttribute("aria-expanded", table.reviewing==="uncertain");
  $("resolvedChoices").hidden = count===weak;
  $("resolvedChoices").textContent = (table.reviewing==="resolved" ? "Hide " : "View ") + (count-weak) + " resolved";
  $("resolvedChoices").setAttribute("aria-expanded", table.reviewing==="resolved");
}
function cellInput({r,c}) {
  return $("grid").tBodies[0].rows[r].cells[c+1].firstChild;
}
function focusDifference(delta) {
  const table = tables[selected];
  if (!table?.reviewing) return;
  const count=choices(table).length;
  if (!count) return;
  table.cursor = (table.cursor + delta + count) % count;
  showDifference(true);
}
function canKeep(table,item) {
  return table.reviewing==="uncertain" && item.decided && item.chosen.trim() &&
    table.cells[item.r][item.c]===item.chosen &&
    !item.numberWarning && !item.contested && !item.reviewConflict && !table.checking && !table.validationError;
}
function showDifference(reveal) {
  $("grid").querySelector("td.current")?.classList.remove("current");
  const table = tables[selected];
  const items = table?.reviewing ? choices(table) : [];
  const item = items[table?.cursor];
  $("compare").hidden = !item;
  $("checked").hidden = $("choicesBar").hidden = true;
  $("snippet").removeAttribute("src");
  $("reviewPattern").hidden=true;
  $("cellContext").textContent=$("keepText").textContent="";
  for (const id of ["visionText","tessText","difference","summary","decisionReason","checked"]) $(id).textContent = "";
  if (!table) return;
  showSummary(table);
  if (!item) return;
  const count = items.length;
  const unresolved = table.flags.filter(needsReview);
  const amounts = unresolved.filter(f=>category(f)==="Figures").length;
  $("reviewFilters").hidden=table.reviewing!=="uncertain" || !amounts || amounts===unresolved.length;
  for (const [name,n] of [["All",unresolved.length],["Figures",amounts],["Labels",unresolved.length-amounts]]) {
    const filter=$("filter"+name);
    filter.textContent=name+" "+n;
    filter.setAttribute("aria-pressed",table.filter===name);
  }
  if (item.group && table.reviewing==="uncertain" && !Number.isInteger(table.filter)) {
    const active=table.filter===item.group;
    const similar=items.filter(f=>f.group===item.group).length;
    const group=$("reviewPattern");
    group.hidden=!active && (similar<2 || similar===count);
    group.value=active ? "All" : item.group;
    group.textContent=active ? "Reviewing "+item.group+"s · Show all ("+unresolved.length+")" :
      "Review "+similar+" "+item.group+" differences";
  }
  const page=table.rowsByPage?.findLast(p=>p.start<=item.r)?.page;
  $("cellContext").textContent=(page ? "Page "+page+" · " : "")+visibleContext(table,item);
  if (page && page!==table.pageShown) {
    $("pagePicker").value=String(page);
    sourceImage(table,page);
  }
  $("acceptChoice").hidden=!canKeep(table,item);
  $("keepText").textContent=$("acceptChoice").hidden ? "" : "Keep "+item.chosen;
  $("difference").textContent = columnName(item.c) + (item.r + 1) + " · " + (table.cursor + 1) + " of " + count;
  const priority = !!item.critical && needsReview(item);
  $("difference").classList.toggle("critical",priority);
  $("decisionReason").textContent = (priority ? "Check first. " : "") + explanation(item);
  for (const [i,id] of ["useVision","useTesseract"].entries()) {
    $(id).querySelector("span").textContent = table.labels[i];
    $(id).setAttribute("aria-pressed", table.cells[item.r][item.c] === (i ? item.second : item.vision));
  }
  $("previous").hidden = $("next").hidden = count < 2;
  // Bulk acceptance covers only non-numeric labels. Require an individual
  // choice for signs, units and any conflict the readers still contest.
  $("keepRemaining").hidden = table.reviewing!=="uncertain" || count<2 ||
    items.some(f=>category(f)!=="Labels" || f.critical || f.contested || f.reviewConflict || material(f));
  $("keepRemaining").textContent="Keep "+count+" labels as shown";
  const snippet = table.snippets?.[item.key];
  $("crop").hidden = !snippet;
  if (snippet) $("snippet").src = snippet;
  for (const [id,text] of [["visionText",item.vision],["tessText",item.second]]) {
    $(id).textContent = text || "Blank";
    $(id).classList.toggle("empty", text === "");
  }
  const td = cellInput(item).parentElement;
  td.classList.add("current");
  if (reveal) {
    if (!$("compare").contains?.(document.activeElement)) $("compare").focus?.({preventScroll:true});
    // Scroll the grid only. Keep the comparison and the source image in view.
    const scroller = $("grid").parentElement;
    const rect = td.getBoundingClientRect(), view = scroller.getBoundingClientRect();
    if (rect.left < view.left + 30 || rect.right > view.right - 1)
      scroller.scrollLeft += rect.left - view.left - (view.width - rect.width + 28) / 2;
    if (rect.top < view.top + 25 || rect.bottom > view.bottom - 1)
      scroller.scrollTop += rect.top - view.top - (view.height - rect.height + 23) / 2;
    const main = document.querySelector("main");
    const screen = main.getBoundingClientRect();
    const active = td.getBoundingClientRect();
    // The worksheet footer must not hide the cell being reviewed.
    if (active.bottom > screen.bottom - 4 && $("compare").getBoundingClientRect().top > screen.top)
      main.scrollTop += Math.min(active.bottom - screen.bottom + 6,
                                $("compare").getBoundingClientRect().top - screen.top);
  }
}
function unflag(item) {
  const input = cellInput(item);
  input.parentElement.classList.remove("flag","critical","current");
  input.removeAttribute("aria-describedby");
  input.removeAttribute("aria-description");
  input.title = input.value;
}
// A change anywhere in this table can change its inferred separators.
function resetFormatsAfterEdit(table) {
  if (!table.columnFormats.size) return "";
  table.columnFormats.clear();
  showTitle();
  return "Column formats reset for this table. Recheck separators after editing.";
}
function resolveDifference(item, value, reveal) {
  const table = tables[selected];
  const index = table.flags.indexOf(item);
  if (index === -1) return;
  const input = cellInput(item);
  const changed = table.cells[item.r][item.c] !== value;
  if (changed) {
    table.edited.add(item.key);
    table.reused?.delete(item.key);
  }
  input.value = table.cells[item.r][item.c] = value;
  input.classList.toggle("num", /[0-9%)]$/.test(value));
  unflag(item);
  table.flags.splice(index, 1);
  if (table.reviewing) {
    const count=choices(table).length;
    if (!count) table.reviewing=false;
    if (table.cursor>=count) table.cursor=0;
  }
  const message=discardRepair(table) || (changed ? resetFormatsAfterEdit(table) : "");
  if (changed) scheduleChecks();
  showDifference(reveal);
  refresh();
  notice(message);
}
function chooseReading(reader) {
  const table = tables[selected];
  const item = table?.reviewing && choices(table)[table.cursor];
  if (!item || pending || writing || pdf || (reader==="chosen" && !canKeep(table,item))) return;
  resolveDifference(item, item[reader], true);
  if ($("compare").hidden) $("grid").parentElement.focus?.();
}
function toggleChoices(group) {
  const table = tables[selected];
  table.filter="All";
  table.reviewing = table.reviewing===group ? false : group;
  table.cursor=0;
  showDifference(table.reviewing);
}
$("reviewChoices").onclick = () => toggleChoices("uncertain");
$("resolvedChoices").onclick = () => toggleChoices("resolved");
$("previous").onclick = () => focusDifference(-1);
$("next").onclick = () => focusDifference(1);
$("useVision").onclick = () => chooseReading("vision");
$("useTesseract").onclick = () => chooseReading("second");
function filterChoices(filter,preserve=false) {
  const table=tables[selected];
  if (table?.reviewing!=="uncertain") return;
  const current=preserve && choices(table)[table.cursor];
  table.filter=filter;
  table.cursor=current ? Math.max(0,choices(table).indexOf(current)) : 0;
  showDifference(true);
}
for (const name of ["All","Figures","Labels"]) $("filter"+name).onclick=()=>filterChoices(name);
$("reviewPattern").onclick=()=>{
  if (!$("reviewPattern").hidden) filterChoices($("reviewPattern").value,true);
};
$("acceptChoice").onclick=()=>{
  if (!$("acceptChoice").hidden) chooseReading("chosen");
};
$("compare").onkeydown=event=>{
  // Holding Enter on a reader button must not accept the next cell.
  if (event.repeat && event.key==="Enter") return event.preventDefault();
  if (event.key!=="k" || event.repeat || event.isComposing || event.defaultPrevented ||
      event.metaKey || event.ctrlKey || event.altKey || event.shiftKey ||
      (event.target!==$("compare") && event.target?.tagName!=="BUTTON") ||
      $("compare").hidden || $("acceptChoice").hidden) return;
  event.preventDefault();
  // Panel focus can survive scrolling to the grid. Reveal the readings
  // and warning first instead of confirming something offscreen.
  const view=document.querySelector("main").getBoundingClientRect();
  if ($("difference").getBoundingClientRect().top<Math.max(0,view.top) ||
      $("decisionReason").getBoundingClientRect().bottom>Math.min(innerHeight,view.bottom))
    return $("compare").scrollIntoView({block:"center"});
  if (!$("crop").hidden && ($("snippet").complete===false || $("snippet").naturalWidth===0)) return;
  chooseReading("chosen");
};
$("keepRemaining").onclick = () => {
  if (pending || writing || pdf) return;
  const table = tables[selected];
  if (table.reviewing!=="uncertain" || $("keepRemaining").hidden) return;
  const accepted=new Set(choices(table));
  if (table.repair || table.headingOpen) notice(discardRepair(table));
  accepted.forEach(unflag);
  table.flags = table.flags.filter(f=>!accepted.has(f));
  table.filter="All";
  table.reviewing=uncertainCount(table) ? "uncertain" : false;
  table.cursor = 0;
  showDifference(false);
  refresh();
};
// Switching drafts is reversible until the first edit or accepted OCR choice.
function showTitle() {
  $("titleCheck").hidden=!otherTitle || !!tables[0]?.columnFormats.size;
  $("titleLines").replaceChildren();
  if ($("titleCheck").hidden) return;
  const table=tables[0], count=table.titleOption.count;
  $("oneTitle").setAttribute("aria-pressed",count===1);
  $("twoTitles").setAttribute("aria-pressed",count===2);
  table.cells.slice(0,count).forEach(([line],r)=>{
    const cell=$("titleLines").appendChild(document.createElement("strong"));
    cell.textContent="Row "+(r+1);
    $("titleLines").appendChild(document.createElement("span")).textContent=line;
  });
}
function chooseTitle(count) {
  const table=tables[0];
  if (!otherTitle || otherTitle.titleOption.count!==count || writing || pending || pdf ||
      table.edited.size || table.columnFormats.size || table.flags.length!==table.readings.size) return;
  cancelPreview();
  confirmation=null;
  notice();
  tables[0]=otherTitle;
  otherTitle=table;
  renderTable();
  scheduleChecks(0);
}
$("oneTitle").onclick=()=>chooseTitle(1);
$("twoTitles").onclick=()=>chooseTitle(2);

// One layout check per table. Jumping to a row never accepts a reading.
const rowPanels=[
  {field:"reviewRow",pair:$("rowPair"),image:$("rowCrop"),jump:$("goToRow"),values:$("rowValues")},
  {field:"reviewLastRow",pair:$("lastRowPair"),image:$("lastRowCrop"),jump:$("goToLastRow"),values:$("lastRowValues")}
];
function showReviewRows(table) {
  const first=table?.reviewRow;
  $("rowCheck").hidden=!Number.isInteger(first) || !table.cells[first];
  for (const {field,pair,image,jump,values} of rowPanels) {
    const r=table?.[field];
    image.hidden=true;
    image.removeAttribute("src");
    values.textContent=jump.textContent="";
    jump.onclick=null;
    pair.hidden=$("rowCheck").hidden || !Number.isInteger(r) || !table.cells[r] ||
      (field==="reviewLastRow" && r<=first);
    if (pair.hidden) continue;
    const label="Row "+(r+1);
    jump.textContent=label;
    jump.setAttribute("aria-label","Go to row "+(r+1)+" in the preview");
    jump.onclick=()=>cellInput({r,c:0}).focus();
    values.setAttribute("aria-label",label+" in the preview");
    image.alt=label+" in the original";
    const crop=table[field+"Crop"];
    if (!table.masks.size && typeof crop==="string" && crop.length<=200_000 &&
        crop.startsWith("data:image/png;base64,")) {
      image.src=crop;
      image.hidden=false;
    }
  }
}

// A single shift affects the output only. Keep the source grid, OCR choices,
// image crops, and all checks in their original coordinate system.
function repairable(t) {
  return t && t===tables[0] && tables.length===1 && !t.source && !t.page && !t.rowsByPage &&
    !t.masks.size && !t.titleOption && !t.manualTitleRows && !t.reused?.size && !t.edited.size &&
    !t.columnFormats.size && t.flags.length===t.readings.size && !t.checking && !t.validationError;
}
function discardRepair(table) {
  if (!table?.repair && !table?.headingOpen) return "";
  table.headingOpen=false;
  table.gap=table.repair=confirmation=null;
  return "Shift canceled because the preview changed.";
}
function blankGap(t) {
  if (!t.gap) return false;
  const {r,c}=t.gap, key=r+":"+c;
  return t.cells[r][c]==="" && t.converted?.values?.[r]?.[c]==="" &&
    !t.readings.has(key) && !t.marked?.has(key) && !t.checks?.[r]?.[c];
}
const locationOf=({r,c})=>columnName(c)+(r+1);
// These are landmarks for the reviewer, never permission to discard a row.
function headingRows(t) {
  let first,last;
  const {values,percent}=t.converted;
  if (!Array.isArray(values) || !Array.isArray(percent) || values.length!==t.cells.length ||
      percent.length!==values.length || t.cells.some((row,r)=>values[r]?.length!==row.length ||
        percent[r]?.length!==row.length)) return {};
  t.cells.forEach((row,r)=>{
    if (row.some((v,c)=>(c || row.length===1) && !year.test(v.trim()) &&
        (Number.isFinite(values[r][c]) || /^[+−(-]?\s*\p{Sc}?\s*\d[\d,. ]*[%)]?$/u.test(v.trim())))) {
      first??=r;
      last=r;
    }
  });
  const styled=new Set(t.styles?.map(s=>s.r));
  let blank=-1;
  for (let r=first-1;r>=0;r--) {
    if (r===t.reviewRow || r===t.reviewLastRow || styled.has(r)) continue;
    if (t.cells[r].every((v,c)=>v==="" && values[r][c]==="" && percent[r][c]===false &&
        !t.checks?.[r]?.[c] && !t.decisions?.[r+":"+c] && !t.readings.has(r+":"+c) && !t.marked.has(r+":"+c))) {
      blank=r;
      break;
    }
  }
  return {first,last,blank,room:(t.cells.length+1)*t.cells[0].length<=30000};
}
function validHeading(text) {
  return text.length<=200 && !/[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u.test(text) &&
    /[^\s\p{Default_Ignorable_Code_Point}\u2800]/u.test(text);
}
function headingPosition(first) {
  const value=$("headingRow").value;
  return /^[1-9]\d*$/.test(value) && Number(value)<=first+1 ? Number(value)-1 : -1;
}
function showHeadings(t) {
  const change=t?.repair?.heading, toggle=$("fixHeadings"), panel=$("headingPanel");
  const anchors=$("headingAnchors"), input=$("headingText"), row=$("headingRow");
  const rows=repairable(t) && t.converted && !t.repair ? headingRows(t) : null;
  toggle.hidden=rows?.first==null || (!rows.room && rows.blank<0);
  toggle.textContent=t?.headingOpen ? "Cancel heading edit" : "Fix headings";
  toggle.setAttribute("aria-expanded",!!t?.headingOpen);
  panel.hidden=!change && (!t?.headingOpen || toggle.hidden);
  anchors.replaceChildren();
  $("headingPreview").textContent="";
  if (panel.hidden || change) {
    input.value="";
    row.value="1";
  }
  if (panel.hidden) return;
  const {first,last,blank,room}=change || rows;
  const delta=!change ? 0 : change.text ? 1 : -1;
  $("headingPreview").textContent=!change ? "Compare the first and last amounts with the picture." :
    change.text ? "Add A"+(change.at+1)+" as text · "+change.text : "Remove blank row "+(blank+1);
  for (const r of new Set([first,last])) {
    const line=anchors.appendChild(document.createElement("div"));
    line.textContent="Row "+(r+1)+(delta ? " → "+(r+1+delta) : "")+" · "+t.cells[r].map(v=>v || "—").join("  |  ");
    const source=rowPanels.find(({field,image})=>t[field]===r && !image.hidden);
    if (source) {
      const crop=anchors.appendChild(document.createElement("img"));
      crop.src=source.image.src;
      crop.alt=source.image.alt;
    }
  }
  $("headingActions").hidden=!!change;
  if (change) return;
  const at=headingPosition(first);
  row.max=String(first+1);
  row.disabled=!room || first===0;
  $("headingRange").textContent="Insert above row"+(first ? " (1–"+(first+1)+")" : "");
  $("headingLabel").textContent="Missing heading"+(at<0 ? "" : " in A"+(at+1));
  input.disabled=!room;
  $("addHeadingRow").disabled=!room || at<0 || !validHeading(input.value);
  $("headingHint").textContent=!room ? "Another row exceeds 30,000 cells." :
    at<0 ? "Choose a whole row number from 1 to "+(first+1)+"." :
    input.value && !validHeading(input.value) ? "Use one line of 1–200 visible characters." : "";
  $("removeHeadingRow").hidden=blank<0;
  $("removeHeadingRow").disabled=!!input.value;
  $("removeHeadingRow").textContent="Preview removing blank row "+(blank+1);
}
$("fixHeadings").onclick=()=>{
  const t=tables[selected];
  if (!repairable(t) || !t.converted || t.repair || pending || writing || pdf || $("fixHeadings").hidden) return;
  t.headingOpen=!t.headingOpen;
  confirmation=t.gap=null;
  closeFormats();
  notice();
  showSummary(t);
  if (t.headingOpen) {
    if (!$("toggle").hidden) setExpanded(true);
    $("headingPanel").scrollIntoView?.({block:"nearest"});
  }
};
$("headingRow").oninput=$("headingText").oninput=()=>showHeadings(tables[selected]);
function previewHeading(add) {
  const t=tables[selected];
  if (!repairable(t) || !t.headingOpen || !t.converted || t.repair || pending || writing || pdf) return;
  const rows=headingRows(t), raw=$("headingText").value;
  const at=add ? headingPosition(rows.first) : rows.blank;
  if (rows.first==null || at<0 || (add ? !rows.room || !validHeading(raw) : raw)) return;
  t.repair={heading:{...rows,at,text:add ? raw.trim() : ""},preview:t.converted};
  t.headingOpen=false;
  confirmation=t.gap=null;
  showSummary(t);
  refresh();
  $("headingPreview").focus?.();
}
$("addHeadingRow").onclick=()=>previewHeading(true);
$("removeHeadingRow").onclick=()=>previewHeading(false);
function showRepair(t) {
  const active=t?.repair, list=$("shiftPreview");
  showHeadings(t);
  $("repair").hidden=!active && !(repairable(t) && t.hasGap && t.converted && !t.headingOpen);
  $("shiftActions").hidden=true;
  $("restoreGrid").hidden=list.hidden=$("shiftNote").hidden=!active;
  list.replaceChildren();
  $("repairTitle").textContent="";
  if ($("repair").hidden) return;
  if (active?.heading) {
    $("repairTitle").textContent="Heading preview";
    list.hidden=true;
    return;
  }
  if (!active) {
    $("repairTitle").textContent="Select a blank cell to shift a row or column.";
    if (!blankGap(t)) return;
    const {r,c}=t.gap;
    $("shiftLeft").hidden=!t.cells[r].slice(c+1).some(Boolean);
    $("shiftUp").hidden=!t.cells.slice(r+1).some(row=>row[c]);
    $("shiftActions").hidden=$("shiftLeft").hidden && $("shiftUp").hidden;
    if (!$("shiftActions").hidden) $("repairTitle").textContent="Move into "+locationOf(t.gap);
    return;
  }
  $("repairTitle").textContent="Output preview · "+(active.up ? "Column up" : "Row left");
  const marked=new Set([...t.marked,...t.unverified,...t.flags.filter(needsReview).map(f=>f.key)]);
  for (const {from,to} of active.moves) {
    const line=list.appendChild(document.createElement("div"));
    line.appendChild(document.createElement("strong")).textContent=locationOf(from)+" → "+locationOf(to);
    const check=marked.has(from.r+":"+from.c);
    line.classList.toggle("warn",check);
    const raw=t.cells[from.r][from.c];
    const typed=convertedExample(active.preview,from.r,from.c);
    const detail=typed===undefined && /\d/.test(raw) ? " · Text" :
      typed!==undefined && /\d[.,]\d{3}\b/.test(raw) ? " = "+typed : "";
    line.appendChild(document.createElement("span")).textContent=(check ? "Check · " : "")+(raw || "Blank")+detail;
  }
}
function shift(up) {
  const t=tables[selected];
  if (!repairable(t) || pending || writing || pdf || t.repair || t.headingOpen || !blankGap(t)) return;
  const path=[];
  let {r,c}=t.gap;
  while (r<t.cells.length && c<t.cells[r].length) {
    path.push({r,c});
    if (up) r++; else c++;
  }
  if (!path.some(p=>t.cells[p.r][p.c])) return;
  // Rotate the selected empty cell to the end. Every source has one destination.
  const moves=path.map((to,i)=>({to,from:path[(i+1)%path.length]}));
  t.repair={moves,up,preview:t.converted};
  confirmation=null;
  closeFormats();
  notice();
  showSummary(t);
  $("shiftPreview").focus?.();
  $("repair").scrollIntoView?.({block:"nearest"});
}
$("shiftLeft").onclick=()=>shift(false);
$("shiftUp").onclick=()=>shift(true);
$("restoreGrid").onclick=()=>{
  const table=tables[selected];
  if (!table?.repair || pending || writing || pdf) return;
  const gap=table.gap;
  discardRepair(table);
  notice();
  showSummary(table);
  refresh();
  (gap ? cellInput(gap) : $("fixHeadings")).focus?.();
};
function shiftedOutput(t,data) {
  const {moves,preview,heading}=t.repair, out={...data};
  const invalid=new Error("The shift preview changed. Restore the original grid and check again.");
  if (!repairable(t) || (!heading && !blankGap(t))) throw invalid;
  if (heading) {
    const rows=headingRows(t);
    if (rows.first!==heading.first || rows.last!==heading.last || !Number.isInteger(heading.at) ||
        heading.at<0 || heading.at>rows.first ||
        (heading.text ? !rows.room || !validHeading(heading.text) : rows.blank!==heading.at)) throw invalid;
  }
  for (const field of ["values","percent","percentDigits"]) {
    if (field==="percentDigits" && !data[field] && !preview[field]) continue;
    const shown=preview[field], fresh=data[field];
    if (!Array.isArray(fresh) || !Array.isArray(shown) || fresh.length!==t.cells.length ||
        shown.length!==fresh.length || fresh.some((row,r)=>!Array.isArray(row) ||
          row.length!==t.cells[r].length || row.length!==shown[r]?.length ||
          row.some((value,c)=>value!==shown[r][c]))) throw invalid;
    if (heading) {
      if (heading.text) {
        const row=Array(fresh[0].length).fill(field==="values" ? "" : field==="percent" ? false : 0);
        if (field==="values") row[0]=heading.text;
        out[field]=fresh.slice();
        out[field].splice(heading.at,0,row);
      } else out[field]=fresh.filter((_,r)=>r!==heading.at);
      continue;
    }
    out[field]=data[field].map(row=>row.slice());
    for (const {from:{r,c},to} of moves) {
      out[field][to.r][to.c]=data[field][r][c];
    }
  }
  const destinations=new Map(moves?.map(({from,to})=>[from.r+":"+from.c,to]));
  for (const field of ["styles","generalFormats","highlights"]) {
    let items=data[field];
    // Keep formatting synthesizes bold on an empty first row. Explicit
    // source styles already disqualify that row in headingRows().
    if (field==="styles" && heading?.at===0 && !heading.text)
      items=items?.filter(s=>s.r!==0 || s.bold!==true || Object.keys(s).length!==3);
    if (items) out[field]=items.map(item=>{
      if (!heading) return {...item,...destinations.get(item.r+":"+item.c)};
      if (item.r<heading.at) return item;
      if (!heading.text && item.r===heading.at) throw invalid;
      return {...item,r:item.r+(heading.text ? 1 : -1)};
    });
  }
  if (data.widths && !heading && !t.repair.up) {
    out.widths=data.widths.slice();
    for (const {from,to} of moves) if (from.c>to.c)
      out.widths[to.c]=Math.max(data.widths[from.c],data.widths[to.c]);
  }
  return out;
}

function renderTable() {
  const table = tables[selected];
  closeFormats();
  showTitle();
  showReviewRows(table);
  showOriginal(table);
  const issues = new Map(table.flags.map(item => [item.key, item]));
  const {cells} = table;
  const width = cells[0].length;
  $("size").textContent = cells.length + (cells.length === 1 ? " row × " : " rows × ") + width + (width === 1 ? " column" : " columns");
  const grid = $("grid");
  grid.replaceChildren();
  displayedInputs.clear();
  const head = grid.createTHead().insertRow();
  addHeading(head, "");
  for (let c = 0; c < width; c++) {
    const letters = Math.max(...cells.slice(0, 200).map(row => row[c].length));
    addHeading(head, columnName(c)).style.minWidth = Math.min(215, Math.max(66, 22 + 7 * letters)) + "px";
  }
  const tbody = grid.createTBody();
  cells.forEach((row, r) => {
    const tr = tbody.insertRow();
    const number=addHeading(tr, r + 1);
    if (r===table.reviewRow || (r===table.reviewLastRow && !$("lastRowPair").hidden)) {
      number.classList.add("checkRow");
      number.setAttribute("aria-label","Check row "+(r+1)+" against the original");
    }
    row.forEach((raw, c) => {
      const input = tr.insertCell().appendChild(document.createElement("input"));
      const key=r+":"+c;
      displayedInputs.set(key,input);
      input.value = input.title = raw;
      input.setAttribute("aria-label", columnName(c) + (r + 1));
      input.autocomplete = "off";
      input.spellcheck = false;
      input.classList.toggle("num", /[0-9%)]$/.test(raw));
      const item = issues.get(key);
      if (table.reused?.has(key)) {
        input.parentElement.classList.add("remembered");
        input.title = "Applied a label you corrected earlier in this pane.";
      }
      if (table.masks.has(key)) {
        input.parentElement.classList.add("redacted");
        input.readOnly = true;
        input.title = "Redacted in the source. Left blank.";
        return;
      }
      if (item) {
        updateChoice(table,item,input);
      } else if (table.unverified.has(key)) {
        input.parentElement.classList.add("flag");
        input.title = "Only one reading available. Check against the picture.";
      } else if (table.checked && r>=table.manualTitleRows && typeof table.checks?.[r]?.[c] !== "string") {
        input.parentElement.classList.add("unchecked");
        input.title = "Only one reading available.";
      }
      input.addEventListener("input", () => {
        const message=discardRepair(table) || resetFormatsAfterEdit(table);
        table.edited.add(key);
        if (table.unverified.delete(key)) {
          input.parentElement.classList.remove("flag");
          if (table.checked) input.parentElement.classList.add("unchecked");
        }
        table.reused?.delete(key);
        input.parentElement.classList.remove("remembered");
        input.title = row[c] = input.value;
        if (item && table.flags.includes(item))
          resolveDifference(item, input.value, false);
        scheduleChecks();
        notice(message);
      });
      input.addEventListener("focus", () => {
        input.select();
        if (!table.repair) {
          table.gap={r,c};
          showRepair(table);
        }
        if (item && table.reviewing && table.flags.includes(item)) {
          selectChoice(table,item);
          showDifference(false);
        }
      });
      input.addEventListener("keydown", event => {
        if (event.isComposing || event.defaultPrevented || event.metaKey || event.ctrlKey || event.altKey) return;
        if (event.key==="Tab" && event.shiftKey && !$("shiftActions").hidden) {
          // Tabbing through another cell would change the selected blank.
          event.preventDefault();
          ($("shiftUp").hidden ? $("shiftLeft") : $("shiftUp")).focus();
        } else if (event.key === "Escape") {
          event.preventDefault();
          $("paste").focus();
        } else if (event.key === "Enter") {
          event.preventDefault();
          const step = event.shiftKey ? -1 : 1;
          for (let i=r+step; tbody.rows[i]; i+=step) {
            const next=tbody.rows[i].cells[c+1].firstChild;
            if (!next.readOnly) return next.focus();
          }
        }
      });
    });
  });
  grid.parentElement.scrollTo(0,0);
  showDifference(false);
  refresh();
  requestAnimationFrame(() => { if (tables[selected] === table) showDifference(true); });
}
function setExpanded(expanded) {
  $("toggle").setAttribute("aria-expanded", expanded);
  $("original").hidden = !expanded;
  $("zoom").hidden = !expanded;
}
function sourceImage(table, page) {
  table.pageShown=page;
  const preview=table.previews?.[page] || (page===table.page ? table.preview : null);
  $("picture").removeAttribute("src");
  if (preview) $("picture").src=preview;
  $("originalLabel").textContent="Original" +
    (page ? " · Page "+page : "");
  $("toggle").hidden=!preview;
  $("missingPage").hidden=!!preview || !page;
  $("missingPage").textContent=page && !preview ?
    "Check page "+page+" in the source PDF. No preview available." : "";
  $("original").classList.remove("big");
  $("zoom").title = "Enlarge original";
  $("zoom").setAttribute("aria-label", $("zoom").title);
  const showSource=$("rowCheck").hidden ? page!==table.page || !uncertainCount(table) || innerHeight >= 720
    : rowPanels.some(({pair,image})=>!pair.hidden && image.hidden);
  setExpanded(!!preview && showSource);
}
function showOriginal(table) {
  const pages=table.rowsByPage || [];
  $("previewPage").hidden=pages.length<2;
  $("pagePicker").replaceChildren(...pages.map(p=>new Option("Page "+p.page+" · row "+(p.start+1),p.page)));
  sourceImage(table,table.page);
}
$("pagePicker").onchange=()=>{
  sourceImage(tables[selected],Number($("pagePicker").value));
  if (!$("toggle").hidden) setExpanded(true);
};
// A scan may contain several vertical table blocks. Write one rectangular range
// with a blank separator row, so Excel can check the entire destination first.
function importingAll() {
  return tables.length > 1 && $("stack").checked;
}
function combinedCells(sources) {
  if (sources.length === 1) return sources[0].cells;
  const width = Math.max(...sources.map(t => t.cells[0].length));
  const height = sources.reduce((n,t) => n + t.cells.length + 1, -1);
  if (height * width > 30000) throw new Error("Insert these tables separately or crop to a smaller area.");
  const cells = [];
  for (const table of sources) {
    if (cells.length) cells.push(Array(width).fill(""));
    for (const row of table.cells) cells.push(row.concat(Array(width-row.length).fill("")));
  }
  return cells;
}
function conversionBody(sources, numbers) {
  const blockHeights = sources.length > 1 ? sources.map(t=>t.cells.length) : undefined;
  const redacted = sources.map(table=>Array.from(table.masks));
  const choices=confirmedFormats(sources);
  return JSON.stringify({cells:combinedCells(sources), numbers, blockHeights, redacted,
    confirmedFormats:choices.length ? choices : undefined});
}
// The final conversion must reproduce every number the user previewed. Use
// table-local coordinates in the UI and include each stacked spacer exactly once.
function confirmedFormats(sources,data) {
  const selections=[];
  let offset=0;
  for (const t of sources) {
    for (const [c,{mode,changes}] of t.columnFormats) {
      for (const change of changes) {
        const r=change.r, key=r+":"+c;
        if (t.cells[r][c]!==change.raw || t.masks.has(key) || t.edited.has(key) || t.readings.has(key) ||
            (data && (data.values?.[offset+r]?.[c]!==change[mode] || data.percent?.[offset+r]?.[c]!==false)))
          throw new Error("Column values changed. Reset column formats and check the preview.");
        selections.push([offset+r,c,mode]);
      }
    }
    offset+=t.cells.length+1;
  }
  return selections;
}
let previewTimer, previewRequest;
function cancelPreview() {
  closeFormats();
  clearTimeout(previewTimer);
  previewRequest?.abort();
  previewRequest = null;
  for (const table of tables) {
    if (!table.checking) continue;
    table.checking = false;
    table.validationError = "Recheck the number format before inserting.";
  }
}
// A late check for an old draft or locale must never authorize a write.
function scheduleChecks(delay=200) {
  cancelPreview();
  if (confirmation) notice();
  confirmation = null;
  const table = tables[selected];
  if (!table || pdf) return;
  if (table.headingOpen) notice(discardRepair(table));
  refresh();
  const sources = importingAll() ? tables : [table];
  const numbers = $("format").value;
  for (const source of sources) {
    source.checking = true;
    source.validationError = "";
    source.arithmetic = null;
  }
  updateReadings(sources);
  showDifference(false);
  const request = previewRequest = new AbortController();
  previewTimer = setTimeout(async()=>{
    try {
      const data = await post("convert", conversionBody(sources,numbers), request.signal);
      if (previewRequest === request) {
        confirmedFormats(sources,data);
        applyReports(sources,data);
        updateReadings(sources,data,numbers);
      }
    } catch (error) {
      if (previewRequest === request) {
        for (const t of sources) {
          t.checking = false;
          t.validationError = error.message;
        }
      }
    } finally {
      if (previewRequest === request) {
        previewRequest = null;
        showDifference(false);
      }
    }
  },delay);
}
function autoBlock(table, anchor, revision, beforeConversion=false) {
  if (!anchor?.address || !anchor.sheetId) return "Select a single, unmerged cell first.";
  if (tables.length > 1 && !importingAll()) return "Choose which table to insert.";
  for (const t of importingAll() ? tables : [table]) {
    if (t.repair) return "Check the shifted cells and insert manually.";
    if (t.columnFormats.size) return "Check your column format and insert manually.";
    const [level, reason] = assessment(t,beforeConversion);
    if (level === "review") return (tables.length>1 ? "Table "+(tables.indexOf(t)+1)+". " : "")+reason;
  }
  if (revision !== selectionRevision || (address && address !== anchor.address)) return "The selection changed.";
  return "";
}
// One deadline covers the original snapshot and any permitted image fallback.
// Keep Excel selection, conversion, and writes outside the recognition timer.
async function readSource(source, signal) {
  const request = new AbortController();
  let timer, cancel;
  const stopped = new Promise((_,reject) => {
    const stop = message => {
      reject(new Error(message));
      request.abort();
    };
    cancel = () => stop("Recognition canceled.");
    signal.addEventListener("abort", cancel, {once:true});
    timer = setTimeout(() => stop("Recognition reached the 8-second limit. Try a smaller crop."), 8000);
  });
  try {
    // Start synchronously and ignore late responses even if fetch ignores abort.
    return await Promise.race([requestSource(source,request.signal), stopped]);
  } finally {
    clearTimeout(timer);
    signal.removeEventListener("abort", cancel);
  }
}
async function requestSource(source, signal) {
  if (source.kind==="pdfInfo") return post("pdf",source.file,signal);
  if (source.kind==="pdfPage") return post("page",source.file,signal,source.page);
  if (source === "clipboard") return post("clipboard", null, signal);
  if (source === "example") source = await (await fetch("/example.png", {signal})).blob();
  if (signal.aborted) throw new Error("Recognition canceled.");
  if (source.pasted) {
    try { return await post("paste",source.pasted,signal); }
    catch (error) {
      if (!source.image || !error.allowImageFallback || signal.aborted) throw error;
      source = source.image;
    }
  }
  return post("read", source, signal);
}
async function captureAnchor() {
  try { return {anchor:await excel.capture()}; }
  catch (error) { return {captureError:error.message || "Choose one blank starting cell."}; }
}
$("cancelPages").onclick=()=>{
  pdf=null;
  notice();
  refresh();
  if (tables.length) scheduleChecks(0);
};
$("readPages").onclick=()=>{
  if (!pdf || pending || writing) return;
  try {
    const numbers=selectedPages($("pageRange").value,pdf.count);
    read({...pdf,numbers,kind:"pdfPlan",join:$("joinPages").checked});
  } catch (error) { notice(error.message,true); }
};
$("pageRange").onkeydown=event=>{ if (event.key==="Enter") $("readPages").click(); };
function recognize(source, signal) {
  if (source.kind!=="pdfPlan") return readSource(source,signal);
  return readPages(source,signal,readSource,(page,n,count)=>{
    $("loadingText").textContent="Page "+page+" · "+n+" of "+count;
  });
}
async function read(source) {
  if (writing || pending) return;
  confirmation = null;
  cancelPreview();
  const work = new AbortController();
  const plan=source.kind==="pdfPlan";
  const file=source.type==="application/pdf" || /\.pdf$/i.test(source.name || "");
  if (!plan) pdf=null;
  const auto = !file && !plan && source !== "example" && isExcel && $("autoInsert").checked;
  const revision = selectionRevision;
  const numbers = $("format").value;
  pending = work;
  startProgress();
  notice();
  refresh();
  try {
    if (file) {
      if (source.size>80_000_000) throw new Error("Choose a PDF under 80 MB.");
      const info=await readSource({kind:"pdfInfo",file:source},work.signal);
      if (pending!==work) return;
      selectedPages("1",info.pageCount);
      pdf={file:source,count:info.pageCount};
      if (info.pageCount>1) {
        $("pageRange").value="1-"+Math.min(20,info.pageCount);
        $("pageCount").textContent=info.pageCount+" pages in this PDF";
        $("joinPages").checked=false;
        return;
      }
      source={...pdf,kind:"pdfPlan",numbers:[1]};
    }
    // Dispatch the snapshot in the click handler, before any asynchronous
    // selection lookup. Never re-read the system clipboard after a delay.
    const [result, {anchor,captureError}] = await Promise.all([
      recognize(source,work.signal).then(result => {
        if (auto && pending === work) $("loadingText").textContent = "Checking destination…";
        return result;
      }), auto ? captureAnchor() : {}
    ]);
    if (pending !== work) return;
    const incoming = result.tables;
    if (!incoming?.length || incoming.some(t => !t.cells?.length || !t.cells[0]?.length ||
      t.cells.some(row => !Array.isArray(row) || row.length !== t.cells[0].length ||
        row.some(cell => typeof cell !== "string")))) throw new Error("No readable table found.");
    if (incoming.some(t => t.cells.length * t.cells[0].length > 30000)) throw new Error("Try cropping to fewer than 30,000 cells.");
    for (const t of incoming) {
      if (t.rowsByPage?.length>1) t.previews=result.pagePreviews;
      if (result.skippedPages?.length) t.skippedPages=result.skippedPages;
      if ((!t.source || t.source==="pdf-ocr") && typeof result.thirdReaderWarning === "string")
        t.thirdReaderWarning = result.thirdReaderWarning;
      const pageImage = result.pagePreviews?.[t.page] ??
        (t.page === incoming[0].page ? result.preview : undefined);
      t.preview = typeof pageImage==="string" && pageImage.startsWith("data:image/png;base64,") ? pageImage : null;
    }
    const alternative=incoming.length===1 && alternateTitle(incoming[0]);
    const prepared=incoming.map(t=>prepareReview(t));
    const option=alternative && prepareReview(alternative,alternative.titleOption.count);
    otherTitle=prepared[0].reused?.size || option?.reused?.size ? null : option;
    $("continuous").checked=false;
    tables=prepared;
    pdf=null;
    selected=0;
    $("tablePicker").replaceChildren(...tables.map((t,i) => new Option("Table " + (i+1) + " of " + tables.length,i)));
    $("tablePicker").hidden = tables.length === 1;
    $("reviewTitle").hidden = tables.length > 1;
    renderTable();
    document.querySelector("main").scrollTop = 0;
    if (auto) {
      const reason = captureError || autoBlock(tables[0], anchor, revision, true);
      if (reason) {
        notice("Auto-insert skipped. " + reason, true);
        scheduleChecks(0);
      }
      else await insertTable(anchor.address, numbers, {work, anchor, revision});
    } else scheduleChecks(0);
  } catch (error) {
    if (pending === work) {
      if (file) pdf=null;
      notice(error.message + (!pdf && tables.length ? " Still showing the previous picture." : ""), true);
    }
  } finally {
    if (pending === work) {
      pending = null;
      if (tables[selected]?.validationError && !previewRequest) scheduleChecks(0);
    }
    refresh();
  }
}
function clear() {
  cancelPreview();
  showRepair(null);
  $("columnChoices").hidden=true;
  $("columnSummary").textContent="";
  otherTitle=null;
  showTitle();
  showReviewRows(null);
  confirmation = null;
  displayedInputs.clear();
  tables = [];
  selected = 0;
  showDifference(false);
  $("grid").replaceChildren();
  $("picture").removeAttribute("src");
  $("pagePicker").replaceChildren();
  $("pageWarnings").textContent="";
  notice();
  refresh();
}
function selectionChanged() {
  selectionRevision++;
  if (!confirmation) return;
  confirmation = null;
  notice("Selection changed. Check the new start cell.",true);
  refresh();
}
function updateAddress(value) {
  if (value !== address) selectionChanged();
  address = value;
  refresh();
}
$("paste").onclick = () => {
  if (isExcel) read("clipboard");
  else notice("Open this pane in Excel, or paste a picture here with ⌘V.", true);
};
$("choose").onclick = $("drop").onclick = () => $("file").click();
$("file").onchange = () => {
  const file = $("file").files[0];
  $("file").value = "";
  if (file) read(file);
};
$("example").onclick = () => read("example");
$("cancel").onclick = () => {
  if (!pending) return;
  if (pdf?.count===1) pdf=null;
  pending.abort();
  pending = null;
  refresh();
  scheduleChecks(0);
};
$("toggle").onclick = () => setExpanded($("original").hidden);
$("zoom").onclick = () => {
  const big = $("original").classList.toggle("big");
  $("zoom").title = big ? "Fit original" : "Enlarge original";
  $("zoom").setAttribute("aria-label", $("zoom").title);
  $("original").scrollTo(0,0);
};
function selectTable(index) {
  selected = index;
  $("tablePicker").value = String(index);
  renderTable();
  document.querySelector("main").scrollTop = 0;
  if (!confirmation) notice();
  if (!importingAll()) scheduleChecks(0);
}
$("tablePicker").onchange = event => selectTable(Number(event.target.value));
$("format").onchange = () => {
  const reset=tables.some(table=>table.columnFormats.size);
  for (const table of tables) table.columnFormats.clear();
  showTitle();
  refresh();
  notice(discardRepair(tables[selected]));
  scheduleChecks(0);
  if (reset) notice("Column formats reset. The Numbers setting applies to all tables.");
};
$("clear").onclick = clear;
function showInserted(range,sources,ambiguous) {
  const notes = [];
  const has = key => sources.some(t=>t.arithmetic?.[key]?.length);
  const weak = sources.reduce((sum,t)=>sum+uncertainCount(t),0);
  if (sources.some(t=>t.repair)) notes.push("Shift applied. Check the new alignment and totals.");
  else if (sources.some(requiresLayoutReview)) notes.push("Verify row and column alignment.");
  if (has("groupingReview")) notes.push("Check the proposed number separators against the source.");
  if (has("scaleRisk")) notes.push("Check for a 1,000× error.");
  if (has("mixedCurrency")) notes.push("Check currency units.");
  if (sources.some(t=>t.arithmetic?.different)) notes.push("Check differences outside rounding tolerance.");
  if (has("caution")) notes.push("A close-up disagreed. Check the preview.");
  if (ambiguous) notes.push(ambiguous+" ambiguous "+(ambiguous===1 ? "number kept" : "numbers kept")+" as text.");
  if (has("unconverted")) notes.push("Some figures remain text.");
  if (has("mixedPercent")) notes.push("Check mixed percentage units.");
  if (weak) notes.push(weak+" uncertain "+(weak===1 ? "choice." : "choices."));
  const warn = notes.length > 0;
  if (sources.some(t=>t.masks.size)) notes.push("Redacted cells left blank.");
  notice(["Inserted in "+range+".",...notes].join(" "),warn);
}
async function insertTable(expected, numbers, auto) {
  cancelPreview();
  const table = tables[selected];
  if (auto) $("loadingText").textContent = "Checking numbers…";
  else writing = true;
  refresh();
  notice();
  try {
    const sources = importingAll() ? tables : [table];
    const continuous = !auto && sources.length>1 && $("continuous").checked;
    const plannedShift = table.repair;
    let data = await post("convert", conversionBody(sources,numbers), auto?.work.signal);
    if (auto && pending !== auto.work) return;
    if (plannedShift !== table.repair) throw new Error("Shift changed. Check the preview and insert again.");
    confirmedFormats(sources,data);
    const resolved = sources.flatMap(t=>t.flags.filter(f=>f.resolution));
    const newWarning = applyReports(sources,data);
    updateReadings(sources,data,numbers);
    showDifference(false);
    if (!auto) {
      const warnings = sources.filter(t=>assessment(t)[0]==="review");
      // A background validation of a hidden table is not an acknowledgement.
      // A second click must still refer to the same draft, findings and selection.
      const risky = warnings.some(t=>t.repair || t.skippedPages?.length || t.fallback || t.unverified.size || requiresLayoutReview(t) || t.arithmetic?.scaleRisk?.length ||
        t.arithmetic?.groupingReview?.length || t.arithmetic?.mixedCurrency?.length || t.edited.size);
      if (continuous || newWarning || resolved.some(needsReview) || risky || (sources.length>1 && warnings.length)) {
        const key=JSON.stringify([expected,selectionRevision,numbers,continuous,
          table.repair && (table.repair.heading || [table.gap.r,table.gap.c,table.repair.up]),
          sources.map(t=>[assessment(t),warningKey(t.arithmetic)])]);
        if (confirmation!==key) {
          confirmation=key;
          const first = warnings[0];
          if (first && first!==table) selectTable(tables.indexOf(first));
          const indices = warnings.map(t=>tables.indexOf(t)+1);
          const where = continuous && !indices.length ? "" :
            sources.length>1 && indices.length ?
            "Check "+(indices.length===1 ? "table " : "tables ")+indices.join(", ")+". " :
            first?.repair?.heading ? "Check the heading preview. " :
            first?.repair ? "Check the shift preview. " :
            first?.skippedPages?.length ? "Some PDF pages were skipped. " :
            requiresLayoutReview(first) ? "Check the table layout. " :
            first?.unverified.size ? "Check the figures with only one reading. " :
            first?.fallback ? "Check the fallback result. " : "Check the number warnings. ";
          const placement = continuous ? sectionStarts()+" " : "";
          return notice(where+placement+"Choose Insert anyway to keep these values.",true);
        }
      }
      confirmation=null;
    }
    decorate(data,sources,$("formatting").checked,$("fit").checked);
    if (table.repair) data=shiftedOutput(table,data);
    if (continuous) data=omitSpacers(data,sources);
    if (!$("highlight").checked) delete data.highlights;
    if (auto) {
      if (pending !== auto.work) return;
      const reason = autoBlock(table, auto.anchor, auto.revision);
      if (reason) return notice("Auto-insert skipped. " + reason, true);
      // Cancel is available through conversion, never while Excel is committing a write.
      $("loadingText").textContent = "Inserting into Excel…";
      pending = null;
      writing = true;
      refresh();
    }
    const range = auto ? await excel.insert(data, expected, auto.anchor) : await excel.insert(data, expected);
    if ($("learn").checked && !auto) corrections.learn(sources);
    showInserted(range,sources,data.ambiguous);
  } catch (error) {
    if (auto?.work.signal.aborted) return;
    for (const t of importingAll() ? tables : [table]) {
      t.checking = false;
      if (!t.arithmetic) t.validationError = "Couldn’t verify the selected number format.";
    }
    showSummary(table);
    notice(error.message, true);
    if (writing) updateAddress(await excel.destination().catch(() => ""));
  } finally {
    if (!auto?.work.signal.aborted) writing = false;
    refresh();
  }
}
$("insert").onkeydown = event => {
  if (event.repeat && event.key==="Enter") event.preventDefault();
};
$("insert").onclick = event => {
  if (confirmation && event?.detail>1) return;
  if (!$("insert").disabled) insertTable(address, $("format").value);
};
// The paste event exposes a snapshot only during this handler. Never fall
// through to the later contents of the Mac clipboard, even on a retry.
function pasteSource(clipboard) {
  // Some paste events expose a file only through DataTransfer.items. Both
  // lists describe the same paste. Do not count the same image twice.
  const items = Array.from(clipboard?.items || []);
  const files = clipboard?.files || [];
  const attachments = items.filter(item=>item.kind==="file");
  if (files.length>1 || attachments.length>1) throw new Error("Paste one table, image or PDF at a time.");
  const file = files[0] || attachments[0]?.getAsFile?.();
  // An accompanying text representation must never bypass PDF page review.
  if (file?.type==="application/pdf") return file;
  const html = clipboard?.getData?.("text/html") || "";
  const text = clipboard?.getData?.("text/plain") || "";
  if (!html && (Array.from(clipboard?.types || []).includes("text/html") ||
      items.some(item=>item.type==="text/html"))) {
    if (file?.type.startsWith("image/")) return file;
    throw new Error("The visible clipboard selection is unavailable. Try From Clipboard.");
  }
  if (/<table\b/i.test(html) || text.includes("\t")) {
    const data = {};
    if (html) {
      if (html.length > 2000000) throw new Error("Paste a smaller table or capture it as an image.");
      const bytes = new TextEncoder().encode(html);
      if (bytes.length > 2000000) throw new Error("Paste a smaller table or capture it as an image.");
      let binary = "";
      for (let i=0; i<bytes.length; i+=16384)
        binary += String.fromCharCode(...bytes.subarray(i,i+16384));
      data.clipboardHTML=btoa(binary);
    }
    if (text.includes("\t")) {
      if (text.length > 2000000 || new TextEncoder().encode(text).length > 2000000)
        throw new Error("Paste a smaller table or capture it as an image.");
      data.clipboardTSV=text;
    }
    return {pasted:JSON.stringify(data), image:file?.type.startsWith("image/") ? file : null};
  }
  if (supported(file)) return file;
  throw new Error("No table or image in this paste. Try From Clipboard.");
}
document.addEventListener("paste", event => {
  if (event.defaultPrevented || event.target.isContentEditable ||
      event.target.closest?.("input[type=text], input[type=number], #grid input, textarea, [contenteditable=true]")) return;
  event.preventDefault();
  if (writing || pending) return;
  try { read(pasteSource(event.clipboardData)); }
  catch (error) { notice(error.message, true); }
});
document.addEventListener("dragover", event => { event.preventDefault(); document.body.classList.add("drag"); });
document.addEventListener("dragleave", event => { if (!event.relatedTarget) document.body.classList.remove("drag"); });
const supported = file => file?.type.startsWith("image/") || file?.type==="application/pdf";
document.addEventListener("drop", event => {
  event.preventDefault();
  document.body.classList.remove("drag");
  const file = event.dataTransfer.files[0];
  if (event.dataTransfer.files.length>1) notice("Drop one file at a time.",true);
  else if (supported(file)) read(file);
  else notice("Drop an image or PDF here.", true);
});
async function connect() {
  try {
    await import("/excel.js");
    excel = window.LTExcel;
    isExcel = await excel.ready();
  } catch { isExcel = false; }
  $("connection").hidden = isExcel;
  refresh();
  if (!isExcel) return;
  try { await excel.watch(updateAddress, selectionChanged); }
  catch {
    updateAddress(await excel.destination().catch(() => ""));
    document.addEventListener("focusin", async () => {
      if (!writing) updateAddress(await excel.destination().catch(() => ""));
    });
  }
}
refresh();
connect();
