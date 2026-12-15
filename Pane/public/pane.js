import {selectedPages, collectPages} from "/document.js";
import {assessment as scanAssessment, sourceName, Corrections, decorate, material, needsReview, resolveReadings} from "/policy.js";
import {applyReports, validationWarning, numericWarnings, warningKey} from "/validation.js";

function assessment(t,beforeConversion=false) {
  const [level,message] = scanAssessment(t,beforeConversion);
  const warning = validationWarning(t);
  if (level === "review" && warning && !t.checking && !t.validationError &&
      (t.arithmetic?.scaleRisk?.length || t.arithmetic?.mixedCurrency?.length))
    return ["review",message+" "+warning];
  return level === "review" || !warning ? [level,message] : ["review",warning];
}

const corrections = new Corrections();
const displayedInputs = new Map();
const $ = id => document.getElementById(id);
const token = location.pathname.split("/")[1];
let excel, address = "", pending = null, tables = [], selected = 0, writing = false;
let isExcel = false, selectionRevision = 0;
let confirmation = null, pdf = null;
// Auto-insert is opt-in for this open pane. No restored state can trigger a write.
$("autoInsert").checked = false;
$("stack").checked = false;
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
  $("paste").disabled = $("choose").disabled = writing || !!pending;
  $("destination").textContent = address || "Select a cell";
  $("destination").title = address;
  $("autoInsert").disabled = !isExcel || !!pending || writing;
  $("stackOption").hidden = !$("autoInsert").checked && tables.length < 2;
  $("stack").disabled = !!pending || writing;
  $("insert").disabled = !address || !tables.length || !!pdf || !!pending || writing || !isExcel;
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
function prepareReview(table) {
  table.flags = [];
  table.filter = "All";
  table.edited = new Set();
  table.cursor = 0;
  table.reviewing = false;
  table.checked = 0;
  table.masks = new Set(table.redacted || []);
  table.labels = table.fallback ? ["First pass", "Second pass"] : ["Apple Vision", "Tesseract"];
  table.cells.forEach((row, r) => row.forEach((vision, c) => {
    const key = r + ":" + c;
    if (table.masks.has(key)) {
      row[c] = "";
      return;
    }
    const second = table.checks?.[r]?.[c];
    if (typeof second !== "string") return;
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
    table.flags.push({r, c, vision, second, key, decided, chosen:row[c],
      uncertain: !decided || result.uncertain || !!retry,
      corroborated: result?.corroborated, contested: result?.contested,
      reason: decided ? result.reason + original : "No automatic choice available. Kept the first reading."});
  }));
  // Accepting the existing choice dismisses its flag, but does not erase
  // independent evidence for other amounts in the same column.
  table.readings = new Map(table.flags.map(f=>[f.key,f]));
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
  if (!uncertain || table.filter==="All") return items;
  const filtered=items.filter(f=>category(f)===table.filter);
  if (filtered.length) return filtered;
  // Never hide the next kind of issue when a group is exhausted.
  table.filter="All";
  return items;
}
function category(f) {
  return f.numberWarning || /[\p{N}\p{Sc}%‰]|^\s*[-–—−]\s*$/u.test(f.vision+f.second) ? "Figures" : "Labels";
}
function visibleContext(table,item) {
  const name=item.c ? table.cells[item.r][0] : "";
  const first=item.r ? table.cells[0][item.c] : "";
  const labels=[name,first].map(v=>v.trim()).filter(Boolean);
  return labels.length ? labels.join(" · ") : (category(item)==="Figures" ? "Check amount or unit" : "Check label");
}
function explanation(f) {
  if (f.numberWarning) return "Check the number warning for this cell. " + f.reason;
  return f.resolution || (material(f) ? "Conflicting figures. " :
    f.uncertain ? "Uncertain. " : "") + f.reason;
}
function updateChoice(table,item,input) {
  input.parentElement.classList.toggle("flag",needsReview(item));
  input.setAttribute("aria-describedby","summary");
  input.title = table.labels[0] + " · " + (item.vision || "Blank") +
    "\n" + table.labels[1] + " · " + (item.second || "Blank") + "\n" + explanation(item);
  input.setAttribute("aria-description", input.title);
}
function updateReadings(sources,data,numbers) {
  let offset=0;
  for (const table of sources) {
    const current = table.reviewing && choices(table)[table.cursor];
    resolveReadings(table,numbers==="automatic" ? data : null,offset);
    offset+=table.cells.length+1;
    if (current) {
      // Keep the same cell selected if validation finishes during review.
      table.reviewing=needsReview(current) ? "uncertain" : "resolved";
      if (!choices(table).includes(current)) table.filter="All";
      table.cursor=choices(table).indexOf(current);
    }
    if (table===tables[selected]) {
      for (const item of table.flags) updateChoice(table,item,displayedInputs.get(item.key));
    }
  }
}
function showTotals(table) {
  const report = table.arithmetic;
  const summary = $("totals");
  const marked = new Set();
  for (const key of numericWarnings) {
    for (const [r,c] of report?.[key] || []) marked.add(r+":"+c);
  }
  for (const key of table.marked || []) {
    if (!marked.has(key)) displayedInputs.get(key)?.parentElement.classList.remove("numericWarning");
  }
  for (const key of marked) displayedInputs.get(key)?.parentElement.classList.add("numericWarning");
  table.marked = marked;
  summary.hidden = !report || !(report.exact || report.rounded || report.different || marked.size);
  summary.textContent = "";
  if (summary.hidden) return;
  const parts = [];
  if (report.exact) parts.push(report.exact + (report.exact === 1 ? " check matches" : " checks match"));
  if (report.rounded) parts.push(report.rounded + " within rounding");
  if (report.different) {
    const where = report.issues.map(([r,c]) => columnName(c)+(r+1)).join(", ");
    parts.push(report.different + " outside rounding (" + where + ")");
  }
  for (const [key,label] of [["scaleRisk","Check for a 1,000× error"],["mixedCurrency","Check currency units"],
       ["caution","Check close-up"],["ambiguous","Ambiguous separators"],
       ["unconverted","Kept as text"],["mixedPercent","Mixed percentage units"]]) {
    const coordinates = report[key];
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
  const total = table.cells.length * table.cells[0].length;
  const unchecked = table.source && table.source!=="pdf-ocr" ? 0 : total - table.checked - table.masks.size;
  const warnings = [];
  if (table.thirdReaderWarning) warnings.push(table.thirdReaderWarning);
  if (table.layoutWarning) warnings.push("Compare each amount with its row and column headings. If they don’t line up, crop one table and retry.");
  if (table.fallback) warnings.push("Tesseract read the table without Apple Vision. Check for missing rows, digits, and separators, or retry when Vision is ready.");
  else if (!table.layoutWarning && table.estimated && !table.source) warnings.push("Estimated layout. Check column alignment.");
  if (unchecked > 0) warnings.push(!table.checked ?
    "Second reading unavailable." : unchecked + " cells lack a second reading. Look for dotted lines.");
  if (table.masks.size) warnings.push(table.masks.size === 1 ?
    "One redacted cell left blank." : table.masks.size + " redacted cells left blank.");
  $("checked").classList.toggle("warn", !!warnings.length);
  $("checked").hidden = !warnings.length && (!!count || !!table.source || !!table.reused?.size);
  $("checked").textContent = warnings.length ? warnings.join(" ") :
    table.readings.size ? "All choices reviewed." : "Both readers agreed on all " + total + " cells.";
  $("choicesBar").hidden = !count;
  if (!count) {
    table.reviewing = false;
    $("summary").textContent = "";
    $("hint").textContent = "Click a cell to edit it.";
    return;
  }
  const weak = uncertainCount(table);
  $("hint").textContent = weak ? "Orange marks readings to check." : "Click a cell to edit it.";
  $("summary").textContent = weak ? weak + " uncertain" : "";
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
function showDifference(reveal) {
  $("grid").querySelector("td.current")?.classList.remove("current");
  const table = tables[selected];
  const items = table?.reviewing ? choices(table) : [];
  const item = items[table?.cursor];
  $("compare").hidden = !item;
  $("checked").hidden = $("choicesBar").hidden = true;
  $("snippet").removeAttribute("src");
  $("cellContext").textContent=$("acceptChoice").textContent="";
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
  $("cellContext").textContent=visibleContext(table,item);
  const page=table.rowsByPage?.findLast(p=>p.start<=item.r)?.page;
  if (page && page!==table.pageShown) {
    $("pagePicker").value=String(page);
    sourceImage(table,page);
  }
  $("acceptChoice").hidden=table.reviewing!=="uncertain" || !item.decided ||
    !!item.numberWarning || !!item.contested || !item.chosen;
  $("acceptChoice").textContent=$("acceptChoice").hidden ? "" : "Keep "+item.chosen;
  $("difference").textContent = columnName(item.c) + (item.r + 1) + " · " + (table.cursor + 1) + " of " + count;
  $("decisionReason").textContent = explanation(item);
  for (const [i,id] of ["useVision","useTesseract"].entries()) {
    $(id).querySelector("span").textContent = table.labels[i];
    $(id).setAttribute("aria-pressed", table.cells[item.r][item.c] === (i ? item.second : item.vision));
  }
  $("previous").hidden = $("next").hidden = count < 2;
  // Bulk acceptance covers only non-numeric labels. Require an individual
  // choice for signs, units and any conflict the readers still contest.
  $("keepRemaining").hidden = table.reviewing!=="uncertain" || count<2 ||
    items.some(f=>category(f)!=="Labels" || f.contested || material(f));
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
  input.parentElement.classList.remove("flag","current");
  input.removeAttribute("aria-describedby");
  input.removeAttribute("aria-description");
  input.title = input.value;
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
  if (changed) scheduleChecks();
  showDifference(reveal);
  refresh();
  notice();
}
function chooseReading(reader) {
  const table = tables[selected];
  const item = table?.reviewing && choices(table)[table.cursor];
  if (item) resolveDifference(item, item[reader], true);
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
for (const name of ["All","Figures","Labels"]) $("filter"+name).onclick=()=>{
  const table=tables[selected];
  if (table?.reviewing!=="uncertain") return;
  table.filter=name;
  table.cursor=0;
  showDifference(true);
};
$("acceptChoice").onclick=()=>{
  if (!$("acceptChoice").hidden) chooseReading("chosen");
};
$("keepRemaining").onclick = () => {
  const table = tables[selected];
  if (table.reviewing!=="uncertain" || $("keepRemaining").hidden) return;
  const accepted=new Set(choices(table));
  accepted.forEach(unflag);
  table.flags = table.flags.filter(f=>!accepted.has(f));
  table.filter="All";
  table.reviewing=uncertainCount(table) ? "uncertain" : false;
  table.cursor = 0;
  showDifference(false);
  refresh();
};
function renderTable() {
  const table = tables[selected];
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
    addHeading(tr, r + 1);
    row.forEach((raw, c) => {
      const input = tr.insertCell().appendChild(document.createElement("input"));
      displayedInputs.set(r+":"+c,input);
      input.value = input.title = raw;
      input.setAttribute("aria-label", columnName(c) + (r + 1));
      input.autocomplete = "off";
      input.spellcheck = false;
      input.classList.toggle("num", /[0-9%)]$/.test(raw));
      const item = issues.get(r + ":" + c);
      if (table.reused?.has(r+":"+c)) {
        input.parentElement.classList.add("remembered");
        input.title = "Applied a label you corrected earlier in this pane.";
      }
      if (table.masks.has(r + ":" + c)) {
        input.parentElement.classList.add("redacted");
        input.readOnly = true;
        input.title = "Redacted in the source. Left blank.";
        return;
      }
      if (item) {
        updateChoice(table,item,input);
      } else if (table.checked && typeof table.checks?.[r]?.[c] !== "string") {
        input.parentElement.classList.add("unchecked");
        input.title = "Only one reading available.";
      }
      input.addEventListener("input", () => {
        table.edited.add(r+":"+c);
        table.reused?.delete(r+":"+c);
        input.parentElement.classList.remove("remembered");
        input.title = row[c] = input.value;
        if (item && table.flags.includes(item))
          resolveDifference(item, input.value, false);
        scheduleChecks();
        notice();
      });
      input.addEventListener("focus", () => {
        input.select();
        if (item && table.reviewing && table.flags.includes(item)) {
          table.reviewing=needsReview(item) ? "uncertain" : "resolved";
          if (!choices(table).includes(item)) table.filter="All";
          table.cursor = choices(table).indexOf(item);
          showDifference(false);
        }
      });
      input.addEventListener("keydown", event => {
        if (event.key === "Enter") tbody.rows[r+(event.shiftKey ? -1 : 1)]?.cells[c+1]?.firstChild.focus();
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
  setExpanded(!!preview && (page!==table.page || !uncertainCount(table) || innerHeight >= 720));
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
  return JSON.stringify({cells:combinedCells(sources), numbers, blockHeights, redacted});
}
let previewTimer, previewRequest;
function cancelPreview() {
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
async function readPages(plan,signal) {
  const results=[];
  let cells=0, imageBytes=0;
  for (const [i,page] of plan.numbers.entries()) {
    if (signal.aborted) throw new Error("Recognition canceled.");
    $("loadingText").textContent="Page "+page+" · "+(i+1)+" of "+plan.numbers.length;
    const result=await readSource({kind:"pdfPage",file:plan.file,page},signal)
      .catch(error=>{ throw new Error("Page "+page+". "+error.message); });
    if (result.page!==page || result.pageCount!==plan.count || !Array.isArray(result.tables))
      throw new Error("Couldn’t verify this PDF page. Reopen the file.");
    imageBytes+=(result.preview?.length || 0);
    for (const t of result.tables) {
      cells+=t.cells.reduce((sum,row)=>sum+row.length,0);
      imageBytes+=Object.values(t.snippets || {}).reduce((sum,s)=>sum+s.length,0);
    }
    if (cells>30000 || imageBytes>48_000_000)
      throw new Error("Select fewer pages to stay within the table and preview limits.");
    results.push(result);
  }
  return collectPages(results,plan.join);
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
      (source.kind==="pdfPlan" ? readPages(source,work.signal) : readSource(source,work.signal)).then(result => {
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
    tables = incoming.map(prepareReview);
    pdf=null;
    selected = 0;
    for (const t of tables) {
      if (t.rowsByPage?.length>1) t.previews=result.pagePreviews;
      if (result.skippedPages?.length) t.skippedPages=result.skippedPages;
      if ((!t.source || t.source==="pdf-ocr") && typeof result.thirdReaderWarning === "string")
        t.thirdReaderWarning = result.thirdReaderWarning;
      const pageImage = result.pagePreviews?.[t.page] ??
        (t.page === tables[0].page ? result.preview : undefined);
      t.preview = typeof pageImage==="string" && pageImage.startsWith("data:image/png;base64,") ? pageImage : null;
    }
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
  refresh();
  notice();
  scheduleChecks(0);
};
$("clear").onclick = clear;
async function insertTable(expected, numbers, auto) {
  cancelPreview();
  const table = tables[selected];
  if (auto) $("loadingText").textContent = "Checking numbers…";
  else writing = true;
  refresh();
  notice();
  try {
    const sources = importingAll() ? tables : [table];
    const data = await post("convert", conversionBody(sources,numbers), auto?.work.signal);
    if (auto && pending !== auto.work) return;
    const resolved = sources.flatMap(t=>t.flags.filter(f=>f.resolution));
    const newWarning = applyReports(sources,data);
    updateReadings(sources,data,numbers);
    showDifference(false);
    if (!auto) {
      const warnings = sources.filter(t=>assessment(t)[0]==="review");
      // A background validation of a hidden table is not an acknowledgement.
      // A second click must still refer to the same draft, findings and selection.
      const risky = warnings.some(t=>t.skippedPages?.length || t.fallback || t.layoutWarning || t.arithmetic?.scaleRisk?.length ||
        t.arithmetic?.mixedCurrency?.length || t.edited.size);
      if (newWarning || resolved.some(needsReview) || risky || (sources.length>1 && warnings.length)) {
        const key=JSON.stringify([expected,selectionRevision,numbers,
          sources.map(t=>[assessment(t),warningKey(t.arithmetic)])]);
        if (confirmation!==key) {
          confirmation=key;
          const first = warnings[0];
          if (first && first!==table) selectTable(tables.indexOf(first));
          const indices = warnings.map(t=>tables.indexOf(t)+1);
          const where = sources.length>1 && indices.length ?
            "Check "+(indices.length===1 ? "table " : "tables ")+indices.join(", ")+". " :
            first?.skippedPages?.length ? "Some PDF pages were skipped. " :
            first?.layoutWarning ? "Check the table layout. " :
            first?.fallback ? "Check the fallback result. " : "Check the number warnings. ";
          return notice(where+"Choose Insert anyway to keep these values.",true);
        }
      }
      confirmation=null;
    }
    decorate(data,sources,$("formatting").checked,$("fit").checked);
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
    const weak = sources.reduce((sum,t) => sum + uncertainCount(t),0);
    const masked = sources.reduce((sum,t) => sum + t.masks.size,0);
    const differences = sources.reduce((sum,t) => sum + (t.arithmetic?.different || 0),0);
    const flags = sources.some(t => t.arithmetic?.caution?.length);
    const ambiguous = data.ambiguous || 0;
    const unconverted = sources.some(t=>t.arithmetic?.unconverted?.length);
    const mixed = sources.some(t=>t.arithmetic?.mixedPercent?.length);
    const currency = sources.some(t=>t.arithmetic?.mixedCurrency?.length);
    const scale = sources.some(t=>t.arithmetic?.scaleRisk?.length);
    const layout = sources.some(t=>t.layoutWarning);
    notice("Inserted in " + range + "." +
      (layout ? " Verify row and column alignment." : "") +
      (scale ? " Check for a 1,000× error." : "") +
      (currency ? " Check currency units." : "") +
      (differences ? " Check differences outside rounding tolerance." : "") +
      (flags ? " A close-up disagreed. Check the preview." : "") +
      (ambiguous ? " " + ambiguous + " ambiguous " + (ambiguous===1 ? "number kept" : "numbers kept") + " as text." : "") +
      (unconverted ? " Some figures remain text." : "") +
      (mixed ? " Check mixed percentage units." : "") +
      (weak ? " " + weak + " uncertain " + (weak === 1 ? "choice." : "choices.") : "") +
      (masked ? " Redacted cells left blank." : ""),
      !!weak || !!differences || flags || !!ambiguous || unconverted || mixed || currency || scale || layout);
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
$("insert").onclick = () => {
  if (!$("insert").disabled) insertTable(address, $("format").value);
};
// The paste event exposes a snapshot only during this handler. Never fall
// through to the later contents of the Mac clipboard, even on a retry.
function pasteSource(clipboard) {
  const files = [...(clipboard?.files || [])];
  if (files.length>1) throw new Error("Paste one table, image or PDF at a time.");
  const file = files[0];
  const html = clipboard?.getData?.("text/html") || "";
  const text = clipboard?.getData?.("text/plain") || "";
  if (!html && [...(clipboard?.types || [])].includes("text/html")) {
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
  if (event.target.closest?.("input[type=text], #grid input, textarea, [contenteditable=true]")) return;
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
