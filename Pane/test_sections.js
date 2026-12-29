const {test}=require("node:test");
const assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const {pane}=require("./test_pane.js");
const policy=import("data:text/javascript;base64,"+readFileSync(join(__dirname,"public/policy.js")).toString("base64"));

test("preserve real empty rows, percentages, styles, and marks in three sections",async()=>{
  const {omitSpacers}=await policy;
  const blocks=[{cells:[1,2]},{cells:[1,2]},{cells:[1]}];
  const values=[["A"],[""],[""],["B"],[.25],[""],[10]];
  const data={values,percent:values.map(([v])=>[v===.25]),percentDigits:values.map(([v])=>[v===.25?2:0]),
    styles:[{r:3,c:0,bold:true}],generalFormats:[{r:6,c:0}],highlights:[{r:4,c:0}]};
  const result=omitSpacers(data,blocks);
  assert.deepEqual(result.values,[["A"],[""],["B"],[.25],[10]]);
  assert.equal(result.percent[3][0],true);
  assert.equal(result.percentDigits[3][0],2);
  assert.equal(result.styles[0].r,2);
  assert.equal(result.highlights[0].r,3);
  assert.equal(result.generalFormats[0].r,4);
  assert.equal(data.values.length,7);
  assert.throws(()=>omitSpacers({...data,styles:[{r:2,c:0}]},blocks),/boundaries/);
  data.values[2]=[0];
  assert.throws(()=>omitSpacers(data,blocks),/boundaries/);
});

test("omit spacers only on confirmed manual insert and reset with each scan",async()=>{
  const {$,state,toggle,flush,writes}=await pane();
  const cells=[["Item","Amount"],["Inventory","200"]];
  state.scan={tables:[{cells,checks:cells},{cells,checks:cells,redacted:["1:1"]}]};
  const clean={exact:0,rounded:0,different:0,issues:[]};state.reports=[clean,clean];
  $("paste").onclick();
  await flush();
  toggle("stack"); await flush();
  assert.equal($("continuousOption").hidden,false);
  toggle("continuous"); $("insert").onclick(); await flush();
  assert.equal(writes.length,0);
  assert.equal($("insert").textContent,"Insert anyway",$("notice").textContent);
  assert.match($("notice").textContent,/start on rows 1, 3 of the import/);
  $("insert").onclick(); await flush();
  assert.equal(writes.length,1);
  assert.equal(writes[0].values.length,4);
  assert.equal(writes[0].values[3][1],"");
  assert.deepEqual(state.request.blockHeights,[2,2]);
  $("paste").onclick(); await flush();
  assert.equal($("continuous").checked,false);
});
