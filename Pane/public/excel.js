import { Office, Excel } from "/office/index.js";

const selectionHint = "Select a single, unmerged starting cell in Excel.";
const changedHint = "The selection changed. Check the destination and click Insert again.";
const occupiedHint = "The destination contains data, formulas, or merged cells. Choose a blank area.";

class ReviewError extends Error {}

// A task pane opened in a regular browser has no workbook. Never treat a timeout
// as permission to insert or to request the Mac clipboard.
async function ready() {
  let timer;
  try {
    const info = await Promise.race([
      Office.onReady(),
      new Promise(resolve => { timer = setTimeout(() => resolve(null), 10000); })
    ]);
    return info?.host === Office.HostType.Excel && typeof Excel.run === "function";
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
}

async function destination() {
  try {
    return await Excel.run(async context => {
      // getSelectedRange refuses discontiguous selections.
      const first = context.workbook.getSelectedRange().getCell(0, 0);
      first.load("address");
      const merged = first.getMergedAreasOrNullObject();
      await context.sync();
      if (!merged.isNullObject) throw new ReviewError(selectionHint);
      return first.address;
    });
  } catch {
    throw new ReviewError(selectionHint);
  }
}

// Automatic writes must start at one explicitly selected cell. A range's
// top-left cell is only a valid shortcut for the manual Insert button.
function loadSelection(book, strict) {
  const selection = book.getSelectedRange();
  const range = strict ? selection : selection.getCell(0, 0);
  const sheet = range.worksheet;
  range.load("address,rowIndex,columnIndex,rowCount,columnCount");
  sheet.load("id");
  return {range, sheet};
}

function singleCell(range) {
  return range.rowCount === 1 && range.columnCount === 1;
}

async function capture() {
  try {
    const snapshot = await Excel.run(async context => {
      const {range, sheet} = loadSelection(context.workbook, true);
      const merged = range.getMergedAreasOrNullObject();
      await context.sync();
      if (!singleCell(range) || !merged.isNullObject || !range.address || !sheet.id)
        throw new ReviewError(selectionHint);
      // Never retain an Office proxy across the time spent reading a picture.
      const anchor = Object.freeze({address: range.address, sheetId: sheet.id});
      // Only the starting cell is known until recognition returns the grid.
      capturedCell = {anchor, sheetId: sheet.id, row: range.rowIndex, col: range.columnIndex,
        height: 1, width: 1};
      return anchor;
    });
    await observeEdits();
    return snapshot;
  } catch {
    throw new ReviewError(selectionHint);
  }
}

// Subscribe to both cell changes and switching sheets. A slow response for
// a previous selection must not replace a more recent address.
let selectionEvents = 0;
async function watch(callback, onSelectionEvent) {
  let revision = 0;
  async function update() {
    const current = ++revision;
    const address = await destination().catch(() => "");
    if (current === revision) callback(address);
  }
  function changed() {
    selectionEvents++;
    onSelectionEvent?.();
    return update();
  }
  try {
    await Excel.run(async context => {
      const sheets = context.workbook.worksheets;
      sheets.onSelectionChanged.add(changed);
      sheets.onActivated.add(changed);
      await context.sync();
    });
  } catch {
    throw new ReviewError("Excel couldn’t follow the selection. Reopen the pane to refresh it.");
  }
  refreshUndo = update;
  await update();
}

function cellsForExcel({values, percent, percentDigits}) {
  const width = values?.[0]?.length;
  if (!Array.isArray(values) || !width || !Array.isArray(percent) || values.length !== percent.length) {
    throw new ReviewError("Choose a table with at least one row and column.");
  }
  const invalid = new ReviewError("The table is incomplete. Read the picture again.");
  const hasDigits = percentDigits !== undefined;
  if (hasDigits && (!Array.isArray(percentDigits) || percentDigits.length !== values.length)) throw invalid;
  return values.map((row, r) => {
    if (!Array.isArray(row) || !Array.isArray(percent[r]) ||
        row.length !== width || percent[r].length !== width) throw invalid;
    if (hasDigits && (!Array.isArray(percentDigits[r]) || percentDigits[r].length !== width)) throw invalid;
    return row.map((value, c) => {
      if (typeof percent[r][c] !== "boolean") throw invalid;
      if (hasDigits) {
        const n = percentDigits[r][c];
        if (!Number.isInteger(n) || n < 0 || n > 14 || (!percent[r][c] && n !== 0)) throw invalid;
      }
      if (Number.isFinite(value)) return {type: "Double", basicValue: value};
      if (typeof value !== "string" || percent[r][c]) throw invalid;
      if (value.length > 32767) throw new ReviewError("A cell exceeds Excel’s 32,767-character limit.");
      // Typed strings preserve dates and leading zeros. Unlike Range.values, they
      // don't submit untrusted text beginning with =, + or - to the formula parser.
      return value === "" ? {type: "Empty"} : {type: "String", basicValue: value};
    });
  });
}

// One in-memory undo record for the open pane. Never keep live Excel proxy
// objects, add helper sheets, or roll back unrelated work via a global Undo.
let lastInsert = null, busy = false, pendingEdit = null, refreshUndo = null, capturedCell = null;
let eventsRegistered = false;
function canUndo() { return !!lastInsert && !lastInsert.changed && !busy; }

// Event addresses are worksheet-relative A1 ranges. Unknown addresses on the
// affected sheet invalidate the operation rather than guessing they are safe.
function overlaps(area, event) {
  if (event.worksheetId && event.worksheetId !== area.sheetId) return false;
  if (typeof event.address !== "string" || !event.address) return true;
  const bottom = area.row + area.height, right = area.col + area.width;
  const column = letters => [...letters].reduce((n,ch) => 26*n + ch.charCodeAt(0)-64, 0);
  const type = event.changeType || "";
  return event.address.replace(/'(?:[^']|'')*'!/g,"").split(",").some(part => {
    const range = part.slice(part.lastIndexOf("!")+1).trim().toUpperCase().replace(/\$/g,"");
    const m = /^([A-Z]{0,3})(\d{0,7})(?::([A-Z]{0,3})(\d{0,7}))?$/.exec(range);
    if (!m || (!m[1] && !m[2]) || (m[3] === undefined && !(m[1] && m[2]))) return true;
    const firstRow = Number(m[2]) || 1, firstCol = column(m[1]) || 1;
    const lastRow = Number(m[4] ?? m[2]) || 1048576;
    const lastCol = column(m[3] ?? m[1]) || 16384;
    if (firstRow > lastRow || firstCol > lastCol) return true;
    const rows = firstRow <= bottom && lastRow > area.row;
    const cols = firstCol <= right && lastCol > area.col;
    // A row insertion above a range can move it without touching its old address.
    if (/Inserted|Deleted/.test(type)) {
      if (type.startsWith("Row")) return firstRow <= bottom;
      if (type.startsWith("Column")) return firstCol <= right;
      return (rows && firstCol <= right) || (cols && firstRow <= bottom);
    }
    return rows && cols;
  });
}

