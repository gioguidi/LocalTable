// node --test Pane/test_excel.js. Uses a private mock, no clipboard or live workbook.
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const vm = require("node:vm");

const source = readFileSync(join(__dirname, "public/excel.js"), "utf8")
  .replace('import { Office, Excel } from "/office/index.js";', "");

function fixture() {
  const selection = {
    address: "Sheet1!B7", rowIndex: 6, columnIndex: 1, load() {},
    rowCount: 1, columnCount: 1,
    getCell(r, c) { assert.equal(r + c, 0); return this; },
    getMergedAreasOrNullObject() { return {isNullObject: true}; }
  };
  const matrix = fn => Array.from({length:4}, (_,r) => Array.from({length:2}, (_,c) => fn(r,c)));
  const formats = matrix(() => ({format:{
    font:{bold:false,color:"#193140",tintAndShade:0},
    fill:{pattern:"None"},
    borders:{top:{style:"None"},bottom:{style:"None"}},
    horizontalAlignment:"General",indentLevel:0
  }}));
  const columns = [54,72].map((points,i) => {
    let n = points, standard = i === 0;
    return {format:{
      load() {},
      get columnWidth() { return n; },
      set columnWidth(value) { n = Math.round(value*2)/2; standard = false; },
      get useStandardWidth() { return standard; },
      set useStandardWidth(enabled) { if (enabled) { standard = true; n = 54; } }
    }};
  });
  const target = {
    formats, columns,
    rowHidden:false, columnHidden:false, visibleRows:4,
    getVisibleView() {
      const range = this;
      return {load(name) { assert.equal(name,"rowCount"); }, get rowCount() { return range.visibleRows; }};
    },
    values:matrix(() => ""),
    get valuesAsJson() { return this.raw; },
    set valuesAsJson(cells) {
      this.raw = cells;
      this.values = cells.map(row => row.map(cell => cell.basicValue ?? ""));
      this.valueTypes = cells.map(row => row.map(cell => cell.type));
      this.formulas = structuredClone(this.values);
    },
    numbers:matrix(() => "General"),
    get numberFormat() { return this.numbers; },
    set numberFormat(patch) {
      this.lastNumberPatch = patch;
      this.numbers = matrix((r,c) => patch[r][c] ?? this.numbers[r][c]);
    },
    getColumn(c) { return columns[c]; },
    getCellProperties() { return {value:structuredClone(this.formats)}; },
    setCellProperties(patch) {
      patch.forEach((row,r) => row.forEach(({format},c) => {
        if (!format) return;
        const cell = formats[r][c].format;
        if (format.font) Object.assign(cell.font,format.font);
        if (format.fill) cell.fill = {...format.fill};
        if (format.borders) Object.assign(cell.borders,structuredClone(format.borders));
        if (format.indentLevel !== undefined) cell.indentLevel = format.indentLevel;
        if (format.horizontalAlignment) cell.horizontalAlignment = format.horizontalAlignment;
      }));
    },
    clear(what) {
      assert.equal(what, "Contents");
      this.cleared = true;
      this.values = matrix(() => "");
      this.formulas = matrix(() => "");
      this.valueTypes = matrix(() => "Empty");
    },
    address: "Sheet1!B7:C10", load() {},
    getMergedAreasOrNullObject() { return {isNullObject: true}; },
    getSpecialCellsOrNullObject(kind) {
      assert.equal(kind, "Formulas");
      const range = this;
      return {get isNullObject() { return !range.containsFormula; }};
    },
    formulas: Array.from({length: 4}, () => ["", ""]),
    valueTypes: Array.from({length: 4}, () => ["Empty", "Empty"])
  };
  const sheet = {
    id: "sheet-id", load() {},
    protection: {load() {}, protected: false},
    getRangeByIndexes(...args) {
      assert.deepEqual(args, [6, 1, 4, 2]);
      return target;
    }
  };
  selection.worksheet = sheet;
  const changes = {add(fn) { this.fire = fn; }};
  const switches = {add(fn) { this.fire = fn; }};
  const book = {
    load() {}, readOnly: false, getSelectedRange() { return selection; },
    protection: {load() {}, protected: false},
    worksheets: {
      getActiveWorksheet() { return sheet; },
      getItem(id) { assert.equal(id, sheet.id); return sheet; },
      onSelectionChanged: changes, onActivated: switches
    }
  };
  const context = {workbook: book, async sync() {}};
  const Excel = {run: callback => callback(context)};
  const Office = {HostType: {Excel:"Excel"}, async onReady() { return {host:"Excel"}; }};
  const window = {};
  vm.runInNewContext(source, {window, Excel, Office, setTimeout, clearTimeout});
  return {api: window.LTExcel, book, selection, sheet, target, changes, switches, Office, context};
}
const data = {
  values: [["=1+2", "00123"], ["2026-12-15", "TRUE"], ["+99", 0.15], ["", -42.5]],
  percent: [[false, false], [false, false], [false, true], [false, false]]
};

test("only Excel is ready", async () => {
  const {api, Office} = fixture();
  assert.equal(await api.ready(), true);
  Office.onReady = async () => ({host:"Word"});
  assert.equal(await api.ready(), false);
  Office.onReady = async () => { throw Error("unavailable"); };
  assert.equal(await api.ready(), false);
});

test("selection and sheet changes update the address, including invalid selections", async () => {
  const {api, selection, changes, switches, book} = fixture();
  const addresses = [];
  await api.watch(address => addresses.push(address));
  selection.address = "Sheet1!C3";
  await changes.fire();
  selection.address = "'My Sheet'!F11";
  await switches.fire();
  selection.getMergedAreasOrNullObject = () => ({isNullObject:false});
  await changes.fire();
  book.getSelectedRange = () => { throw Error("discontiguous"); };
  await assert.rejects(api.destination(), /single, unmerged/);
  assert.deepEqual(addresses, ["Sheet1!B7", "Sheet1!C3", "'My Sheet'!F11", ""]);
});

