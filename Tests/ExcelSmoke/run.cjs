// Opt-in integration test. Keep live Excel out of the normal unit-test command.
const assert = require("node:assert/strict");
const {execFileSync} = require("node:child_process");
const {readFileSync, rmSync} = require("node:fs");
const {join} = require("node:path");
const vm = require("node:vm");
const {createWorkbook} = require("./workbook.cjs");

const data = {
  values: [["00123",5500,-42.5,0.125],["=1+2",0,"","2026-12-31"]],
  percent: [[false,false,false,true],[false,false,false,false]],
  percentDigits: [[0,0,0,1],[0,0,0,0]],
  generalFormats: [{r:0,c:1,numFormat:"#,##0"}],
  styles: [{r:0,c:2,numFormat:'"$"#,##0.00;("$"#,##0.00)'}]
};

// Minimal Office.js adapter for the fixture's one sheet and fixed selection.
// The app supplies real values and formats on each range load, including
// snapshots before and after an insert. The selection and events are simulated.
function integration(excel) {
  const window = {};
  const load = () => {};
  const protection = {load, protected:false};
  const unmerged = () => ({isNullObject:true});
  let batch = {}, snapshot, lastError;
  const target = {
    address:"Smoke!C3:F4", rowHidden:false, columnHidden:false,
    load() { batch.read = true; },
    getVisibleView() { return {load,rowCount:2}; },
    getMergedAreasOrNullObject:unmerged,
    // excel.js (the automation bridge) rejects any real Excel formulas.
    getSpecialCellsOrNullObject() { return {isNullObject:true}; },
    get values() { return snapshot.values; },
    get formulas() { return snapshot.values; },
    get valueTypes() {
      return this.values.map(row => row.map(x => x === "" ? "Empty" :
        typeof x === "number" ? "Double" : "String"));
    },
    set valuesAsJson(cells) { batch.cells = cells; },
    get numberFormat() { return snapshot.formats; },
    set numberFormat(formats) { batch.formats = formats; },
    clear(kind) { assert.equal(kind,"Contents"); batch.clear = true; }
  };
  const sheet = {
    id:"Smoke", load, protection,
    getRangeByIndexes(...coords) {
      assert.deepEqual(coords, [2,2,2,4]);
      return target;
    }
  };
  const selection = {
    address:"Smoke!C3", rowIndex:2, columnIndex:2, rowCount:1, columnCount:1,
    worksheet:sheet, load, getMergedAreasOrNullObject:unmerged,
    getCell(r,c) { assert.deepEqual([r,c],[0,0]); return this; }
  };
  const workbook = {
    load, readOnly:false, protection,
    getSelectedRange:() => selection,
    worksheets:{
      getItem(id) { assert.equal(id,sheet.id); return sheet; },
      getActiveWorksheet:() => sheet
    }
  };
  const Excel = {run(fn) {
    batch = {};
    return fn({workbook, async sync() {
      if (!Object.keys(batch).length) return;
      try { snapshot = excel("sync", batch); }
      catch (err) { lastError = err; throw err; }
      finally { batch = {}; }
    }});
  }};
  const path = join(__dirname, "../../Pane/public/excel.js");
  const code = readFileSync(path,"utf8").replace('import { Office, Excel } from "/office/index.js";', "");
  vm.runInNewContext(code, {window,Excel}, {filename:path});
  return {api:window.LTExcel, error:() => lastError};
}

// Simulate the scan and conversion. Only a confirmed sidebar payload reaches Excel.
async function confirmPreview($, flush, writes) {
  assert.equal(writes.length,0);
  $("insert").onclick(); await flush();
  assert.equal(writes.length,0);
  assert.equal($("insert").textContent,"Insert anyway");
  $("insert").onclick(); await flush();
  assert.equal(writes.length,1);
  return writes[0];
}

