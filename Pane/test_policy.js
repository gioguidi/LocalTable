const {test} = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const moduleText = readFileSync(join(__dirname,"public/policy.js"),"utf8");
const policy = import("data:text/javascript;base64,"+Buffer.from(moduleText).toString("base64"));

function sample() {
  return {cells:[["Item","Amount"],["Revenve","(1,280)"]],masks:new Set(),flags:[],checked:4,
          checkStatus:"complete",edited:new Set()};
}
test("rounded, incomplete, conflicting and structured imports",async()=>{
  const {assessment}=await policy;
  const grid=sample();
  const level=extra=>assessment({...grid,...extra})[0];
  assert.equal(level({arithmetic:{rounded:2}}),"ready");
  assert.equal(level({arithmetic:{different:1}}),"review");
  assert.equal(level({fallback:true}),"review");
  assert.equal(level({checkStatus:"partial"}),"review");
  assert.equal(level({source:"pdf",skippedPages:[2]}),"review");
  assert.equal(level({source:"html",checked:0}),"ready");
  for(const [vision,second] of [["(14)","14"],["14%","14"],["10.50","10,50"],["36","39"]])
    assert.equal(level({flags:[{vision,second,uncertain:true,decided:true}]}),"review");
  assert.equal(level({flags:[{vision:"4",second:"$ 4",decided:true,uncertain:true}]}),"check");
});
test("only a corroborated number can supersede an unreadable token",async()=>{
  const {assessment}=await policy;
  const level=(vision,second,chosen=vision,corroborated=true)=>assessment({...sample(),
    flags:[{vision,second,chosen,corroborated,uncertain:true,decided:true}]})[0];
  assert.equal(level("0.2","().2"),"check");
  assert.equal(level("2022","P22"),"check");
  assert.equal(level("2022","P22","P22"),"review");
  assert.equal(level("2022","P22","2022",false),"review");
  for (const other of ["-2","(2)","2%","3","(2","2O%","2,00"])
    assert.equal(level("2",other),"review");
});
test("a retry or a third reader cannot clear conflicting printed figures",async()=>{
  const {assessment,decorate}=await policy;
  const conflicts=[["14","(14)"],["14","14%"],["36","39"],["120","1200"],
    ["12","−12"],[".2","2"],[".2%","2%"],["5.10","5,10"],["012","12"],
    ["12","12M"],["5x","5"],["10","10 bps"],["£4","$4"],["—","0"],["-","16"],
    ["–","(16)"],["-","-16"],["%","14%"],
    ["10m²","10m2"],["12¹","121"],["24.5*","25.5*"],["1.2(a)","(1.2)(a)"],
    ["12.4%[1]","12.4[1]"],["2.50†","2.50"],["34–","34+"],["10 25","1025"],
    ["12 million","12 billion"],["12m/s","12km/s"],["15 bps*","15%*"],["5M","5m"],
    ["FY 2024A","FY 2024E"],["2024F","2024"],["2025E","2026E"],["Q1 2025","Q2 2025"],
    ["USD 100","EUR 100"],["4 CAD","4 AUD"],["¥ 4","$ 4"],["₹40","¥40"],["1$2","12"],
    ["USD","EUR"],["$mm","$bn"],["%","bps"],["−","+"],["£","€"],["¥","¥14"],
    ["Sales ($mm)","Sales ($bn)"],["(in millions)","(in thousands)"],
    ["2022","M22"],["2022","P23"],["2.2","().2"]];
  for (const [a,b] of conflicts) for (const [vision,second] of [[a,b],[b,a]]) {
    for (const extra of [{},{corroborated:true},{contested:true}]) {
      const table=sample();
      table.flags=[{vision,second,key:"1:1",chosen:vision,uncertain:false,decided:true,...extra}];
      assert.equal(assessment(table)[0],"review",vision+" vs "+second);
      assert.deepEqual(decorate({values:table.cells},[table],false,false).highlights,[{r:1,c:1}]);
    }
  }
});
test("equivalent printed formats and independently confirmed blanks remain automatic",async()=>{
  const {assessment}=await policy;
  const level=(vision,second,extra={})=>assessment({...sample(),
    flags:[{vision,second,chosen:vision,decided:true,...extra}]})[0];
  for (const [a,b] of [["$ 4","4"],["$ (14)","−14"],["(12%)","-12%"],["１４","14"],
                       ["1 245.88","1245.88"],["1’234","1'234"],["1 250 000","1250000"],
                       ["￥ (12)","-12"],["(4£)","−4"],["FY 2024A","fy2024a"],["A 103","A103"]]) {
    assert.equal(level(a,b,{uncertain:false}),"ready");
    assert.equal(level(a,b,{uncertain:true}),"check");
  }
  assert.equal(level("17","",{uncertain:true,corroborated:true}),"check");
  assert.equal(level("17","",{uncertain:true}),"review");
  assert.equal(level("0","",{uncertain:true}),"check");
  assert.equal(level("0","",{contested:true}),"review");
  assert.equal(level("2022","P22",{contested:true,corroborated:true}),"review");
});
test("a saved spelling correction preserves failed checks and their highlights",async()=>{
  const {Corrections,assessment,decorate}=await policy;
  const corrections=new Corrections(), draft=sample();
  corrections.capture(draft);
  draft.cells[1][0]="Revenue";
  draft.edited.add("1:0");
  corrections.learn([draft]);
  for (const arithmetic of [{different:1,issues:[[1,1]]},{caution:[[1,1]]}]) {
    const next={...sample(),arithmetic};
    assert.equal(assessment(next)[0],"review");
    corrections.capture(next);
    assert.equal(next.cells[1][0],"Revenue");
    assert.equal(assessment(next)[0],"review");
    assert.deepEqual(decorate({values:next.cells},[next],false,false).highlights,
                     [{r:1,c:0},{r:1,c:1}]);
  }
  const valid={...sample(),arithmetic:{exact:1}};
  corrections.capture(valid);
  assert.equal(assessment(valid)[0],"check");
});
test("label memory is bounded to a matching header and never learns numbers",async()=>{
  const {Corrections}=await policy;
  const map=new Corrections(), table=sample();
  map.capture(table);
  table.cells[1]=["Revenue","1900"];
  table.edited=new Set(["1:0","1:1"]);
  map.learn([table]);
  const next=sample();
  map.capture(next);
  assert.deepEqual(next.cells[1],["Revenue","(1,280)"]);
  for(const item of [{...sample(),source:"pdf"},sample()]){
    if(!item.source)item.cells[0][0]="Account";
    map.capture(item);
    assert.equal(item.cells[1][0],"Revenve");
  }
  map.clear();
  const fresh=sample();
  map.capture(fresh);
  assert.equal(fresh.cells[1][0],"Revenve");
});
test("sheet coordinates include the blank row and preserve displayed precision",async()=>{
  const {decorate,numberFormat}=await policy;
  const a=sample(),b=sample();
  b.flags=[{key:"1:1",uncertain:true}];
  b.styles=[{r:1,c:0,indent:2,fill:"#CCEEFF"}];
  const values=[a.cells[0],["Revenue",-1280],["",""],b.cells[0],["Revenue",-1280]];
  const payload={values,percent:values.map(()=>[false,false])};
  decorate(payload,[a,b],true,true);
  assert.deepEqual(payload.highlights,[{r:4,c:1}]);
  assert.equal(payload.styles.find(s=>s.r===4&&s.c===0).indent,2);
  assert.equal(payload.styles.find(s=>s.r===4&&s.c===1).numFormat,"#,##0;(#,##0)");
  assert.equal(numberFormat("4.105%",.04105,true,3),"0.000%");
  assert.equal(numberFormat("$ (1,024.50)",-1024.5,false,0),'"$"#,##0.00;("$"#,##0.00)');
  assert.equal(numberFormat("￥ (1,024)",-1024,false,0),'"¥"#,##0;("¥"#,##0)');
  assert.equal(numberFormat("1 234,50",1234.5,false,0),"#,##0.00");
  assert.equal(numberFormat("=1+2","=1+2",false,0),undefined);
});
test("conversion warnings highlight only unmasked cells at stacked worksheet positions",async()=>{
  const {decorate}=await policy;
  const a=sample(),b=sample();
  a.arithmetic={unconverted:[[1,1]],ambiguous:[[1,1]]};
  b.arithmetic={mixedPercent:[[0,1],[1,1]],unconverted:[[1,0]]};
  b.masks.add("0:1");
  const values=[...a.cells,["",""],...b.cells];
  for(const formatting of [true,false]){
    const payload={values,percent:values.map(()=>[false,false])};
    decorate(payload,[a,b],formatting,false);
    assert.deepEqual(payload.highlights,[{r:1,c:1},{r:4,c:0},{r:4,c:1}]);
  }
});