test("native cell types, blank cells, percentages, and address", async () => {
  const {api, target} = fixture();
  assert.equal(await api.insert(data, "Sheet1!B7"), "Sheet1!B7:C10");
  assert.deepEqual(JSON.parse(JSON.stringify(target.valuesAsJson)), [
    [{type:"String", basicValue:"=1+2"}, {type:"String", basicValue:"00123"}],
    [{type:"String", basicValue:"2026-12-15"}, {type:"String", basicValue:"TRUE"}],
    [{type:"String", basicValue:"+99"}, {type:"Double", basicValue:0.15}],
    [{type:"Empty"}, {type:"Double", basicValue:-42.5}]
  ]);
  assert.equal(target.numberFormat[2][1], "0.00%");
  assert.equal(target.lastNumberPatch.flat().filter(f => f === null).length, 7);
  assert.equal(target.values[2][1], 0.15);
});

test("percentage formats retain each source precision without changing other cells", async () => {
  const {api, target} = fixture();
  const rates = {
    values: [["Maturity", "Rate"], ["3 months", 0.04105], ["6 months", 0.0408], ["1 year", 0.04]],
    percent: [[false, false], [false, true], [false, true], [false, true]],
    percentDigits: [[0, 0], [0, 3], [0, 4], [0, 0]]
  };
  const anchor = await api.capture();
  await api.insert(rates, anchor.address, anchor);
  assert.equal(target.valuesAsJson[1][1].basicValue, 0.04105);
  assert.deepEqual(target.lastNumberPatch, [[null, null], [null, "0.000%"], [null, "0.0000%"], [null, "0%"]]);
});

test("refuses occupied ranges, changed selections, merged cells, and locked sheets before writing", async () => {
  for (const [configure, message] of [
    [f => { f.target.valueTypes[0][1] = "Double"; }, /contains/],
    [f => { f.target.formulas[1][1] = '=""'; }, /contains/],
    [f => { f.target.getMergedAreasOrNullObject = () => ({isNullObject:false}); }, /merged/],
    [f => { f.selection.address = "Sheet2!F9"; }, /changed/],
    [f => { f.context.sync = async () => { f.selection.address = "Sheet3!A1"; }; }, /changed/],
    [f => { f.sheet.protection.protected = true; }, /writable/],
    [f => { f.book.readOnly = true; }, /writable/],
    [f => { f.selection.rowIndex = 1048575; }, /edge/],
    [f => { f.selection.columnIndex = 16383; }, /edge/]
  ]) {
    const f = fixture();
    configure(f);
    await assert.rejects(f.api.insert(data, "Sheet1!B7"), message);
    assert.equal(f.target.valuesAsJson, undefined);
    assert.equal(f.target.lastNumberPatch, undefined);
  }
});

test("rejects invalid inputs", async () => {
  for (const malformed of [
    {values:[], percent:[]}, {...data, percent:[[true]]},
    {...data, percentDigits:null}, {...data, percentDigits:[[0]]},
    {...data, percentDigits:[[0,0],[0,0],[0],[0,0]]},
    {...data, percentDigits:[[1,0],[0,0],[0,2],[0,0]]},
    ...[-1, 15, 2.5, "0.00%", null].map(n => ({...data, percentDigits:[[0,0],[0,0],[0,n],[0,0]]})),
    {values:[[Infinity]], percent:[[false]]},
    {values:[["a".repeat(32768)]], percent:[[false]]}
  ]) {
    const {api, target} = fixture();
    await assert.rejects(api.insert(malformed, "Sheet1!B7"));
    assert.equal(target.valuesAsJson, undefined);
  }
});

test("capture copies a single unmerged cell and sheet ID, with no live Office references", async () => {
  const f = fixture();
  const snapshot = await f.api.capture();
  assert.ok(Object.isFrozen(snapshot));
  f.selection.address = "Sheet1!C9";
  f.sheet.id = "other-id";
  assert.deepEqual({...snapshot}, {address: "Sheet1!B7", sheetId: "sheet-id"});
  for (const configure of [
    x => { x.selection.rowCount = 2; },
    x => { x.selection.columnCount = 2; },
    x => { x.selection.getMergedAreasOrNullObject = () => ({isNullObject: false}); },
    x => { x.book.getSelectedRange = () => { throw Error("discontiguous"); }; },
    x => { x.sheet.id = ""; }
  ]) {
    const x = fixture();
    configure(x);
    await assert.rejects(x.api.capture(), /single, unmerged/);
  }
});

test("automatic insertion uses literal strings, numeric percentages, and the captured destination", async () => {
  const {api, target} = fixture();
  const anchor = await api.capture();
  assert.equal(await api.insert(data, anchor.address, anchor), "Sheet1!B7:C10");
  assert.equal(target.valuesAsJson[0][0].type, "String");
  assert.equal(target.valuesAsJson[0][0].basicValue, "=1+2");
  assert.equal(target.valuesAsJson[2][1].basicValue, 0.15);
  assert.equal(target.numberFormat[2][1], "0.00%");
});

test("automatic insertion stops if the selection drifts before or during the range check", async () => {
  for (const change of [
    f => { f.sheet.id = "replacement-with-same-name"; },
    f => { f.selection.address = "Sheet1!C7"; },
    f => { f.selection.rowCount = 2; },
    f => { f.selection.columnCount = 3; }
  ]) {
    for (const timing of [0, 1, 2]) {
      const f = fixture();
      const anchor = await f.api.capture();
      if (timing === 0) change(f);
      let syncs = 0;
      f.context.sync = async () => { if (++syncs === timing) change(f); };
      await assert.rejects(f.api.insert(data, anchor.address, anchor), /changed/);
      assert.equal(f.target.valuesAsJson, undefined);
      assert.equal(f.target.lastNumberPatch, undefined);
    }
  }
});