function noteChange(event, formatting) {
  if (event.source !== "Remote" && event.triggerSource === "ThisLocalAddin") return;
  for (const area of [capturedCell, pendingEdit, lastInsert]) {
    if (!area || area.changed) continue;
    // Format events lack triggerSource on some hosts. Our own formatting may
    // arrive after sync. Verify local styles via readback and the undo snapshot.
    if (formatting && event.source !== "Remote" && area.submitted) continue;
    if (!overlaps(area,event)) continue;
    area.changed = true;
    if (area === lastInsert && !busy && refreshUndo) refreshUndo().catch(() => {});
  }
}

// Keep the handlers for this pane's lifetime, not one pair per insertion.
// Notifications complement snapshots. Office does not make the read and
// mutation batches atomic, and a coauthor event can arrive after the write.
async function observeEdits() {
  if (eventsRegistered) return;
  eventsRegistered = true;
  try {
    await Excel.run(async context => {
      const sheets = context.workbook.worksheets;
      if (sheets.onChanged?.add) {
        sheets.onChanged.add(event => noteChange(event, false));
        await context.sync();
      }
      if (sheets.onFormatChanged?.add) {
        sheets.onFormatChanged.add(event => noteChange(event, true));
        await context.sync();
      }
    });
  } catch { /* Older hosts can still use the range and formatting checks. */ }
}

