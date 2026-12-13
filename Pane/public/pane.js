import {assessment as scanAssessment, sourceName, Corrections, decorate} from "/policy.js";
import {applyReports, validationWarning} from "/validation.js";

function assessment(t) {
  const [level,message] = scanAssessment(t);
  const warning = validationWarning(t);
  return level === "review" || !warning ? [level,message] : ["review",warning];
}

const corrections = new Corrections();
const $ = id => document.getElementById(id);
const token = location.pathname.split("/")[1];
let excel, address = "", pending = null, tables = [], selected = 0, writing = false;
let isExcel = false, selectionRevision = 0;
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
function refresh() {
  $("empty").hidden = !!pending || tables.length > 0;
  $("review").hidden = !!pending || !tables.length;
  $("loading").hidden = !pending;
  $("paste").disabled = $("choose").disabled = writing || !!pending;
  $("destination").textContent = address || "Select a cell";
  $("destination").title = address;
  $("autoInsert").disabled = !isExcel || !!pending || writing;
  $("stackOption").hidden = !$("autoInsert").checked && tables.length < 2;
  $("stack").disabled = !!pending || writing;
  $("insert").disabled = !address || !tables.length || !!pending || writing || !isExcel;
  $("insert").textContent = writing ? "Inserting…" : importingAll() ? "Insert all tables" : "Insert table";
  $("review").inert = writing;
  $("undo").hidden = !excel?.canUndo?.();
  $("undo").disabled = !!pending || writing;
  $("preferences").hidden = !!pending;
  $("fitOption").hidden = !$("formatting").checked;
  for (const id of ["format","formatting","fit","highlight","learn","forget"])
    $(id).disabled = !!pending || writing;
  $("forget").hidden = !corrections.entries.size;
}
async function post(route, body, signal) {
  const response = await fetch("/api/" + route, {
    method:"POST", mode:"cors", cache:"no-store", redirect:"error",
    headers:{"X-LocalTable-Token":token}, body, signal
  });
  if (response.status === 413) throw new Error("This picture is too large. Crop the table and try again.");
  if (response.status === 504) throw new Error("Recognition took too long. Please retry with a smaller crop.");
  if (!response.ok) throw new Error("LocalTable couldn’t process this request. Check that the Mac helper is running.");
  const result = await response.json();
  if (result.error) throw new Error(result.error);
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
    table.flags.push({r, c, vision, second, key, decided, chosen:row[c],
      uncertain: !decided || result.uncertain, corroborated: result?.corroborated, contested: result?.contested,
      reason: decided ? result.reason : "No automatic choice available. Kept the first reading."});
  }));
  table.initialCount = table.flags.length;
  table.scanReport = table.arithmetic;
  if ($("learn").checked) corrections.capture(table);
  return table;
}
function uncertainCount(table) {
  return table.flags.filter(item => item.uncertain).length;
}
function showTotals(table) {
  const report = table.arithmetic;
  const summary = $("totals");
  const caution = report?.caution || [];
  summary.hidden = !report || !(report.exact + report.rounded + report.different + caution.length + (report.ambiguous?.length || 0));
  summary.textContent = "";
  if (summary.hidden) return;
  const parts = [];
  if (report.exact) parts.push(report.exact + (report.exact === 1 ? " check matches" : " checks match"));
  if (report.rounded) parts.push(report.rounded + " within rounding");
  if (report.different) {
    const where = report.issues.map(([r,c]) => columnName(c)+(r+1)).join(", ");
    parts.push(report.different + " outside rounding (" + where + ")");
  }
  if (caution.length) parts.push("Check " + caution.map(([r,c]) => columnName(c)+(r+1)).join(", "));
  if (report.ambiguous?.length) parts.push("Kept as text (" +
    report.ambiguous.slice(0,8).map(([r,c])=>columnName(c)+(r+1)).join(", ") +
    (report.ambiguous.length>8 ? ", …" : "") + ")");
  summary.classList.toggle("warn",report.different > 0 || !!caution.length || !!report.ambiguous?.length);
  summary.textContent = parts.join(" · ");
}
function showSummary(table) {
  showTotals(table);
  const [level, message] = assessment(table);
  const status = $("confidence");
  status.dataset.level=level;
  const title=document.createElement("strong");
  title.textContent = ({ready:"Ready",check:"Check",review:"Review needed"})[level] +
    " · " + sourceName(table) + (table.page ? " · Page " + table.page : "");
  status.replaceChildren(title, document.createTextNode(message +
    (table.thirdChecks ? " PP-OCRv5 checked "+table.thirdChecks+(table.thirdChecks===1 ? " cell." : " cells.") : "") +
    (table.reused?.size ? " Applied "+table.reused.size+" saved label edits." : "")));
  const count = table.flags.length;
  const total = table.cells.length * table.cells[0].length;
  const unchecked = table.source ? 0 : total - table.checked - table.masks.size;
  const warnings = [];
  if (table.fallback) warnings.push("Estimated layout. Two Tesseract passes.");
  else if (table.estimated && !table.source) warnings.push("Estimated layout. Check column alignment.");
  if (unchecked > 0) warnings.push(!table.checked ?
    "Second reading unavailable." : unchecked + " cells lack a second reading. Look for dotted lines.");
  if (table.masks.size) warnings.push(table.masks.size === 1 ?
    "One redacted cell left blank." : table.masks.size + " redacted cells left blank.");
  $("checked").classList.toggle("warn", !!warnings.length);
  $("checked").hidden = !warnings.length && (!!count || !!table.source || !!table.reused?.size);
  $("checked").textContent = warnings.length ? warnings.join(" ") :
    table.initialCount ? "All choices reviewed." : "Both readers agreed on all " + total + " cells.";
  $("choicesBar").hidden = !count;
  if (!count) {
    table.reviewing = false;
    $("hint").textContent = "Click a cell to edit it.";
    return;
  }
  const resolved = table.flags.filter(item => item.decided).length;
  const weak = uncertainCount(table);
  $("summary").textContent = resolved + " auto-selected" + (weak ? " · " + weak + " uncertain" : "");
  $("reviewChoices").textContent = table.reviewing ? "Hide choices" : "Review choices";
  $("reviewChoices").setAttribute("aria-expanded", table.reviewing);
}
function cellInput({r,c}) {
  return $("grid").tBodies[0].rows[r].cells[c+1].firstChild;
}
function focusDifference(delta) {
  const table = tables[selected];
  if (!table?.flags.length) return;
  table.cursor = (table.cursor + delta + table.flags.length) % table.flags.length;
  showDifference(true);
}
function showDifference(reveal) {
  $("grid").querySelector("td.current")?.classList.remove("current");
  const table = tables[selected];
  const item = table?.reviewing ? table.flags[table.cursor] : null;
  $("compare").hidden = !item;
  $("checked").hidden = $("choicesBar").hidden = true;
  $("snippet").removeAttribute("src");
  for (const id of ["visionText","tessText","difference","summary","decisionReason","checked"]) $(id).textContent = "";
  if (!table) return;
  showSummary(table);
  if (!item) return;
  const count = table.flags.length;
  $("difference").textContent = columnName(item.c) + (item.r + 1) + " · " + (table.cursor + 1) + " of " + count;
  $("decisionReason").textContent = (item.uncertain ? "Uncertain. " : "") + item.reason;
  for (const [i,id] of ["useVision","useTesseract"].entries()) {
    $(id).querySelector("span").textContent = table.labels[i];
    $(id).setAttribute("aria-pressed", table.cells[item.r][item.c] === (i ? item.second : item.vision));
  }
  $("previous").hidden = $("next").hidden = $("keepRemaining").hidden = count < 2;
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
  if (table.cells[item.r][item.c] !== value) {
    table.edited.add(item.key);
    table.reused?.delete(item.key);
    scheduleChecks();
  }
  input.value = table.cells[item.r][item.c] = value;
  input.classList.toggle("num", /[0-9%)]$/.test(value));
  unflag(item);
  table.flags.splice(index, 1);
  table.cursor = index < table.flags.length ? index : 0;
  showDifference(reveal);
  refresh();
  notice();
}
function chooseReading(reader) {
  const table = tables[selected];
  const item = table?.flags[table.cursor];
  if (item) resolveDifference(item, item[reader], true);
}
$("reviewChoices").onclick = () => {
  const table = tables[selected];
  table.reviewing = !table.reviewing;
  showDifference(table.reviewing);
};
$("previous").onclick = () => focusDifference(-1);
$("next").onclick = () => focusDifference(1);
$("useVision").onclick = () => chooseReading("vision");
$("useTesseract").onclick = () => chooseReading("second");
$("keepRemaining").onclick = () => {
  const table = tables[selected];
  table.flags.forEach(unflag);
  table.flags = [];
  table.cursor = 0;
  showDifference(false);
  refresh();
};
function renderTable() {
  const table = tables[selected];
  const issues = new Map(table.flags.map(item => [item.key, item]));
  const {cells} = table;
  const width = cells[0].length;
  $("size").textContent = cells.length + (cells.length === 1 ? " row × " : " rows × ") + width + (width === 1 ? " column" : " columns");
  $("hint").textContent = table.flags.length ? "Orange marks different readings. Review is optional." : "Click a cell to edit it.";
  const grid = $("grid");
  grid.replaceChildren();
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
        input.parentElement.classList.add("flag");
        input.setAttribute("aria-describedby","summary");
        input.title = table.labels[0] + " · " + (item.vision || "Blank") +
          "\n" + table.labels[1] + " · " + (item.second || "Blank") +
          "\n" + (item.uncertain ? "Uncertain. " : "") + item.reason;
        input.setAttribute("aria-description", input.title);
      } else if (table.checked && typeof table.checks?.[r]?.[c] !== "string") {
        input.parentElement.classList.add("unchecked");
        input.title = "Only one reading available.";
      }
      input.addEventListener("input", () => {
        table.edited.add(r+":"+c);
        table.reused?.delete(r+":"+c);
        input.parentElement.classList.remove("remembered");
        input.title = row[c] = input.value;
        scheduleChecks();
        if (item && input.parentElement.classList.contains("flag"))
          resolveDifference(item, input.value, false);
        notice();
      });
      input.addEventListener("focus", () => {
        input.select();
        if (item && input.parentElement.classList.contains("flag")) {
          table.cursor = table.flags.indexOf(item);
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
  return JSON.stringify({cells:combinedCells(sources), numbers, blockHeights});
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
  const table = tables[selected];
  if (!table) return;
  const sources = importingAll() ? tables : [table];
  const numbers = $("format").value;
  for (const source of sources) {
    source.checking = true;
    source.validationError = "";
    source.arithmetic = null;
  }
  showSummary(table);
  const request = previewRequest = new AbortController();
  previewTimer = setTimeout(async()=>{
    try {
      const data = await post("convert", conversionBody(sources,numbers), request.signal);
      if (previewRequest === request) applyReports(sources,data);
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
        showSummary(table);
      }
    }
  },delay);
}
function autoBlock(table, anchor, revision) {
  if (!anchor?.address || !anchor.sheetId) return "Select a single, unmerged cell first.";
  if (tables.length > 1 && !importingAll()) return "Choose which table to insert.";
  for (const t of importingAll() ? tables : [table]) {
    const [level, reason] = assessment(t);
    if (level === "review") return (tables.length>1 ? "Table "+(tables.indexOf(t)+1)+". " : "")+reason;
  }
  if (revision !== selectionRevision || (address && address !== anchor.address)) return "The selection changed.";
  return "";
}
async function read(source) {
  if (writing || pending) return;
  cancelPreview();
  const work = new AbortController();
  const auto = source !== "example" && isExcel && $("autoInsert").checked;
  const revision = selectionRevision;
  const numbers = $("format").value;
  pending = work;
  $("loadingText").textContent = "Reading on this Mac…";
  notice();
  refresh();
  try {
    let anchor, captureError;
    if (auto) {
      try { anchor = await excel.capture(); }
      catch (error) { captureError = error.message || "Choose one blank starting cell."; }
      if (pending !== work) return;
    }
    if (source === "example") source = await (await fetch("/example.png", {signal:work.signal})).blob();
    const result = source === "clipboard"
      ? await post("clipboard", null, work.signal) : await post("read", source, work.signal);
    if (pending !== work) return;
    const incoming = result.tables;
    if (!incoming?.length || incoming.some(t => !t.cells?.length || !t.cells[0]?.length ||
      t.cells.some(row => !Array.isArray(row) || row.length !== t.cells[0].length ||
        row.some(cell => typeof cell !== "string")))) throw new Error("No readable table found.");
    if (incoming.some(t => t.cells.length * t.cells[0].length > 30000)) throw new Error("Try cropping to fewer than 30,000 cells.");
    tables = incoming.map(prepareReview);
    selected = 0;
    const preview = result.preview?.startsWith("data:image/png;base64,");
    $("picture").removeAttribute("src");
    if (preview) $("picture").src = result.preview;
    $("originalLabel").textContent = tables.some(t=>t.source==="pdf" || t.skippedPages?.length)
      ? "Original · Page " + (tables[0].page || 1) : "Original";
    $("toggle").hidden = !preview;
    $("original").classList.remove("big");
    setExpanded(!!preview && (!tables[0].flags.length || innerHeight >= 720));
    $("tablePicker").replaceChildren(...tables.map((t,i) => new Option("Table " + (i+1) + " of " + tables.length,i)));
    $("tablePicker").hidden = tables.length === 1;
    $("reviewTitle").hidden = tables.length > 1;
    renderTable();
    document.querySelector("main").scrollTop = 0;
    if (auto) {
      const reason = captureError || autoBlock(tables[0], anchor, revision);
      if (reason) {
        notice("Auto-insert skipped. " + reason, true);
        scheduleChecks(0);
      }
      else await insertTable(anchor.address, numbers, {work, anchor, revision});
    } else scheduleChecks(0);
  } catch (error) {
    if (pending === work) notice(error.message + (tables.length ? " Still showing the previous picture." : ""), true);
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
  tables = [];
  selected = 0;
  showDifference(false);
  $("grid").replaceChildren();
  $("picture").removeAttribute("src");
  notice();
  refresh();
}
function updateAddress(value) {
  if (value !== address) selectionRevision++;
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
  pending?.abort();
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
$("tablePicker").onchange = event => { selected = Number(event.target.value); renderTable(); notice(); scheduleChecks(0); };
$("format").onchange = () => {
  $("numberNote").hidden = $("format").value !== "automatic";
  notice();
  scheduleChecks(0);
};
$("clear").onclick = clear;
async function insertTable(expected, numbers, auto) {
  cancelPreview();
  const table = tables[selected];
  if (auto) $("loadingText").textContent = "Preparing cells…";
  else writing = true;
  refresh();
  notice();
  try {
    const sources = importingAll() ? tables : [table];
    const data = await post("convert", conversionBody(sources,numbers), auto?.work.signal);
    if (auto && pending !== auto.work) return;
    const newWarning = applyReports(sources,data);
    showSummary(table);
    if (!auto && newWarning)
      return notice("Check the number warnings. Click Insert again to keep these values.",true);
    decorate(data,sources,$("formatting").checked,$("fit").checked);
    if (!$("highlight").checked) delete data.highlights;
    if (auto) {
      if (pending !== auto.work) return;
      const reason = autoBlock(table, auto.anchor, auto.revision);
      if (reason) return notice("Auto-insert skipped. " + reason, true);
      // Cancel is available through conversion, never while Excel is committing a write.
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
    notice("Inserted in " + range + "." +
      (differences ? " Check differences outside rounding tolerance." : "") +
      (flags ? " A close-up disagreed. Check the preview." : "") +
      (ambiguous ? " " + ambiguous + " ambiguous " + (ambiguous===1 ? "number kept" : "numbers kept") + " as text." : "") +
      (weak ? " " + weak + " uncertain " + (weak === 1 ? "choice." : "choices.") : "") +
      (masked ? " Redacted cells left blank." : ""), !!weak || !!differences || flags || !!ambiguous);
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
document.addEventListener("paste", event => {
  if (event.target.closest?.("input[type=text], #grid input, textarea, [contenteditable=true]")) return;
  const file = [...(event.clipboardData?.files || [])].find(supported);
  if (isExcel) { event.preventDefault(); read("clipboard"); }
  else if (file) { event.preventDefault(); read(file); }
});
document.addEventListener("dragover", event => { event.preventDefault(); document.body.classList.add("drag"); });
document.addEventListener("dragleave", event => { if (!event.relatedTarget) document.body.classList.remove("drag"); });
const supported = file => file?.type.startsWith("image/") || file?.type==="application/pdf";
document.addEventListener("drop", event => {
  event.preventDefault();
  document.body.classList.remove("drag");
  const file = event.dataTransfer.files[0];
  if (supported(file)) read(file);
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
  try { await excel.watch(updateAddress); }
  catch {
    updateAddress(await excel.destination().catch(() => ""));
    document.addEventListener("focusin", async () => {
      if (!writing) updateAddress(await excel.destination().catch(() => ""));
    });
  }
}
refresh();
connect();