test("automatic insertion stops on invalid snapshots, locks, merges, and occupied cells", async () => {
  for (const [configure, message] of [
    [f => { f.snapshot = null; }, /changed/],
    [f => { f.snapshot = {address: "Sheet1!B7"}; }, /changed/],
    [f => { f.snapshot = {...f.snapshot, address: "Sheet1!C7"}; }, /changed/],
    [f => { f.book.readOnly = true; }, /writable/],
    [f => { f.sheet.protection.protected = true; }, /writable/],
    [f => { f.book.protection.protected = true; }, /writable/],
    [f => { f.book.worksheets.getItem = () => ({...f.sheet, id: "unexpected-id"}); }, /changed/],
    [f => { f.target.valueTypes = []; }, /contains/],
    [f => { f.target.formulas[0] = [""]; }, /contains/],
    [f => { f.target.getMergedAreasOrNullObject = () => ({isNullObject: false}); }, /merged/],
    [f => { f.target.valueTypes[3][1] = "Double"; }, /contains/],
    [f => { f.target.formulas[3][0] = '=""'; }, /contains/],
    [f => { f.book.getSelectedRange = () => { throw Error("discontiguous"); }; }, /check the range/]
  ]) {
    const f = fixture();
    f.snapshot = await f.api.capture();
    configure(f);
    await assert.rejects(f.api.insert(data, "Sheet1!B7", f.snapshot), message);
    assert.equal(f.target.valuesAsJson, undefined);
    assert.equal(f.target.lastNumberPatch, undefined);
  }
});

const styled = {
  ...data,
  styles: [
    {r:0,c:0,bold:true,fill:"#112244",bottom:"double"},
    {r:0,c:1,bold:true,fill:"#e3efff"},
    {r:1,c:0,indent:2},
    {r:2,c:1,numFormat:"0.000%"},
    {r:3,c:1,numFormat:'"$"#,##0.00;("$"#,##0.00)',top:"single"}
  ],
  widths: [99.123,121.6],
  highlights: [{r:0,c:1}]
};

test("formatting, precise numbers, confidence fills and undo restore only changed properties", async () => {
  const {api,target} = fixture();
  assert.equal(api.canUndo(), false);
  target.formats[0][0].format.fill = {pattern:"Solid",color:"#1467A0",tintAndShade:0.2};
  target.formats[3][1].format.borders.top = {style:"Dash",weight:"Medium",color:"#AB9020"};
  target.numbers[2][1] = "0.00";
  const before = structuredClone(target.formats);
  await api.insert(styled,"Sheet1!B7");
  assert.equal(api.canUndo(),true);
  const first = target.formats[0][0].format;
  assert.equal(first.font.bold,true);
  assert.equal(first.fill.color,"#112244");
  assert.equal(first.font.color,"#FFFFFF");
  assert.equal(first.borders.bottom.style,"Double");
  assert.equal(target.formats[0][1].format.fill.color,"#FFF2A8");
  assert.equal(target.formats[0][1].format.font.color,"#000000");
  assert.equal(target.formats[1][0].format.indentLevel,2);
  assert.equal(target.formats[3][1].format.borders.top.style,"Continuous");
  assert.equal(target.numberFormat[2][1],"0.000%");
  assert.equal(target.values[2][1],.15);
  assert.equal(target.numberFormat[3][1],styled.styles[4].numFormat);
  assert.equal(target.values[3][1],-42.5);
  assert.equal(target.getColumn(0).format.columnWidth,99);
  assert.equal(target.getColumn(1).format.columnWidth,121.5);
  target.formats[3][0].format.font.bold = true; // Not touched by LocalTable.
  before[3][0].format.font.bold = true;
  assert.equal(await api.undo(),"Sheet1!B7:C10");
  assert.equal(api.canUndo(),false);
  assert.ok(target.cleared);
  assert.deepEqual(target.formats,before);
  assert.equal(target.numberFormat[2][1],"0.00");
  assert.equal(target.numberFormat[3][1],"General");
  assert.equal(target.getColumn(0).format.columnWidth,54);
  assert.equal(target.getColumn(0).format.useStandardWidth,true);
  assert.equal(target.getColumn(1).format.columnWidth,72);
  await assert.rejects(api.undo(),/no insert/);
});

test("undo refuses changed values, formulas, formatting, wrong sheet, locks and merges", async () => {
  for (const [modify, error] of [
    [f => f.target.values[1][0] = "edited", /changed/],
    [f => f.target.formulas[1][1] = "=TRUE()", /changed/],
    [f => f.target.formats[0][0].format.font.color = "#FACADE", /changed/],
    [f => f.target.getColumn(1).format.columnWidth = 64, /changed/],
    [f => f.target.numbers[3][1] = "0%", /changed/],
    [f => f.target.getMergedAreasOrNullObject = () => ({isNullObject:false}), /changed/],
    [f => f.book.worksheets.getActiveWorksheet = () => ({load() {},id:"other"}), /Switch/],
    [f => f.sheet.protection.protected = true, /writable/],
    [f => f.book.protection.protected = true, /writable/],
    [f => f.book.readOnly = true, /writable/]
  ]) {
    const f=fixture();
    await f.api.insert(styled, "Sheet1!B7");
    modify(f);
    await assert.rejects(f.api.undo(),error);
    assert.equal(f.target.cleared, undefined);
    assert.equal(f.api.canUndo(), true);
  }
});

test("undo guards apply to plain manual and automatic inserts, with or without percentages", async () => {
  for (const auto of [false,true]) {
    const f=fixture();
    const plain = {...data,percent:data.percent.map(row => row.map(() => false))};
    await f.api.insert(plain,"Sheet1!B7",auto ? await f.api.capture() : undefined);
    assert.equal(f.target.lastNumberPatch,undefined);
    f.selection.address = "Sheet1!G12";
    assert.equal(await f.api.undo(),"Sheet1!B7:C10");
    assert.ok(f.target.cleared);
  }
});