async function partialExample() {
  const {pane}=require("../../Pane/test_pane.js");
  const cells=[["Account","Units","Cost","Rate"],["00123","5,500","($42.50)","12.5%"]];
  const {$,state,flush,writes,toggle}=await pane(()=>({
    values:[cells[0],data.values[0]],
    percent:[data.percent[1],data.percent[0]], percentDigits:[data.percentDigits[1],data.percentDigits[0]],
    reports:[{exact:0,rounded:0,different:0,issues:[]}]
  }));
  state.scan={tables:[{cells,checks:[cells[0],["00123",null,"($42.50)","12.5%"]],checkStatus:"partial"}]};
  toggle("autoInsert");
  // The live adapter supports number formats only. Disabling Excel fills
  // must not disable the sidebar warning or the confirmation step.
  $("highlight").checked=false;
  $("paste").onclick(); await flush(); await flush();
  assert.ok($("grid").tBodies[0].rows[1].cells[2].classList.contains("flag"));
  const payload=await confirmPreview($,flush,writes);
  assert.equal(payload.highlights,undefined);
  return payload;
}

async function shiftedExample() {
  const {pane}=require("../../Pane/test_pane.js");
  const cells=[["","5,500","($42.50)","12.5%"],["Code","0","00123","=1+2"]];
  const {$,state,flush,writes}=await pane(()=>({
    values:[["",5500,-42.5,0.125],["Code",0,"00123","=1+2"]],
    percent:data.percent, percentDigits:data.percentDigits,
    reports:[{exact:0,rounded:0,different:0,issues:[]}]
  }));
  state.scan={tables:[{cells,checks:cells,checkStatus:"complete"}]};
  $("paste").onclick(); await flush();
  const gap=$("grid").tBodies[0].rows[0].cells[1].firstChild;
  gap.select=()=>{};
  gap.onfocus();
  assert.equal($("shiftLeft").hidden,false);
  $("shiftLeft").onclick();
  return confirmPreview($, flush, writes);
}

async function headingExample() {
  const {pane}=require("../../Pane/test_pane.js");
  const cells=[["5,500","($42.50)","00123","12.5%"]];
  const {$,state,flush,writes}=await pane(()=>({
    values:[[5500,-42.5,"00123",0.125]],
    percent:[[false,false,false,true]], percentDigits:[[0,0,0,1]],
    reports:[{exact:0,rounded:0,different:0,issues:[]}]
  }));
  state.scan={tables:[{cells,checks:cells,checkStatus:"complete"}]};
  $("paste").onclick(); await flush();
  assert.equal($("fixHeadings").hidden,false);
  $("fixHeadings").onclick();
  assert.equal($("insert").disabled,true);
  $("headingText").value="=1+2";
  $("headingText").oninput();
  assert.equal($("addHeadingRow").disabled,false);
  $("addHeadingRow").onclick();
  assert.match($("headingPreview").textContent,/=1\+2/);
  return confirmPreview($, flush, writes);
}

