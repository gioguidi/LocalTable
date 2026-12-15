// Run with node --test Pane/test_currency.js. Uses only synthetic tables.
const {test} = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const text = readFileSync(join(__dirname,"public/policy.js"),"utf8");
const policy = import("data:text/javascript;base64,"+Buffer.from(text).toString("base64"));

test("currency units and printed precision survive either picture formatting setting", async () => {
  const {decorate} = await policy;
  const cases = [
    ["€125.00",125,'"€"0.00'],
    ["$1,250",1250,'"$"#,##0'],
    ["$1,250.00",1250,'"$"#,##0.00'],
    ["£1.250",1.25,'"£"0.000'],
    ["($1.20)",-1.2,'"$"0.00;("$"0.00)'],
    ["(1 234,50 €)",-1234.5,'"€"#,##0.00;("€"#,##0.00)'],
    ["￥０",0,'"¥"0'],
    ["–¥ 8.20",-8.2,'"¥"0.00'],
    ["＄.00000000000001",1e-14,'"$"0.00000000000000'],
    ["0,000 €",0,'"€"0.000'],
    ["1.000,000 €",1000,'"€"#,##0.000'],
    ["1,000.000 €",1000,'"€"#,##0.000']
  ];
  const table = {cells:cases.map(([s])=>[s]), flags:[], masks:new Set(),
    styles:[{r:0,c:0,bold:true,fill:"#00BBFF",numFormat:'"¥"0'}]};
  for (const formatting of [false,true]) {
    const values = cases.map(([,v])=>[v]);
    const data = decorate({values,percent:values.map(()=>[false])},[table],formatting,true);
    assert.deepEqual(data.styles.map(s=>s.numFormat),cases.map(([,,code])=>code));
    assert.deepEqual(data.values,cases.map(([,v])=>[v]));
    if (!formatting) {
      assert.equal(data.widths,undefined);
      assert.deepEqual(data.styles[0],{r:0,c:0,numFormat:'"€"0.00'});
    }
  }
});

test("plain, text and masked cells never gain a currency format from the surrounding table", async () => {
  const {decorate} = await policy;
  const table = {cells:[["Sales (€)","€50","$20","1,000.00","£1.50","8%"]],
    flags:[],masks:new Set(["0:4"]),styles:[{r:0,c:3,numFormat:'"$"0.00'}]};
  const values = [["Sales (€)","€50",20,1000,"",0.08]];
  const data = decorate({values,percent:[[false,false,false,false,false,true]]},[table],false,true);
  assert.deepEqual(data.styles,[{r:0,c:2,numFormat:'"$"0'}]);
  assert.deepEqual(data.values,values);
});

test("stacked unit and scale warnings share offsets, omit masks, and do not duplicate highlights", async () => {
  const {decorate} = await policy;
  const a = {cells:[["Price"],["€4"]],flags:[],masks:new Set(),
    arithmetic:{mixedCurrency:[[1,0]],issues:[[1,0]]}};
  const b = {cells:[["Price"],["$3"],[""],["1,200"]],flags:[],masks:new Set(["2:0"]),
    arithmetic:{mixedCurrency:[[1,0],[2,0]],scaleRisk:[[1,0],[3,0]]}};
  const values = [["Price"],[4],[""],["Price"],[3],[""],["1,200"]];
  for (const formatting of [false,true]) {
    const data = decorate({values,percent:values.map(()=>[false])},[a,b],formatting,false);
    assert.deepEqual(data.highlights,[{r:1,c:0},{r:4,c:0},{r:6,c:0}]);
    assert.deepEqual(data.styles.filter(s=>s.numFormat).map(s=>[s.r,s.numFormat]),[[1,'"€"0'],[4,'"$"0']]);
  }
});

test("ISO currency, apostrophe grouping, and parentheses retain precision", async () => {
  const {numberFormat} = await policy;
  const examples = [
    ["CHF 1’000.40",1000.4,'"CHF "#,##0.00'],
    ["1'200,50 EUR",1200.5,'"EUR "#,##0.00'],
    ["(1’200 CHF)",-1200,'"CHF "#,##0;("CHF "#,##0)'],
    ["R$ 1.300,12",1300.12,'"R$ "#,##0.00'],
    ["PLN 23,80",23.8,'"PLN "0.00'],
    ["₹12,304.45",12304.45,'"₹"#,##0.00'],
    ["₽ 9 123,10",9123.1,'"₽"#,##0.00'],
    ["₩ 23",23,'"₩"0'],
    ["3’012.500",3012.50,"#,##0.000"]
  ];
  for (const [raw,value,expected] of examples) assert.equal(numberFormat(raw,value,false),expected,raw);
  assert.equal(numberFormat("(12,50) %",-.125,true,2),"0.00%;(0.00%)");
  assert.equal(numberFormat("ABC 23",23,false),undefined);
  assert.equal(numberFormat("CHF 1.200","CHF 1.200",false),undefined);
});

test("Swift and Python currency examples produce only Excel-approved formats", async () => {
  const {numberFormat} = await policy;
  const {codes,examples,unsupported} = require("../Tests/currencies.json");
  const source = readFileSync(join(__dirname,"public/excel.js"),"utf8")
    .replace('import { Office, Excel } from "/office/index.js";', "");
  const valid = require("node:vm").runInNewContext(source+"\nvalidNumberFormat", {window:{}});
  for (const code of codes) {
    for (const [template,value,mask] of examples) {
      const input = template.replace("CODE",code);
      const format = numberFormat(input,value ?? input,false);
      assert.equal(format,mask?.replaceAll("CODE",code),input);
      if (format) assert.ok(valid(format),format);
    }
    assert.ok(!valid('"'+code+' "0.00%'));
    assert.ok(!valid('"'+code+' "0;[Red]0'));
  }
  for (const code of unsupported) assert.ok(!valid('"'+code+' "0.00'));
});