test("a formula returning the requested value during the write never becomes undoable", async () => {
  for (const auto of [false, true]) {
    for (const [r,c,formula] of [[3,1,"=-85/2"], [1,1,'="TR"&"UE"'], [3,0,'=""']]) {
      const f = fixture();
      const anchor = auto ? await f.api.capture() : undefined;
      let syncs = 0;
      f.context.sync = async () => {
        if (++syncs === 3) f.target.formulas[r][c] = formula;
      };
      await assert.rejects(f.api.insert(styled, "Sheet1!B7", anchor), /changed.*Undo is unavailable/);
      assert.equal(f.target.values[r][c], styled.values[r][c]);
      assert.equal(f.api.canUndo(), false);
      await assert.rejects(f.api.undo(), /no insert/);
      assert.equal(f.target.cleared, undefined);
      assert.equal(f.target.formulas[r][c], formula);
    }
  }
});

test("distinguishes literal formula-like text from a real formula with identical text and result", async () => {
  const payload = {...data, values: structuredClone(data.values)};
  payload.values[0][0] = "=A1";
  for (const timing of ["never", "write", "undo"]) {
    const f = fixture();
    let syncs = 0;
    f.context.sync = async () => {
      if (++syncs === 3 && timing === "write") f.target.containsFormula = true;
    };
    const insert = f.api.insert(payload, "Sheet1!B7");
    if (timing === "write") {
      await assert.rejects(insert, /Undo is unavailable/);
      await assert.rejects(f.api.undo(), /no insert/);
    } else {
      await insert;
      assert.equal(f.target.valuesAsJson[0][0].type, "String");
      if (timing === "never") await f.api.undo();
      else {
        f.target.containsFormula = true;
        await assert.rejects(f.api.undo(), /changed/);
      }
    }
    assert.equal(!!f.target.cleared, timing === "never");
  }
});

test("incomplete or retyped readback cannot authorize a clear", async () => {
  for (const alter of [
    t => { t.valueTypes[0][1] = "RichValue"; },
    t => { t.valueTypes[2][1] = "Integer"; }, // Original value has a fractional part.
    t => { t.valueTypes[3][0] = "String"; },
    t => { t.values.pop(); },
    t => { t.formulas[1].pop(); },
    t => { t.valueTypes = []; },
    t => { t.address = "Sheet1!C7:D10"; },
    t => { t.values[3][1] = t.formulas[3][1] = 100000000000001; }
  ]) {
    const f = fixture(), payload = structuredClone(data);
    payload.values[3][1] = 100000000000000;
    let syncs = 0;
    f.context.sync = async () => { if (++syncs === 3) alter(f.target); };
    await assert.rejects(f.api.insert(payload, "Sheet1!B7"), /Undo is unavailable/);
    assert.equal(f.api.canUndo(), false);
    await assert.rejects(f.api.undo(), /no insert/);
    assert.equal(f.target.cleared, undefined);
  }
});

test("an integer value reported as Integer instead of Double remains undoable", async () => {
  const f = fixture(), payload = structuredClone(data);
  payload.values[3][1] = 1250;
  let syncs = 0;
  f.context.sync = async () => { if (++syncs === 3) f.target.valueTypes[3][1] = "Integer"; };
  await f.api.insert(payload, "Sheet1!B7");
  assert.equal(f.api.canUndo(), true);
  await f.api.undo();
  assert.equal(f.target.cleared, true);
});

test("invalid styles, out-of-bounds highlights and widths cannot trigger partial writes", async () => {
  for (const patch of [
    {styles:[{r:0,c:1,fill:"red"}]}, {highlights:[{r:-1,c:0}]}, {widths:[25]},
    {widths:[10,NaN]}, {styles:[{r:0,c:0,indent:300}]},
    {styles:[{r:1,c:0,numFormat:"[Blue]0"}]}, {styles:[{r:1,c:0,numFormat:"=1+2"}]}
  ]) {
    const f=fixture();
    await assert.rejects(f.api.insert({...data,...patch},"Sheet1!B7"), /formatting/);
    assert.equal(f.target.valuesAsJson,undefined);
    assert.equal(f.api.canUndo(),false);
  }
});

test("oversize decoration stops before write and prompts for smaller input", async () => {
  const f=fixture();
  const values=Array.from({length:1001}, () => ["A","B"]);
  const big={values,percent:values.map(() => [false,false]),highlights:[{r:0,c:0}]};
  await assert.rejects(f.api.insert(big,"Sheet1!B7"),/2,000/);
  assert.equal(f.target.valuesAsJson,undefined);
  assert.equal(f.api.canUndo(),false);
});

test("manual and automatic inserts require every row and column to be visible", async () => {
  for (const auto of [true,false]) {
    for (const hidden of [{rowHidden:true}, {rowHidden:null}, {columnHidden:true},
                          {columnHidden:null}, {visibleRows:3}, {visibleRows:undefined}]) {
      const f = fixture();
      Object.assign(f.target,hidden);
      const anchor = await f.api.capture();
      await assert.rejects(f.api.insert(data,anchor.address,auto ? anchor : undefined),/hidden or filtered/);
      assert.equal(f.target.valuesAsJson,undefined);
      assert.equal(f.target.lastNumberPatch,undefined);
      assert.equal(f.api.canUndo(),false);
    }
    const f = fixture();
    f.target.columns[0].format.columnWidth=0;
    const anchor = await f.api.capture();
    await assert.rejects(f.api.insert(styled,anchor.address,auto ? anchor : undefined),/hidden or filtered/);
    assert.equal(f.target.valuesAsJson,undefined);
    assert.equal(f.target.columns[0].format.columnWidth,0);
  }
});

test("Undo waits for a filtered range to become fully visible again", async () => {
  const f = fixture();
  await f.api.insert(data,"Sheet1!B7");
  f.target.visibleRows = 3;
  await assert.rejects(f.api.undo(),/hidden or filtered/);
  assert.equal(f.target.cleared,undefined);
  assert.equal(f.api.canUndo(),true);
  f.target.visibleRows = 4;
  await f.api.undo();
  assert.equal(f.target.cleared,true);
});

test("failed writes do not enable undo", async () => {
  const f=fixture();
  let syncs=0;
  f.context.sync=async () => { if (++syncs===3) throw Error("host unavailable"); };
  await assert.rejects(f.api.insert(styled,"Sheet1!B7"),/confirm the insert/);
  assert.equal(f.api.canUndo(),false);
});