// The text of an image can never introduce arbitrary Excel directives.
function validNumberFormat(code) {
  return typeof code === "string" && !(code.startsWith('"') && code.includes("%")) &&
    /^((?:"(?:[$£€¥₹₩₽]|(?:R\$|USD|EUR|GBP|JPY|CNY|CAD|AUD|CHF|INR|HKD|NZD|SGD|SEK|NOK|DKK|MXN|BRL|ZAR|PLN|CZK|HUF|RON|KRW|RUB) )")?(?:#,##)?0(?:\.0{1,14})?%?)(?:;\(\1\))?$/.test(code);
}

function presentation(data, height, width) {
  const invalid = new ReviewError("Invalid formatting. Retry without picture formatting.");
  const {styles = [], generalFormats:defaults = [], highlights = [], widths = []} = data;
  if (![styles, defaults, highlights, widths].every(Array.isArray)) throw invalid;
  if (widths.length && widths.length !== width) throw invalid;
  if (widths.length > 128) throw new ReviewError("Resize up to 128 columns at once. Disable column resizing and try again.");
  if (widths.some(n => !Number.isFinite(n) || n < 1 || n > 1500)) throw invalid;
  const numbers = data.percent.map((row, r) => row.map((flag, c) => {
    if (!flag) return null;
    const places = data.percentDigits?.[r][c] ?? 2;
    return places ? "0." + "0".repeat(places) + "%" : "0%";
  }));
  let formats = null;
  function position(item) {
    if (!item || typeof item !== "object") throw invalid;
    const {r,c} = item;
    if (!Number.isInteger(r) || !Number.isInteger(c) || r < 0 || c < 0 || r >= height || c >= width)
      throw invalid;
  }
  function formatAt(r,c) {
    if (height * width > 2000) throw new ReviewError(
      "Format or highlight up to 2,000 cells at once. Use a smaller crop or disable formatting and highlights.");
    if (!formats) formats = Array.from({length:height}, () => Array.from({length:width}, () => ({})));
    return formats[r][c].format ??= {};
  }
  function fill(f, color) {
    if (typeof color !== "string" || !/^#[0-9a-f]{6}$/i.test(color)) throw invalid;
    f.fill = {pattern:"Solid", color, tintAndShade:0};
    const [r,g,b] = color.slice(1).match(/../g).map(hex => {
      const n = parseInt(hex,16)/255;
      return n <= .04045 ? n/12.92 : ((n+.055)/1.055)**2.4;
    });
    const dark = .2126*r + .7152*g + .0722*b < .179;
    f.font = {...f.font, color: dark ? "#FFFFFF" : "#000000", tintAndShade:0};
  }
  const generalFormats = [];
  for (const item of defaults) {
    position(item);
    const {r,c,numFormat} = item, value = data.values[r][c];
    if (!validNumberFormat(numFormat) || !Number.isFinite(value) || data.percent[r][c] ||
        !compatibleAmount(numFormat,value)) throw invalid;
    generalFormats.push({r,c,numFormat});
  }
  for (const item of styles) {
    position(item);
    const {r,c,bold,indent,numFormat} = item;
    if (numFormat != null) {
      if (!validNumberFormat(numFormat)) throw invalid;
      if (Number.isFinite(data.values[r][c]) && numFormat.includes("%") === data.percent[r][c])
        numbers[r][c] = numFormat;
    }
    if (bold === true) (formatAt(r,c).font ??= {}).bold = true;
    if (item.fill) fill(formatAt(r,c), item.fill);
    if (indent) {
      if (!Number.isInteger(indent) || indent < 0 || indent > 250) throw invalid;
      const f = formatAt(r,c);
      f.horizontalAlignment = "Left";
      f.indentLevel = indent;
    }
    for (const edge of ["top","bottom"]) {
      if (!item[edge]) continue;
      if (!["single","double"].includes(item[edge])) throw invalid;
      const borders = formatAt(r,c).borders ??= {};
      borders[edge] = {style:item[edge] === "double" ? "Double" : "Continuous"};
    }
  }
  // Yellow confidence markings always take precedence over the picture's fill.
  for (const item of highlights) {
    position(item);
    fill(formatAt(item.r,item.c), "#FFF2A8");
  }
  // A literal "=A1" and an actual =A1 formula can have identical text and
  // calculated value. Ask Excel to disambiguate that case in the same batch.
  const formulaLikeText = data.values.some(row => row.some(v => typeof v === "string" && v.startsWith("=")));
  return {numbers:numbers.some(row => row.some(Boolean)) ? numbers : null, generalFormats, formats, widths, formulaLikeText};
}

// Only unescaped semicolons separate sections. Discard accounting padding
// and keep literal parentheses for sign checks. Other literals must not be
// mistaken for placeholders or separators.
function formatSections(code) {
  return code.replace(/"[^"]*"|\\.|_.|\*./g, token => {
    if (token.startsWith("_") || token === "* ") return "";
    if (token === "\\(" || token === "\\)") return token[1];
    return "!";
  }).split(";");
}

// White and workbook palette colors can hide values on a blank sheet.
const ordinaryColor = /^\[(?:black|blue|cyan|green|magenta|red|yellow)\]/i;

// A blank cell may already display ordinary amounts as percentages, dates,
// scaled thousands, or nothing at all. Keep compatible numeric templates.
function compatibleAmount(code, value) {
  if (/^general$/i.test(code)) return true;
  // Explicit source currencies get their own format in presentation().
  // A plain amount must never acquire a unit from the destination cell.
  // Conditions override the usual positive/negative/zero section order.
  if (/\[\s*[<>=]/.test(code)) return false;
  const parts = formatSections(code);
  if (parts.length > 4) return false;
  const section = (value < 0 ? parts[1] : value === 0 ? parts[2] : undefined) ?? parts[0];
  const mask = section.replace(ordinaryColor,"").trim();
  const match = /^[-() ]*(?:#,##)?[0#]+(?:\.([0#]+))?[-() ]*$/.exec(mask);
  if (!match || (value === 0 && !mask.includes("0"))) return false;
  if (value < 0 && parts.length > 1 && !/[-(]/.test(mask)) return false;
  if (value > 0 && /[-(]/.test(mask)) return false;
  return Number(value.toFixed(Math.min(15,match[1]?.length || 0))) === value;
}

// A fourth section can suppress every label (e.g. ";;;") or substitute
// literal text. Require the real text placeholder in that section.
function compatibleText(code) {
  if (typeof code !== "string" || !code) return false;
  const parts = formatSections(code);
  if (parts.length > 4) return false;
  const text = parts.length === 4 ? parts[3] : parts.find(part => part.includes("@"));
  return text === undefined || text.trim().replace(ordinaryColor,"") === "@";
}

function checkInheritedFormats(target, cells, plan, automatic) {
  const existing = target.numberFormat;
  function setNumber(r,c,code) {
    plan.numbers ??= cells.map(row => row.map(() => null));
    plan.numbers[r][c] = code;
  }
  cells.forEach((row,r) => row.forEach((cell,c) => {
    if (cell.type === "Empty") return;
    const code = existing?.[r]?.[c];
    if (typeof code !== "string" || !code)
      throw new ReviewError("Excel couldn’t verify the destination number formats. Choose a different area.");
    if (plan.numbers?.[r][c] ||
        (cell.type === "String" ? compatibleText(code) : compatibleAmount(code,cell.basicValue))) return;
    if (automatic) throw new ReviewError(
      "The destination format could hide or misrepresent values. Select a blank area or click Insert to use General for those cells.");
    // Manual insert replaces only the conflicting masks. The original
    // format is included in the same undo record as a source-supplied one.
    setNumber(r,c,"General");
  }));
  // Decide after checking inherited formats, before the Undo snapshot.
  // These defaults must never override a template or bypass its checks.
  for (const {r,c,numFormat} of plan.generalFormats) {
    if (!plan.numbers?.[r][c] && /^general$/i.test(existing[r][c])) setNumber(r,c,numFormat);
  }
}

// Range.getCellProperties reads the entire rectangle in a single batch. Select
// only attributes the add-in changes when creating the inverse formatting patch.
function inverseFormat(actual, patch) {
  if (!patch.format) return {};
  const f = {}, mask = patch.format, current = actual.format;
  if (mask.font) {
    f.font = {};
    if (mask.font.bold) f.font.bold = current.font.bold;
    if (mask.font.color) {
      f.font.color = current.font.color;
      f.font.tintAndShade = current.font.tintAndShade ?? 0;
    }
  }
  if (mask.fill) {
    if (["RectangularGradient","LinearGradient"].includes(current.fill.pattern))
      throw new ReviewError("The destination has a gradient. Choose a different area or disable formatting and highlights.");
    f.fill = !current.fill.pattern || current.fill.pattern === "None" ?
      {pattern:"None"} : {...current.fill};
  }
  if (mask.indentLevel) {
    f.indentLevel = current.indentLevel;
    f.horizontalAlignment = current.horizontalAlignment;
  }
  if (mask.borders) {
    f.borders = {};
    for (const edge of Object.keys(mask.borders)) {
      const border = current.borders?.[edge];
      f.borders[edge] = !border?.style || border.style === "None" ? {style:"None"} : {...border};
    }
  }
  return {format:f};
}
function queueSnapshot(target, plan) {
  target.load("address,valueTypes,formulas,values,numberFormat,rowHidden,columnHidden");
  const view = target.getVisibleView();
  view.load("rowCount");
  const formulaCells = plan.formulaLikeText && target.getSpecialCellsOrNullObject("Formulas");
  const props = plan.formats && target.getCellProperties({format:{
    font:{bold:true,color:true,tintAndShade:true},
    fill:{pattern:true,color:true,tintAndShade:true,patternColor:true,patternTintAndShade:true},
    borders:{style:true,color:true,weight:true,tintAndShade:true},
    horizontalAlignment:true, indentLevel:true
  }});
  const columns = plan.widths.map((_, c) => {
    const format = target.getColumn(c).format;
    format.load("columnWidth,useStandardWidth");
    return format;
  });
  return () => ({
    address:target.address,
    // Mixed visibility returns null. Check the visible row count for filters
    // even when no rows have been manually hidden.
    visible:target.rowHidden === false && target.columnHidden === false &&
      view.rowCount === target.values.length && columns.every(col => col.columnWidth > 0),
    values:target.values.map(row => row.slice()),
    types:target.valueTypes.map(row => row.slice()),
    formulas:target.formulas.map(row => row.slice()),
    hasFormulas:plan.formulaLikeText && formulaCells.isNullObject !== true,
    numbers:plan.numbers && plan.numbers.map((row,r) => row.map((f,c) => f && target.numberFormat[r][c])),
    formats:plan.formats && plan.formats.map((row,r) => row.map((f,c) => inverseFormat(props.value[r][c],f))),
    widths:columns.map(col => ({points:col.columnWidth, standard:col.useStandardWidth}))
  });
}

// Only arm Undo for the literals we actually sent. A formula entered during
// the write can produce exactly the requested number, string, or empty value.
function matchesInsert(after, address, cells, plan, currentFormats) {
  if (after.address !== address || after.hasFormulas) return false;
  const width = cells[0].length;
  if ([after.values, after.types, after.formulas].some(rows =>
    rows.length !== cells.length || rows.some(row => !Array.isArray(row) || row.length !== width))) return false;
  return cells.every((row, r) => row.every((cell, c) => {
    const value = after.values[r][c], type = after.types[r][c];
    // Range.formulas returns the underlying value for non-formula cells.
    if (after.formulas[r][c] !== value) return false;
    if (cell.type !== "Double") return type === cell.type && value === (cell.basicValue ?? "") &&
      (cell.type !== "String" || compatibleText(currentFormats?.[r]?.[c]));
    if (!Number.isFinite(value) || !(type === "Double" || (type === "Integer" && Number.isInteger(value))))
      return false;
    const expected = cell.basicValue;
    const code = currentFormats?.[r]?.[c];
    if (!plan.numbers?.[r][c] && (typeof code !== "string" || !compatibleAmount(code,expected))) return false;
    return value === expected || (!Number.isInteger(expected) &&
      Math.abs(value - expected) <= Math.abs(expected) * Number.EPSILON);
  }));
}

// Only take ownership of a formatting change if it matches our request.
// Excel may quantize widths or return equivalent quoted currency symbols.
function matchesPresentation(plan, after) {
  function matches(expected, actual) {
    if (expected && typeof expected === "object")
      return !!actual && Object.keys(expected).every(key => matches(expected[key],actual[key]));
    if (typeof expected === "string" && expected[0] === "#")
      return typeof actual === "string" && expected.toUpperCase() === actual.toUpperCase();
    return expected === actual;
  }
  const numberCode = code => typeof code === "string" &&
    code.replace(/"([$£€¥₹₩₽])"|\\([$£€¥₹₩₽()])/g,"$1$2").toLowerCase();
  if (plan.numbers && !plan.numbers.every((row,r) => row.every((code,c) =>
    !code || numberCode(code) === numberCode(after.numbers[r][c])))) return false;
  if (plan.formats && !matches(plan.formats, after.formats)) return false;
  return plan.widths.every((points,c) => {
    const actual = after.widths[c].points;
    return Number.isFinite(actual) && actual > 0 && Math.abs(actual-points) <= 0.75;
  });
}

function applyFormats(target, {numbers, formats, widths}) {
  if (numbers) target.numberFormat = numbers;
  if (formats) target.setCellProperties(formats);
  widths.forEach(({points, standard}, c) => {
    const format = target.getColumn(c).format;
    if (standard) format.useStandardWidth = true;
    else format.columnWidth = points;
  });
}

async function insert(data, expectedAddress, snapshot) {
  if (!expectedAddress) throw new ReviewError(selectionHint);
  const automatic = snapshot !== undefined;
  let sheetId = snapshot?.sheetId;
  const selectionVersion = selectionEvents;
  if (automatic && (!sheetId || snapshot.address !== expectedAddress)) throw new ReviewError(changedHint);
  function verify({range, sheet}) {
    if (range.address !== expectedAddress || !sheet.id || (sheetId && sheet.id !== sheetId) ||
        (automatic && (!singleCell(range) || selectionVersion !== selectionEvents))) throw new ReviewError(changedHint);
  }
  const cells = cellsForExcel(data);
  const height = cells.length;
  const width = cells[0].length;
  const plan = presentation(data, height, width);
  if (busy) throw new ReviewError("Wait for the current Excel operation to finish.");
  busy = true;
  let writing = false;
  try {
    await observeEdits();
    return await Excel.run(async context => {
      const book = context.workbook;
      const start = loadSelection(book, automatic);
      await context.sync();

      verify(start);
      if (automatic && capturedCell?.anchor === snapshot && capturedCell.changed)
        throw new ReviewError("The starting cell changed during the scan. Check the sheet before inserting.");
      const {range: anchor, sheet} = start;
      sheetId = sheet.id;
      const row = anchor.rowIndex, col = anchor.columnIndex;
      if (row + height > 1048576 || col + width > 16384) {
        throw new ReviewError("This table would extend beyond the edge of the worksheet.");
      }

      // Pin the write to a sheet ID and coordinates. Never write through a
      // live selection that could move while Excel checks the destination.
      pendingEdit = {sheetId, row, col, height, width};
      capturedCell = null;
      const fixed = book.worksheets.getItem(sheetId);
      fixed.load("id");
      const target = fixed.getRangeByIndexes(row, col, height, width);
      const merged = target.getMergedAreasOrNullObject();
      const current = loadSelection(book, automatic);
      const protection = fixed.protection;
      book.load("readOnly");
      protection.load("protected");
      const workbookProtection = book.protection;
      workbookProtection.load("protected");
      const snapshotBefore = queueSnapshot(target, plan);
      await context.sync();

      verify(current);
      if (fixed.id !== sheetId || current.range.rowIndex !== row || current.range.columnIndex !== col)
        throw new ReviewError(changedHint);
      if (pendingEdit.changed)
        throw new ReviewError("The destination changed while Excel was checking it. Check the sheet and try again.");
      if (book.readOnly !== false || protection.protected !== false ||
          workbookProtection.protected !== false) {
        throw new ReviewError("Choose a writable, unprotected sheet.");
      }
      // A formula that displays an empty string still occupies its cell.
      const entirelyEmpty = (rows, empty) => Array.isArray(rows) && rows.length === height &&
        rows.every(row => Array.isArray(row) && row.length === width && row.every(value => value === empty));
      if (!merged.isNullObject || !entirelyEmpty(target.valueTypes, "Empty") ||
          !entirelyEmpty(target.formulas, "")) {
        throw new ReviewError(occupiedHint);
      }

      checkInheritedFormats(target, cells, plan, automatic);
      const before = snapshotBefore();
      if (!before.visible)
        throw new ReviewError("The destination includes hidden or filtered cells. Choose a fully visible area or clear the filter.");
      const address = before.address;
      pendingEdit.submitted = true;
      target.valuesAsJson = cells;
      applyFormats(target, {...plan, widths:plan.widths.map(points => ({points, standard:false}))});
      // Excel rounds column widths. Read back actual state after the write
      // rather than comparing subsequent undo to an idealized request.
      const snapshotAfter = queueSnapshot(target, plan);
      lastInsert = null;
      writing = true;
      await context.sync();
      const after = snapshotAfter();
      if (!after.visible || pendingEdit.changed || !matchesInsert(after, address, cells, plan, target.numberFormat) ||
          !matchesPresentation(plan,after))
        throw new ReviewError("The inserted range changed. Undo is unavailable. Check the sheet before retrying.");
      lastInsert = {...pendingEdit, before, after, plan};
      pendingEdit = null;
      return address;
    });
  } catch (error) {
    if (error instanceof ReviewError) throw error;
    if (writing) throw new ReviewError("Excel couldn’t confirm the insert. Check the sheet before retrying.");
    throw new ReviewError("Excel couldn’t check the range. Select a single cell in a blank area and try again.");
  } finally {
    pendingEdit = null;
    busy = false;
  }
}

async function undo() {
  if (lastInsert?.changed) throw new ReviewError("The inserted range changed. Undo stopped to preserve your edits.");
  if (!canUndo()) throw new ReviewError("There is no insert to undo in this pane.");
  busy = true;
  let restoring = false;
  const record = lastInsert;
  const {sheetId, row, col, height, width, before, after, plan} = record;
  try {
    return await Excel.run(async context => {
      const book = context.workbook;
      // Pin the clear to the original sheet ID, even if the user switches
      // worksheets after this check. Never clear through a live selection.
      const sheet = book.worksheets.getItem(sheetId);
      const active = book.worksheets.getActiveWorksheet();
      active.load("id");
      sheet.load("id");
      book.load("readOnly");
      book.protection.load("protected");
      sheet.protection.load("protected");
      const target = sheet.getRangeByIndexes(row,col,height,width);
      const merged = target.getMergedAreasOrNullObject();
      const snapshotNow = queueSnapshot(target, plan);
      await context.sync();
      if (active.id !== sheetId || sheet.id !== sheetId) throw new ReviewError("Switch to the worksheet where you inserted the table.");
      if (book.readOnly !== false || book.protection.protected !== false || sheet.protection.protected !== false)
        throw new ReviewError("Undo requires a writable, unprotected sheet.");
      const now = snapshotNow();
      if (!now.visible)
        throw new ReviewError("Show all hidden or filtered cells in the inserted range before using Undo.");
      if (record.changed || !merged.isNullObject || JSON.stringify(now) !== JSON.stringify(after))
        throw new ReviewError("The inserted cells or formatting changed. Undo stopped to preserve your edits.");
      pendingEdit = record;
      lastInsert = null;
      restoring = true;
      target.clear("Contents");
      applyFormats(target, before);
      await context.sync();
      if (record.changed) throw new ReviewError("Another edit overlapped Undo. Check the affected cells before continuing.");
      return before.address;
    });
  } catch (error) {
    if (error instanceof ReviewError) throw error;
    throw new ReviewError(restoring ? "Excel couldn’t confirm the undo. Check the sheet." :
      "Excel couldn’t verify the last insert. Nothing was cleared.");
  } finally {
    pendingEdit = null;
    busy = false;
  }
}

window.LTExcel = Object.freeze({ready, destination, watch, capture, insert, undo, canUndo});
