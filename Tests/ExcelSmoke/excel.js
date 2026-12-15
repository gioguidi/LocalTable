// macOS JavaScript for Automation. Only run through run.cjs on an idle Mac.
// All reads and mutations are bound to the named scratch file, never a selection.
ObjC.import("AppKit");
ObjC.import("CoreGraphics");

function hasExtraWindow(expected) {
  const excel = $.NSRunningApplication.runningApplicationsWithBundleIdentifier("com.microsoft.Excel");
  if (Number(excel.count) !== 1) return true;
  const pid = excel.firstObject.processIdentifier;
  const windows = ObjC.castRefToObject($.CGWindowListCopyWindowInfo(1, 0));
  const owners = ObjC.deepUnwrap(windows.valueForKey("kCGWindowOwnerPID"));
  return owners.filter(owner => owner === pid).length > expected;
}

function run([path, marker, command, payload]) {
  const name = "LocalTable-" + marker + ".xlsx";
  if (!/^[a-f0-9]{32}$/.test(marker) || !path.endsWith("/" + name) ||
      !/\/dist\/excel-smoke-[a-zA-Z0-9]{6}\/[^/]+$/.test(path)) throw Error("Invalid fixture");
  const app = Application("Microsoft Excel");
  if (command === "open") {
    if (app.running() && (hasExtraWindow(0) || app.workbooks.length || app.windows.length))
      return "false";
    app.open(Path(path));
    // Startup sheets may animate away just after Excel returns the open event.
    for (let i = 0; i < 15 && hasExtraWindow(1); i++) delay(0.2);
    return "true";
  }
  if (!app.running() || hasExtraWindow(1) || app.workbooks.length !== 1 || app.windows.length !== 1)
    throw Error("Excel is busy. Stopping.");
  const book = app.workbooks.byName(name);
  if (book.fullName() !== path) throw Error("Unexpected workbook");
  const sheet = book.worksheets.byName("Smoke");
  const cell = name => sheet.ranges.byName(name);
  if (cell("A1").value2() !== marker) throw Error("Wrong workbook marker");
  if (command === "close") {
    book.close({saving:"no"});
    if (app.workbooks.byName(name).exists()) throw Error("Close failed");
    return "true";
  }
  const area = cell("C3:F4");
  if (book.readOnly() || book.protectStructure() || sheet.protectContents() ||
      area.mergeCells() !== false) throw Error("Destination unavailable");
  const addresses = [["C3","D3","E3","F3"],["C4","D4","E4","F4"]];
  const map = fn => addresses.map((row,r) => row.map((address,c) => fn(cell(address),r,c)));
  if (command === "prepare") {
    if (area.value2().flat().some(v => v !== "")) throw Error("Fixture is occupied");
    // Conflicting format should be reset by a manual insert and restored by Undo.
    cell("D4").numberFormat = "0.00%";
  } else if (command === "edit") {
    cell("D4").value2 = 17;
  } else if (command === "sync") {
    const {cells, formats, clear} = JSON.parse(payload);
    if (clear) app.clearContents(area);
    if (cells) map((target,r,c) => {
      const {type,basicValue} = cells[r][c];
      // Apple Events lack valuesAsJson. Quote all literal strings, including
      // formula-looking text. Never give a string to the formula parser here.
      if (type === "String") target.value2 = "'" + basicValue;
      else if (type === "Double" && Number.isFinite(basicValue)) target.value2 = basicValue;
      else if (type !== "Empty") throw Error("Unexpected cell type");
    });
    if (formats) map((target,r,c) => {
      if (formats[r][c] !== null) target.numberFormat = formats[r][c];
    });
  } else throw Error("Unknown command");
  if (area.hasFormula() !== false) throw Error("Unexpected Excel formula");
  return JSON.stringify({
    version:app.version(), values:area.value2(), formats:map(x => x.numberFormat()),
    displayed:map(x => x.stringValue())
  });
}