test("undo survives rejected writes and touches neither other sheets nor unrelated formatting", async () => {
  const f=fixture();
  await f.api.insert(styled,"Sheet1!B7");
  await assert.rejects(f.api.insert(styled,"Sheet1!B7"),/contains/);
  assert.equal(f.api.canUndo(),true);
  f.target.numbers[1][1]="0.00";
  await f.api.undo();
  assert.equal(f.target.numbers[1][1],"0.00");
  assert.equal(f.api.canUndo(),false);
});

test("manual insert rejects a replacement sheet even if its name and address match", async () => {
  for (const replacement of ["selection", "lookup"]) {
    const f = fixture();
    const other = {...f.sheet, id:"new-id"};
    if (replacement === "selection") {
      let first = true;
      f.book.getSelectedRange = () => {
        if (first) { first = false; return f.selection; }
        return {...f.selection, worksheet:other};
      };
    } else f.book.worksheets.getItem = () => other;
    await assert.rejects(f.api.insert(data,"Sheet1!B7"), /changed/);
    assert.equal(f.target.valuesAsJson, undefined);
  }
});

test("a rapid selection change and return cannot authorize automatic insertion", async () => {
  const f = fixture();
  let events = 0;
  await f.api.watch(() => {}, () => { events++; });
  assert.equal(events,0);
  const anchor = await f.api.capture();
  let interrupted = false;
  f.context.sync = async () => {
    if (interrupted) return;
    interrupted = true;
    f.selection.address = "Sheet1!C8";
    const away = f.changes.fire();
    f.selection.address = "Sheet1!B7";
    const back = f.changes.fire();
    assert.equal(events,2);
    await Promise.all([away,back]);
  };
  await assert.rejects(f.api.insert(data,anchor.address,anchor),/changed/);
  assert.equal(f.target.valuesAsJson,undefined);
});

test("incompatible inherited masks stop auto-insert and manual repair is undoable", async () => {
  for (const code of ["0%", "mm/dd/yyyy", ";;;","0,,", "0", "0.0;0.0", "0.0%", "0.0 \"m\"",
                       "[<0]0.0;[Red](0.0);0", "0;[White](0.0)", "0;[Color2](0.0)",
                       '0.0";(0.0);";0.0', "0.0\\;(0.0);0.0",
                       '"¥"#,##0.00', "$0.00", '0.00"€"', "\\£0.00", "[$€-407]0.00", '0.0;("$"0.0)']) {
    const f = fixture();
    f.target.numbers[3][1] = code;
    const anchor = await f.api.capture();
    await assert.rejects(f.api.insert(data,anchor.address,anchor),/destination format/,code);
    assert.equal(f.target.valuesAsJson,undefined);
    assert.equal(f.target.numbers[3][1],code);
    await f.api.insert(data,anchor.address);
    assert.equal(f.target.numbers[3][1],"General");
    assert.equal(f.target.numbers[2][1],"0.00%");
    await f.api.undo();
    assert.equal(f.target.numbers[3][1],code);
  }
});

test("hidden zeros are caught even with conditions, escaped delimiters, and literal semicolons", async () => {
  const payload = structuredClone(data);
  payload.values[3][1] = 0;
  for (const code of ['[=0]"";0;0', "0;[Red](0);[White]0", '0";";(0);;@', "0\\;;(0);;@"]) {
    const f = fixture();
    f.target.numbers[3][1] = code;
    const anchor = await f.api.capture();
    await assert.rejects(f.api.insert(payload,anchor.address,anchor),/destination format/,code);
    assert.equal(f.target.valuesAsJson,undefined);
    await f.api.insert(payload,anchor.address);
    assert.equal(f.target.values[3][1],0);
    assert.equal(f.target.numbers[3][1],"General");
    await f.api.undo();
    assert.equal(f.target.numbers[3][1],code);
  }
});

test("hidden or substituted labels stop automatic insertion and manual repair is undoable", async () => {
  for (const code of [";;;", '0;0;0;"Unknown"', '0;0;0;"@"', "0;0;0;\\@", '0;0;0;"USD "@',
                      "0;[Red](0);0;[White]@", "0;0;0;[Color2]@"]) {
    const f = fixture();
    f.target.numbers[0][1] = code;
    f.target.numbers[3][0] = ";;;"; // Empty source cell.
    const anchor = await f.api.capture();
    await assert.rejects(f.api.insert(data,anchor.address,anchor),/destination format/,code);
    assert.equal(f.target.valuesAsJson,undefined);
    assert.equal(f.target.numbers[0][1],code);
    await f.api.insert(data,anchor.address);
    assert.equal(f.target.values[0][1],"00123");
    assert.equal(f.target.numbers[0][1],"General");
    assert.equal(f.target.numbers[3][0],";;;");
    await f.api.undo();
    assert.equal(f.target.numbers[0][1],code);
  }
});

test("ordinary number, text, and accounting templates keep visible labels intact", async () => {
  for (const code of ["General", "@", "0.00", "0;[Red](0);0;@", '0";;;"', "0\\;0;0;0",
                      '_($* #,##0.00_);_($* (#,##0.00);_($* "-"??_);_(@_)']) {
    const f = fixture();
    f.target.numbers[0][1] = code;
    const anchor = await f.api.capture();
    await f.api.insert(data,anchor.address,anchor);
    assert.equal(f.target.lastNumberPatch[0][1],null,code);
    assert.equal(f.target.numbers[0][1],code);
  }
});

