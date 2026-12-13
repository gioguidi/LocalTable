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
    return await Excel.run(async context => {
      const {range, sheet} = loadSelection(context.workbook, true);
      const merged = range.getMergedAreasOrNullObject();
      await context.sync();
      if (!singleCell(range) || !merged.isNullObject || !range.address || !sheet.id)
        throw new ReviewError(selectionHint);
      // Never retain an Office proxy across the time spent reading a picture.
      return Object.freeze({address: range.address, sheetId: sheet.id});
    });
  } catch {
    throw new ReviewError(selectionHint);
  }
}

// Subscribe to both cell changes and switching sheets. A slow response for
// a previous selection must not replace a more recent address.
async function watch(callback) {
  let revision = 0;
  async function update() {
    const current = ++revision;
    const address = await destination().catch(() => "");
    if (current === revision) callback(address);
  }
  try {
    await Excel.run(async context => {
      const sheets = context.workbook.worksheets;
      sheets.onSelectionChanged.add(update);
      sheets.onActivated.add(update);
      await context.sync();
    });
  } catch {
    throw new ReviewError("Excel couldn’t follow the selection. Reopen the pane to refresh it.");
  }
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
let lastInsert = null, busy = false;
function canUndo() { return !!lastInsert && !busy; }

function presentation(data, height, width) {
  const invalid = new ReviewError("Invalid formatting. Retry without picture formatting.");
  const {styles = [], highlights = [], widths = []} = data;
  if (![styles, highlights, widths].every(Array.isArray)) throw invalid;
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
  for (const item of styles) {
    position(item);
    const {r,c,bold,indent,numFormat} = item;
    if (numFormat != null) {
      // The text of an image can never introduce arbitrary Excel directives.
      if (typeof numFormat !== "string" || !/^((?:"[$£€]")?(?:#,##)?0(?:\.0{1,14})?%?)(?:;\(\1\))?$/.test(numFormat)) throw invalid;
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
  return {numbers:numbers.some(row => row.some(Boolean)) ? numbers : null, formats, widths, formulaLikeText};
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
  target.load("address,valueTypes,formulas,values,numberFormat");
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
function matchesInsert(after, address, cells) {
  if (after.address !== address || after.hasFormulas) return false;
  const width = cells[0].length;
  if ([after.values, after.types, after.formulas].some(rows =>
    rows.length !== cells.length || rows.some(row => !Array.isArray(row) || row.length !== width))) return false;
  return cells.every((row, r) => row.every((cell, c) => {
    const value = after.values[r][c], type = after.types[r][c];
    // Range.formulas returns the underlying value for non-formula cells.
    if (after.formulas[r][c] !== value) return false;
    if (cell.type !== "Double") return type === cell.type && value === (cell.basicValue ?? "");
    if (!Number.isFinite(value) || !(type === "Double" || (type === "Integer" && Number.isInteger(value))))
      return false;
    const expected = cell.basicValue;
    return value === expected || (!Number.isInteger(expected) &&
      Math.abs(value - expected) <= Math.abs(expected) * Number.EPSILON);
  }));
}

function applyFormats(target, {numbers, formats, widths}) {
  if (numbers) target.numberFormat = numbers;
  if (formats) target.setCellProperties(formats);
  widths.forEach(({points, standard}, c) => {
    if (points <= 0) return; // Leave hidden columns alone.
    const format = target.getColumn(c).format;
    if (standard) format.useStandardWidth = true;
    else format.columnWidth = points;
  });
}

async function insert(data, expectedAddress, snapshot) {
  if (!expectedAddress) throw new ReviewError(selectionHint);
  const automatic = snapshot !== undefined;
  const sheetId = snapshot?.sheetId;
  if (automatic && (!sheetId || snapshot.address !== expectedAddress)) throw new ReviewError(changedHint);
  function verify({range, sheet}) {
    if (range.address !== expectedAddress ||
        (automatic && (!singleCell(range) || sheet.id !== sheetId))) throw new ReviewError(changedHint);
  }
  const cells = cellsForExcel(data);
  const height = cells.length;
  const width = cells[0].length;
  const plan = presentation(data, height, width);
  if (busy) throw new ReviewError("Wait for the current Excel operation to finish.");
  busy = true;
  let writing = false;
  try {
    return await Excel.run(async context => {
      const book = context.workbook;
      const start = loadSelection(book, automatic);
      await context.sync();

      verify(start);
      const {range: anchor, sheet} = start;
      if (anchor.rowIndex + height > 1048576 || anchor.columnIndex + width > 16384) {
        throw new ReviewError("This table would extend beyond the edge of the worksheet.");
      }

      // Pin the write to a sheet ID and coordinates. Never write through a
      // live selection that could move while Excel checks the destination.
      const fixed = book.worksheets.getItem(sheet.id);
      if (automatic) fixed.load("id");
      const target = fixed.getRangeByIndexes(anchor.rowIndex, anchor.columnIndex, height, width);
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
      if (automatic && fixed.id !== sheetId) throw new ReviewError(changedHint);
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

      const before = snapshotBefore();
      const address = before.address;
      const row = anchor.rowIndex, col = anchor.columnIndex;
      target.valuesAsJson = cells;
      applyFormats(target, {...plan, widths:plan.widths.map((points,c) =>
        ({points:before.widths[c].points > 0 ? points : 0, standard:false}))});
      // Excel rounds column widths. Read back actual state after the write
      // rather than comparing subsequent undo to an idealized request.
      const snapshotAfter = queueSnapshot(target, plan);
      lastInsert = null;
      writing = true;
      await context.sync();
      const after = snapshotAfter();
      if (!matchesInsert(after, address, cells))
        throw new ReviewError("The inserted range changed. Undo is unavailable. Check the sheet before retrying.");
      lastInsert = {sheetId:sheet.id, row, col, height, width, before, after, plan};
      return address;
    });
  } catch (error) {
    if (error instanceof ReviewError) throw error;
    if (writing) throw new ReviewError("Excel couldn’t confirm the insert. Check the sheet before retrying.");
    throw new ReviewError("Excel couldn’t check the range. Select a single cell in a blank area and try again.");
  } finally {
    busy = false;
  }
}

async function undo() {
  if (!canUndo()) throw new ReviewError("There is no insert to undo in this pane.");
  busy = true;
  let restoring = false;
  const {sheetId, row, col, height, width, before, after, plan} = lastInsert;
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
      if (!merged.isNullObject || JSON.stringify(snapshotNow()) !== JSON.stringify(after))
        throw new ReviewError("The inserted cells or formatting changed. Undo stopped to preserve your edits.");
      target.clear("Contents");
      applyFormats(target, before);
      restoring = true;
      lastInsert = null;
      await context.sync();
      return before.address;
    });
  } catch (error) {
    if (error instanceof ReviewError) throw error;
    throw new ReviewError(restoring ? "Excel couldn’t confirm the undo. Check the sheet." :
      "Excel couldn’t verify the last insert. Nothing was cleared.");
  } finally {
    busy = false;
  }
}

window.LTExcel = Object.freeze({ready, destination, watch, capture, insert, undo, canUndo});