async function test(excel, before) {
  const {api,error} = integration(excel);
  try {
    assert.equal(before.formats[1][1], "0.00%");
    const address = await api.destination();
    assert.equal(address, "Smoke!C3");
    assert.equal(await api.insert(data,address), "Smoke!C3:F4");
    const actual = excel("sync");
    assert.deepEqual(actual.values, data.values);
    assert.equal(actual.formats[0][1], "#,##0");
    assert.equal(actual.formats[0][2].replace(/["\\]/g,""), "$#,##0.00;($#,##0.00)");
    assert.equal(actual.formats[0][3], "0.0%");
    assert.equal(actual.formats[1][1], "General");
    assert.equal(actual.displayed[0][0], "00123");
    assert.equal(actual.displayed[1][0], "=1+2");
    // Check the rendered digits without assuming the Mac's locale separators.
    assert.deepEqual(actual.displayed[0].map(v => v.replace(/[^0-9]/g, "")),
      ["00123", "5500", "4250", "125"]);
    assert.match(actual.displayed[0][2], /^\(.*\$.*\)$/);
    assert.match(actual.displayed[0][3], /%/);
    console.log("Excel", actual.version, "read back", actual.displayed);
    await assert.rejects(api.insert(data,address), /destination contains/);
    assert.equal(api.canUndo(), true);
    assert.equal(await api.undo(), "Smoke!C3:F4");
    assert.deepEqual(excel("sync"), before);
    assert.equal(api.canUndo(), false);
    const partial = await partialExample();
    assert.equal(await api.insert(partial,address), "Smoke!C3:F4");
    const checked = excel("sync");
    assert.deepEqual(checked.values[1],data.values[0]);
    // D4 began as a percentage. A manual write clears that incompatible
    // format to General. The grouping default applies only to General cells.
    assert.equal(checked.formats[1][1],"General");
    assert.equal(checked.displayed[1][1],"5500");
    assert.equal(await api.undo(), "Smoke!C3:F4");
    assert.deepEqual(excel("sync"), before);
    console.log("Confirmed single reading and Undo", checked.displayed[1]);
    const shifted = await shiftedExample();
    assert.equal(await api.insert(shifted,address), "Smoke!C3:F4");
    const moved = excel("sync");
    assert.deepEqual(moved.values, [[5500,-42.5,0.125,""],["Code",0,"00123","=1+2"]]);
    assert.equal(moved.formats[0][0], "#,##0");
    assert.match(moved.displayed[0][1], /^\(.*\$.*\)$/);
    assert.equal(moved.formats[0][2], "0.0%");
    assert.equal(await api.undo(), "Smoke!C3:F4");
    assert.deepEqual(excel("sync"), before);
    console.log("Confirmed shift and Undo", moved.displayed[0]);
    const headed = await headingExample();
    assert.equal(await api.insert(headed,address), "Smoke!C3:F4");
    const titled = excel("sync");
    assert.deepEqual(titled.values, [["=1+2","","",""],[5500,-42.5,"00123",0.125]]);
    assert.equal(titled.displayed[0][0], "=1+2");
    assert.deepEqual(titled.displayed[1].map(v => v.replace(/[^0-9]/g, "")),
      ["5500", "4250", "00123", "125"]);
    assert.equal(titled.formats[1][0], "#,##0");
    assert.match(titled.displayed[1][1], /^\(.*\$.*\)$/);
    assert.equal(titled.formats[1][3], "0.0%");
    assert.equal(await api.undo(), "Smoke!C3:F4");
    assert.deepEqual(excel("sync"), before);
    console.log("Confirmed heading and Undo", titled.displayed);
    await api.insert(data,address);
    const changed = excel("edit");
    assert.equal(changed.values[1][1], 17);
    await assert.rejects(api.undo(), /changed/);
    assert.deepEqual(excel("sync"), changed);
  } catch (err) { throw error() || err; }
}

async function main() {
  if (process.argv.length !== 3 || process.argv[2] !== "--live" || process.platform !== "darwin")
    throw Error("Run node Tests/ExcelSmoke/run.cjs --live on a Mac with Excel idle.");
  const {path,marker,dir} = createWorkbook();
  const excel = (command, data = {}) => JSON.parse(execFileSync("/usr/bin/osascript",
    ["-l","JavaScript",join(__dirname,"excel.js"), path, marker, command, JSON.stringify(data)],
    {encoding:"utf8", timeout:90000}));
  if (!excel("open")) {
    rmSync(dir, {recursive:true});
    throw Error("Excel is busy. No test workbook opened.");
  }
  try {
    await test(excel,excel("prepare"));
  } finally {
    excel("close");
    rmSync(dir, {recursive:true});
  }
  console.log("PASS: Insert, types, formats, overwrite protection, Undo, and edited-cell protection");
}

main().catch(error => { console.error(error); process.exitCode = 1; });