test("compatible templates stay intact and explicit yen formats are accepted", async () => {
  for (const code of ["0.00", "#,##0.0", "0.00;[Red](0.00)", "0.00;\\(0.00\\)",
                      '0.00";";[Red](0.00)', "0.00\\;;[Red](0.00)"]) {
    const f = fixture();
    f.target.numbers[3][1] = code;
    const anchor = await f.api.capture();
    await f.api.insert(data,anchor.address,anchor);
    assert.equal(f.target.lastNumberPatch[3][1], null,code);
    assert.equal(f.target.numbers[3][1],code);
  }
  const f = fixture(), yen = '"¥"#,##0.00;("¥"#,##0.00)';
  await f.api.insert({...data,styles:[{r:3,c:1,numFormat:yen}]},"Sheet1!B7");
  assert.equal(f.target.numbers[3][1],yen);
  await f.api.undo();
  assert.equal(f.target.numbers[3][1],"General");
});

async function plainNumbers(formatting=false) {
  const policy = readFileSync(join(__dirname,"public/policy.js"),"utf8");
  const {decorate} = await import("data:text/javascript;base64,"+Buffer.from(policy).toString("base64"));
  const cells = [["Item","Amount"],["A","5,500"],["B","5,500"],["C","(1,234.50)"]];
  const values = [["Item","Amount"],["A",5500],["B",5.5],["C",-1234.5]];
  return decorate({values,percent:values.map(()=>[false,false])},
    [{cells,masks:new Set(),flags:[]}],formatting,false);
}

test("numeric General cells retain grouping, decimal places and accounting signs with or without picture styling", async () => {
  for (const formatting of [false,true]) for (const auto of [false,true]) {
    const f = fixture(), payload = await plainNumbers(formatting);
    f.target.numbers[2][1] = "GENERAL";
    const original = structuredClone(f.target.numbers);
    const anchor = await f.api.capture();
    await f.api.insert(payload,anchor.address,auto ? anchor : undefined);
    assert.deepEqual(f.target.values,payload.values);
    assert.deepEqual(f.target.valueTypes.map(row=>row[1]),["String","Double","Double","Double"]);
    assert.deepEqual(f.target.numbers.map(row=>row[1]),["General","#,##0","0.000","#,##0.00;(#,##0.00)"]);
    assert.equal(f.target.lastNumberPatch[0][1],null);
    await f.api.undo();
    assert.deepEqual(f.target.numbers,original);
    assert.equal(f.target.cleared,true);
  }
});

test("plain defaults respect explicit templates and still stop automatic writes to conflicting masks", async () => {
  const payload = await plainNumbers();
  for (const automatic of [false,true]) {
    const f = fixture();
    f.target.numbers[1][1] = "0.00";
    f.target.numbers[3][1] = "0.0;[Red](0.0)";
    const original = structuredClone(f.target.numbers);
    const anchor = await f.api.capture();
    await f.api.insert(payload,anchor.address,automatic ? anchor : undefined);
    assert.deepEqual(f.target.lastNumberPatch.map(row=>row[1]),[null,null,"0.000",null]);
    assert.deepEqual(f.target.numbers.map(row=>row[1]),["General","0.00","0.000","0.0;[Red](0.0)"]);
    await f.api.undo();
    assert.deepEqual(f.target.numbers,original);
  }
  for (const code of ["0%", "mm/dd/yyyy", "0", ";;;", '"$"0.00']) {
    const f = fixture();
    f.target.numbers[2][1] = code;
    const original = structuredClone(f.target.numbers);
    const anchor = await f.api.capture();
    await assert.rejects(f.api.insert(payload,anchor.address,anchor),/destination format/);
    assert.equal(f.target.valuesAsJson,undefined);
    assert.deepEqual(f.target.numbers,original);
    await f.api.insert(payload,anchor.address);
    assert.equal(f.target.numbers[2][1],"General");
    assert.equal(f.target.numbers[1][1],"#,##0");
    await f.api.undo();
    assert.deepEqual(f.target.numbers,original);
  }
});

test("General defaults reject unsupported, unit-changing, nonnumeric, or rounding masks before any write", async () => {
  for (const item of [
    {r:3,c:1,numFormat:"0"}, {r:3,c:1,numFormat:"[Blue]0.0"}, {r:3,c:1,numFormat:"0.00%"},
    {r:3,c:1,numFormat:'"€"0.00'}, {r:3,c:1,numFormat:"0.0;(0)"}, {r:3,c:1,numFormat:"=1+2"},
    {r:2,c:1,numFormat:"0.00"}, {r:0,c:1,numFormat:"0.00"}, {r:4,c:1,numFormat:"0.00"}
  ]) {
    const f=fixture();
    await assert.rejects(f.api.insert({...data,generalFormats:[item]},"Sheet1!B7"),/formatting/);
    assert.equal(f.target.valuesAsJson,undefined);
  }
});

test("a changed General default prevents undo both during readback and after insertion", async () => {
  for (const during of [false,true]) {
    const f=fixture(), payload=await plainNumbers();
    if (during) {
      let syncs=0;
      f.context.sync=async()=>{ if (++syncs===3) f.target.numbers[1][1]="0.00"; };
      await assert.rejects(f.api.insert(payload,"Sheet1!B7"),/Undo is unavailable/);
      assert.equal(f.api.canUndo(),false);
    } else {
      await f.api.insert(payload,"Sheet1!B7");
      f.target.numbers[1][1]="0.00";
      await assert.rejects(f.api.undo(),/changed/);
    }
    assert.equal(f.target.cleared,undefined);
    assert.equal(f.target.numbers[1][1],"0.00");
  }
});

test("source currency replaces conflicting masks with styling off and Undo restores every mask", async () => {
  const policy = readFileSync(join(__dirname,"public/policy.js"),"utf8");
  const {decorate} = await import("data:text/javascript;base64,"+Buffer.from(policy).toString("base64"));
  const cells = [["Region","Price"],["A","€125.00"],["B","$129.50"],["C","£199.00"]];
  const values = [["Region","Price"],["A",125],["B",129.5],["C",199]];
  const payload = decorate({values,percent:values.map(()=>[false,false])},
    [{cells,masks:new Set(),flags:[]}],false,false);
  for (const auto of [true,false]) {
    const f = fixture();
    f.target.numbers[1][1] = '"$"#,##0.00';
    f.target.numbers[2][1] = "¥#,##0";
    f.target.numbers[3][1] = "0%";
    const original = structuredClone(f.target.numbers);
    const anchor = await f.api.capture();
    await f.api.insert(payload,anchor.address,auto ? anchor : undefined);
    assert.deepEqual(f.target.values,values);
    assert.deepEqual(f.target.numbers.map(row=>row[1]),["General",'"€"0.00','"$"0.00','"£"0.00']);
    await f.api.undo();
    assert.deepEqual(f.target.numbers,original);
  }
});

test("a concurrent format or width change cannot become an undo baseline", async () => {
  for (const alter of [
    t => { t.visibleRows = 3; },
    t => { t.numbers[0][1] = ";;;"; },
    t => { t.numbers[2][1] = '"new-format-"0.0%'; },
    t => { t.columns[1].format.columnWidth = 175; },
    t => { t.formats[0][0].format.fill.color = "#FACADE"; },
    t => { t.formats[0][0].format.font.bold = false; },
    t => { t.formats[1][0].format.indentLevel = 4; },
    t => { t.formats[3][1].format.borders.top.style = "Dash"; }
  ]) {
    const f = fixture();
    // Resolve the format result from the host when sync has returned.
    f.target.getCellProperties = () => ({get value() { return structuredClone(f.target.formats); }});
    let syncs = 0;
    f.context.sync = async () => { if (++syncs === 3) alter(f.target); };
    await assert.rejects(f.api.insert(styled,"Sheet1!B7"),/Undo is unavailable/);
    assert.equal(f.api.canUndo(),false);
    await assert.rejects(f.api.undo(),/no insert/);
    assert.equal(f.target.cleared,undefined);
  }
});

test("a new incompatible inherited format is detected during readback", async () => {
  const f = fixture();
  let syncs = 0;
  f.context.sync = async () => { if (++syncs === 3) f.target.numbers[3][1] = "0%"; };
  await assert.rejects(f.api.insert(data,"Sheet1!B7"),/Undo is unavailable/);
  assert.equal(f.api.canUndo(),false);
});

// Deliver independent edits between the snapshot request and sync completion.
// No Office process, clipboard, or workbook is accessed by these tests.
function withEvents() {
  const f = fixture();
  const handler = () => ({
    registrations:0,
    add(fn) { this.fire = fn; this.registrations++; }
  });
  const worksheets = f.book.worksheets;
  f.dataEvent = worksheets.onChanged = handler();
  f.styleEvent = worksheets.onFormatChanged = handler();
  f.event = (address,opts={}) => ({address,worksheetId:f.sheet.id,source:"Remote",...opts});
  let batched = false, batch = 0;
  f.target.load = () => { batched = true; };
  f.context.sync = async () => {
    if (!batched) return;
    batched = false;
    f.onRead?.(++batch);
  };
  return f;
}

test("a coauthor editing the starting cell during recognition stops auto-insert", async () => {
  const f = withEvents();
  const anchor = await f.api.capture();
  f.dataEvent.fire(f.event("B7"));
  await assert.rejects(f.api.insert(data,anchor.address,anchor),/starting cell changed/);
  assert.equal(f.target.valuesAsJson,undefined);
});

test("overlapping coauthor edits stop manual and automatic preflight", async () => {
  for (const automatic of [false,true]) {
    for (const [address,options] of [
      ["C10",{}], ["'Cost, year'!$A$4:$B$7",{}], ["A1,D8,C8",{}],
      ["7:7",{}], ["B:C",{}], ["2:2",{changeType:"RowInserted"}],
      ["A:A",{changeType:"ColumnDeleted"}], ["",{changeType:"Unknown"}]
    ]) {
      const f = withEvents();
      const anchor = automatic ? await f.api.capture() : undefined;
      f.onRead = batch => { if (batch===1) f.dataEvent.fire(f.event(address,options)); };
      await assert.rejects(f.api.insert(styled,"Sheet1!B7",anchor),/destination changed/,address);
      assert.equal(f.target.valuesAsJson,undefined);
      assert.equal(f.api.canUndo(),false);
    }
  }
});

test("event guards ignore other sheets, disjoint ranges, and this add-in's own events", async () => {
  const f = withEvents();
  f.onRead = () => {
    for (const address of ["B6","A8","D7","C11","AA10:AB11","A1:A3,D6:D10"]) {
      f.dataEvent.fire(f.event(address));
    }
    f.dataEvent.fire(f.event("B7",{worksheetId:"different-sheet"}));
    f.dataEvent.fire(f.event("B7:C10",{source:"Local",triggerSource:"ThisLocalAddin"}));
  };
  for (let i=0;i<2;i++) {
    await f.api.insert(styled,"Sheet1!B7");
    f.styleEvent.fire(f.event("B7:C10",{source:"Local"}));
    assert.equal(f.api.canUndo(),true);
    await f.api.undo();
  }
  assert.equal(f.dataEvent.registrations,1);
  assert.equal(f.styleEvent.registrations,1);
});

test("an already submitted write cannot promise undo after an overlapping remote edit", async () => {
  const f = withEvents();
  f.onRead = batch => { if (batch===2) f.styleEvent.fire(f.event("B:B")); };
  await assert.rejects(f.api.insert(styled,"Sheet1!B7"),/Undo is unavailable/);
  assert.equal(f.api.canUndo(),false);
  assert.equal(f.target.cleared,undefined);
});

test("changing a cell back to its old value does not rearm undo", async () => {
  for (const source of ["Local","Remote"]) {
    const f = withEvents();
    await f.api.insert(data,"Sheet1!B7");
    f.dataEvent.fire(f.event("C9",{source,triggerSource:"Unknown"}));
    assert.equal(f.api.canUndo(),false);
    await assert.rejects(f.api.undo(),/changed/);
    assert.equal(f.target.cleared,undefined);
  }
});

test("changed events during the undo check stop the clear even for a stale readback", async () => {
  const f = withEvents();
  await f.api.insert(styled,"Sheet1!B7");
  f.onRead = () => f.dataEvent.fire(f.event("B7"));
  await assert.rejects(f.api.undo(),/changed/);
  assert.equal(f.target.cleared,undefined);
  assert.equal(f.api.canUndo(),false);
});

test("a remote change during an already submitted clear warns instead of claiming success", async () => {
  const f = withEvents();
  await f.api.insert(data,"Sheet1!B7");
  const clear = f.target.clear.bind(f.target), sync = f.context.sync;
  let queued;
  f.target.clear = what => { queued = what; };
  f.context.sync = async () => {
    await sync();
    if (queued) {
      f.dataEvent.fire(f.event("C8"));
      clear(queued);
    }
  };
  await assert.rejects(f.api.undo(),/overlapped Undo/);
  assert.equal(f.target.cleared,true);
  assert.equal(f.api.canUndo(),false);
});

test("unavailable event subscription leaves the static snapshot guards in place", async () => {
  const f = withEvents();
  f.dataEvent.add = () => { throw new Error("Unsupported"); };
  await f.api.insert(data,"Sheet1!B7");
  f.target.values[1][0] = "edited";
  await assert.rejects(f.api.undo(),/changed/);
  assert.equal(f.target.cleared,undefined);
});

test("only fixed international currency masks reach Excel and Undo restores the template", async () => {
  const policy = readFileSync(join(__dirname,"public/policy.js"),"utf8");
  const {decorate} = await import("data:text/javascript;base64,"+Buffer.from(policy).toString("base64"));
  const cells = [["Name","Amount"],["A","CHF 1’230.50"],["B","(13,40 EUR)"],["C","R$ 13,00"]];
  const values = [["Name","Amount"],["A",1230.50],["B",-13.4],["C",13]];
  for (const formatting of [true,false]) {
    const payload = decorate({values,percent:values.map(()=>[false,false])},
      [{cells,masks:new Set(),flags:[]}],formatting,false);
    const f = fixture(), original = structuredClone(f.target.numbers);
    await f.api.insert(payload,"Sheet1!B7");
    assert.deepEqual(f.target.values,values);
    assert.deepEqual(f.target.numbers.map(row=>row[1]),
      ["General",'"CHF "#,##0.00','"EUR "0.00;("EUR "0.00)','"R$ "0.00']);
    await f.api.undo();
    assert.deepEqual(f.target.numbers,original);
  }
  for (const numFormat of ['"ABC "0.00','"CHF "0.00%','"EUR "0;("USD "0)','"CHF "=1+2','"USD "0;[Blue]0']) {
    const f = fixture();
    await assert.rejects(f.api.insert({...data,styles:[{r:1,c:1,numFormat}]},"Sheet1!B7"),/Invalid formatting/);
  }
});

// Drive the real pane and LTExcel together. Only Office's workbook and the
// local reader/converter are fixtures. Never open an application or clipboard.
test("paste an image, review a disputed amount, insert, clear the draft and undo in Excel",async()=>{
  const {pane}=require("./test_pane.js");
  const {api,target}=fixture();
  const {$,state,calls,paste,flush}=await pane(body=>{
    const {cells}=JSON.parse(body);
    const percent=cells.map((row,r)=>[false,r===2]);
    cells[1][1]=Number(cells[1][1].replace(",",""));
    cells[2][1]=Number(cells[2][1].replace("%",""))/100;
    return {values:cells,percent,percentDigits:percent.map(row=>row.map(Number)),
      reports:[{exact:0,rounded:0,different:0,issues:[]}]};
  },api);
  assert.equal($("destination").textContent,"Sheet1!B7");
  assert.equal(calls.length,0);
  const cells=[["Item","Value"],["Output","5,300"],["Margin","12.5%"],["=1+2","00123"]];
  const checks=structuredClone(cells);
  checks[1][1]="5,500";
  state.scan={tables:[{cells,checks,checkStatus:"complete"}]};
  paste([{type:"image/png"}]);await flush();
  assert.equal(target.raw,undefined);
  $("reviewChoices").onclick();
  assert.match($("difference").textContent,/B2/);
  $("useTesseract").onclick();await flush();
  assert.equal(state.request.cells[1][1],"5,500");
  $("insert").onclick();await flush();
  assert.match($("notice").textContent,/Inserted in Sheet1!B7:C10/);
  assert.equal(target.values[1][1],5500);
  assert.equal(target.numberFormat[1][1],"#,##0");
  assert.equal(target.values[2][1],0.125);
  assert.equal(target.numberFormat[2][1],"0.0%");
  assert.equal(target.valueTypes[3][0],"String");
  assert.equal(target.values[3][0],"=1+2");
  assert.equal(target.values[3][1],"00123");
  $("clear").onclick();
  assert.equal($("empty").hidden,false);
  assert.equal($("undo").hidden,false);
  assert.equal(target.values[1][1],5500);
  await $("undo").onclick();
  assert.equal($("undo").hidden,true);
  assert.ok(target.valueTypes.flat().every(type=>type==="Empty"));
  assert.ok(target.numbers.flat().every(code=>code==="General"));
  assert.equal(calls.some(c=>c.route==="/api/clipboard"),false);
});

test("a workbook selection event during clipboard recognition cancels automatic insertion",async()=>{
  const {pane}=require("./test_pane.js");
  const {api,selection,changes,target}=fixture();
  const {$,state,calls,toggle,flush}=await pane(undefined,api);
  state.scan={tables:[{source:"tsv",cells:[["Item","Amount"],["East","5"],["West","3"],["Total","8"]]}]};
  let finish;
  state.holdScan=new Promise(resolve=>{finish=resolve;});
  toggle("autoInsert");
  $("paste").onclick();
  await new Promise(resolve=>setImmediate(resolve));
  selection.address="Sheet1!C8";
  await changes.fire();
  finish();await flush();
  assert.equal($("destination").textContent,"Sheet1!C8");
  assert.match($("notice").textContent,/selection changed/i);
  assert.equal(target.raw,undefined);
  assert.equal(calls.filter(c=>c.route==="/api/clipboard").length,1);
});
