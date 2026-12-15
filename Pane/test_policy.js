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

function accountingRow(label, values, readings, repeats=[]) {
  const cells=[[label,...values]], checks=[[label,...readings]];
  const table={...sample(),cells,checks,checked:values.length+1,decisions:{}};
  for (const [i,vision] of values.entries()) {
    const second=readings[i], c=i+1, key="0:"+c;
    if (vision===second) continue;
    table.decisions[key]={value:vision,cropConfirmed:repeats.includes(c),passes:4};
    table.flags.push({r:0,c,key,vision,second,chosen:vision,uncertain:true,decided:true});
  }
  return table;
}

test("only superficial differences in plain labels resolve without numeric evidence",async()=>{
  const {resolveReadings,needsReview}=await policy;
  for (const [vision,second,review] of [
    ["Cash","CASH ....",false],["Net sales....","Net sales",false],
    ["Cash","Cash flow",true],["USD","USD....",true],["Millions","millions...",true],
    ["Sales 2024","Sales 2024...",true],["Sales","",true],["Retail","Re.tail",true]
  ]) {
    const t=sample(), f={r:1,c:0,key:"1:0",vision,second,chosen:vision,decided:true,uncertain:true};
    t.flags=[f];
    resolveReadings(t);
    assert.equal(needsReview(f),review,vision);
    f.contested=true;
    resolveReadings(t);
    assert.equal(needsReview(f),true);
  }
});

test("stacked grouping evidence uses block coordinates and the typed value at its own offset",async()=>{
  const {resolveReadings,needsReview}=await policy;
  const cells=[["Inventory","7,400"],["Cash","3,270"],["Profit","(1,300)"]];
  const checks=structuredClone(cells);
  checks[2][1]="(1300)";
  const f={r:2,c:1,key:"2:1",vision:"(1,300)",second:"(1300)",chosen:"(1,300)",decided:true,uncertain:true};
  const t={...sample(),cells,checks,flags:[f],decisions:{"2:1":{value:f.chosen,corroborated:true}},
    arithmetic:{groupedUS:[[0,1],[1,1],[2,1]]}};
  const values=[["Other",450],["",""],["Inventory",7400],["Cash",3270],["Profit",-1300]];
  const data={values,percent:values.map(()=>[false,false])};
  resolveReadings(t,data,2);
  assert.equal(needsReview(f),false);
  resolveReadings(t,data,0);
  assert.equal(needsReview(f),true);
  values[4][1]=1300;
  resolveReadings(t,data,2);
  assert.equal(needsReview(f),true);
});

test("layout warnings take priority for images and structured tables",async()=>{
  const {assessment}=await policy;
  for (const source of [undefined,"html","tsv","pdf"]) {
    const [level,reason]=assessment({...sample(),source,layoutWarning:true});
    assert.equal(level,"review");
    assert.match(reason,/layout.*rows or columns/i);
  }
});

test("split accounting signs require review without changing source cells",async()=>{
  const {assessment}=await policy;
  const cases=[
    [["Item","","Amount",""],["Revenue","$","900.00",""],["Returns","(","125.00",")"]],
    [["Item","Amount","",""],["Returns","（","１２０","）"]],
    [["Item","","","Amount",""],["Refund","(","€","1.025,40",")"]],
    [["Item","Amount",""],["Loss","125",")"]],
    [["Item","","Amount"],["Fees","(","1 234,50"]],
    [["Item","Sign","Amount"],["Refund","-","125"]],
    [["Item","Amount","Segno"],["Reso","125","−"]],
    [["Item","","Amount"],["Refund","-","125"]],
    [["Item","","2024","","2023"],["Sales","$","900","$","800"],["Returns","−","125","−","110"]],
    [["Item","","Rate"],["Change","−","4.5%"]],
    [["Refund","−","125"]]
  ];
  for (const cells of cases) {
    const original=structuredClone(cells);
    for(const source of ["tsv","html","pdf",undefined]) {
      const t={...sample(),cells,source,checked:cells.length*cells[0].length};
      const [level,message]=assessment(t);
      assert.equal(level,"review",JSON.stringify(cells));
      assert.match(message,/Row \d+.*accounting sign/);
      assert.deepEqual(cells,original);
    }
  }
});

test("ordinary dash placeholders, signed values and empty cells remain eligible",async()=>{
  const {assessment}=await policy;
  const ready=cells=>assert.equal(assessment({...sample(),source:"tsv",cells})[0],"ready",JSON.stringify(cells));
  for (const dash of ["-","–","—","−","‒"]) {
    ready([["Item","2024","2023"],["Interest",dash,"350"]]);
    ready([["Account","Current","Prior"],["Tax","1,250.00",dash]]);
    ready([["Item","Note","Balance"],["Cash",dash,"450"]]);
    ready([["Line","","Amount"],["Sales","200","275"],["Returns",dash,"125"]]);
  }
  ready([["Tax","—","50"]]);
  ready([["Item","","Amount"],["Tax","—","50"]]);
  ready([["Item","Amount"],["Pre-tax income","(125)"],["Loss","−50"]]);
  ready([["Item","Sign","Amount"],["Refund","-",""]]);
  ready([["Item","","Amount"],["Revenue","$","125"]]);
});

test("a detached mark needs the exact amount and independent accounting evidence",async()=>{
  const {assessment,decorate}=await policy;
  const pair=()=>accountingRow("Total assets",["28,175","23,654"],["S 28,175","S 23,654"],[1,2]);
  const row=pair();
  assert.equal(assessment(row)[0],"check");
  assert.deepEqual(decorate({values:row.cells},[row],false,false).highlights,[{r:0,c:1},{r:0,c:2}]);
  for(const mutate of [
    t=>{ t.decisions["0:1"].cropConfirmed=false; },
    t=>{ t.decisions["0:2"].value="23,655"; },
    t=>{ t.flags[0].contested=true; },
    t=>{ t.flags[1].decided=false; },
    t=>{ t.checkStatus="partial"; },
    t=>{ t.checked--; },
    t=>{ t.edited.add("0:1"); },
    t=>{ t.arithmetic={different:1}; },
    t=>{ t.arithmetic={caution:[[0,1]]}; },
    t=>{ t.cells[0][0]="Sales (EUR)"; },
    t=>{ t.cells[0][0]="Seconds"; },
  ]) {
    const t=pair();
    mutate(t);
    assert.equal(assessment(t)[0],"review",String(mutate));
  }
  const money=other=>accountingRow("Net income",["$ 1,354","$ 2,676","8,231"],["$ 1,354","$ 2,676",other]);
  assert.equal(assessment(money("S 8,231"))[0],"check");
  for(const mark of ["S8,231","S 8.231","S 8,23","S 8,239","S +8,231","S (8,231)","S 8,231%",
    "S 8,231m","S 8,231¹","¥ 8,230","S $ 8,231","S 8,231 USD","-8,231","8,231)","8,231x"])
    assert.equal(assessment(money(mark))[0],"review",mark);
  assert.equal(assessment(accountingRow("Revenue",["3,456"],["S 3,456"],[1]))[0],"review");
  assert.equal(assessment(accountingRow("Revenue",["1,500","8,231"],["$ 1,500","S 8,231"]))[0],"review");
});

test("a stray quote can precede an independently confirmed year in a sequence",async()=>{
  const {assessment}=await policy;
  const dates=(noise,proof=[1,2])=>accountingRow("Fiscal year",["2025","2024"],[noise,"' 2024"],proof);
  assert.equal(assessment(dates("' 2025"))[0],"check");
  assert.equal(assessment(dates("_ 2025"))[0],"check");
  assert.equal(assessment(dates("' 2025",[2]))[0],"review");
  for(const other of ["' 2026","' 202","' 2025E","' 2025¹","- 2025","Q1 2025","202,5","2025/26"])
    assert.equal(assessment(dates(other))[0],"review",other);
  assert.equal(assessment(accountingRow("Units",["2025","2024"],["' 2025","2024"],[1]))[0],"review");
  assert.equal(assessment(accountingRow("",["2025","2021"],["' 2025","2021"],[1]))[0],"review");
});

test("a missing value or unit cannot pass on a decision or pass count alone",async()=>{
  const {assessment}=await policy;
  for (const [a,b] of [["15",""],["","18"],["15","I"],["B",""],["Revenue ($mm)","Revenue"],
                       ["Income in millions","Income in billions"],["Revenue EUR","Revenue USD"],
                       ["Net sales",""],["Margin %","Margin"],
                       ["%",""],["FY 2024","FY"],["Earnings (USD)","Earnings"]]) {
    const t=accountingRow("Amount",[a],[b]);
    t.flags[0].uncertain=false;
    assert.equal(assessment(t)[0],"review",a+" vs "+b);
  }
});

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
  assert.equal(level({flags:[{vision:"4",second:"$ 4",chosen:"$ 4",decided:true,uncertain:true}]}),"check");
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
  // A printed zero changes calculations such as AVERAGE and COUNT.
  // A lone zero needs independent support just like any other figure.
  assert.equal(level("0","",{uncertain:true}),"review");
  assert.equal(level("0","",{uncertain:false}),"review");
  assert.equal(level("0","",{uncertain:true,corroborated:true}),"check");
  assert.equal(level("0","",{contested:true}),"review");
  assert.equal(level("2022","P22",{contested:true,corroborated:true}),"review");
});
test("one reader finding zero or another number requires evidence for the chosen value",async()=>{
  const {assessment}=await policy;
  for (const value of ["0","0.00","0,0","０","14","(15)"]) {
    for (const [a,b] of [[value,""],["",value]]) {
      const t=accountingRow("Balance",[a],[b]);
      const f=t.flags[0], d=t.decisions[f.key];
      t.cells[0][1]=f.chosen=d.value=value;
      f.uncertain=false;
      assert.equal(assessment(t)[0],"review",JSON.stringify([a,b]));
      d.cropConfirmed=true;
      assert.equal(assessment(t)[0],"check");
      d.value="unrelated";
      assert.equal(assessment(t)[0],"review");
      d.value=value;
      d.contested=f.contested=true;
      assert.equal(assessment(t)[0],"review");
      d.contested=f.contested=false;
      d.cropConfirmed=false;
      d.corroborated=f.corroborated=true;
      assert.notEqual(assessment(t)[0],"review");
      t.cells[0][1]=f.chosen=d.value="";
      assert.equal(assessment(t)[0],"review");
    }
  }
});

test("keeping a currency mark is safe, losing the only printed unit is not",async()=>{
  const {assessment,decorate}=await policy;
  for (const marked of ["€12.50","$ 12.50","12.50 £","￥ 12.50"]) {
    for (const [a,b] of [[marked,"12.50"],["12.50",marked]]) {
      const t=accountingRow("Revenue",[a],[b],[1]);
      const f=t.flags[0], d=t.decisions[f.key];
      f.corroborated=d.corroborated=true;
      f.uncertain=false;
      t.cells[0][1]=f.chosen=d.value="12.50";
      assert.equal(assessment(t)[0],"review",marked);
      assert.deepEqual(decorate({values:t.cells},[t],false,false).highlights,[{r:0,c:1}]);
      t.cells[0][1]=f.chosen=d.value=marked;
      assert.equal(assessment(t)[0],"ready",marked);
    }
  }
});

test("correction memory excludes old and new currency, scale, and unit headings",async()=>{
  const {Corrections,assessment}=await policy;
  const {codes}=require("../Tests/currencies.json");
  const make=(h,s)=>({...sample(),cells:[[h,"Amount"],[s,"20"],[s,"30"]]});
  const attempt=(oldHeading,oldLabel,newHeading,newLabel)=>{
    const memory=new Corrections(), original=make(oldHeading,oldLabel);
    memory.capture(original);
    original.cells[0][0]=newHeading;
    original.cells[1][0]=newLabel;
    original.edited.add("1:0");
    memory.learn([original]);
    for (const h of [oldHeading,newHeading]) {
      const following=make(h,oldLabel);
      memory.capture(following);
      assert.deepEqual(following.cells.map(r=>r[0]),[h,oldLabel,oldLabel]);
      assert.equal(following.reused.size,0);
    }
    assert.equal(memory.entries.size,0);
  };
  attempt("Currency","USD","Currency","EUR");
  for (const token of [...codes,"eur","ＵＳＤ","USDmn","in millions","Sales (SEK)","Revenue in billions",
                        "Amounts in thousands","basis points","bps","Percent","US dollars","Milioni"]) {
    attempt("Item",token,"Item","Corrected");
    attempt("Item","Unchanged","Item",token);
    attempt(token,"Revenve",token,"Revenue");
  }
  for (const code of codes) {
    const t=accountingRow("Currency",[code],["CODE"],[1]);
    assert.equal(assessment(t)[0],"review",code);
  }
  for (const h of ["Currency","Valuta","CCY","Unit","Unità","Scale","Exchange rates"]) {
    attempt(h,"Revenve",h,"Revenue");
    attempt("Item","Revenve",h,"Revenue");
  }
  const stale=new Corrections();
  stale.entries.set(JSON.stringify(["item",0,"Revenve"]),"USD");
  stale.entries.set(JSON.stringify(["item",0,"USD"]),"EUR");
  for (const raw of ["USD","Revenve"]) {
    const next=make("Item",raw);
    stale.capture(next);
    assert.equal(next.reused.size,0);
    assert.equal(next.cells[1][0],raw);
  }
});

test("the pane pauses for a lone zero or a dropped currency before writing",async()=>{
  const {pane}=require("./test_pane.js");
  for(const [vision,second,value,evidence,written] of [
    ["","0","0",{},0], ["0","","0",{},0], ["","0","0",{cropConfirmed:true},1],
    ["0","","0",{corroborated:true},1], ["","0","0",{contested:true,cropConfirmed:true},0],
    ["12.50","€12.50","12.50",{corroborated:true},0],
    ["€12.50","12.50","12.50",{cropConfirmed:true},0],
    ["12.50","€12.50","€12.50",{},1], ["4","$ 4","$ 4",{},1]
  ]) {
    const {$,state,toggle,flush,writes}=await pane();
    state.scan={tables:[{cells:[["Balance",vision]],checks:[["Balance",second]],checkStatus:"complete",
      decisions:{"0:1":{value,uncertain:false,reason:"Synthetic decision",passes:3,...evidence}}}]};
    toggle("autoInsert");
    $("paste").onclick();
    await flush();
    assert.equal(writes.length,written,JSON.stringify({vision,second,value,evidence}));
    if(written) assert.equal(writes[0].values[0][1],value);
    else assert.match($("notice").textContent,/Auto-insert skipped/);
  }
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
test("plain number defaults follow typed values and stacked rows, never masks or source styles", async()=>{
  const {decorate}=await policy;
  const a={cells:[["5,500","5,500","5,500"],["2026","00123","($2.50)"]],flags:[],masks:new Set(),
    styles:[{r:0,c:0,numFormat:'"$"0.00'}]};
  const b={cells:[["(1 200,50)","0.000","(90)"],["4.105%","-.25","１，０００"]],flags:[],masks:new Set(["0:2"])};
  const values=[[5500,5.5,"5,500"],[2026,"00123",-2.5],["","",""],[-1200.5,0,-90],[.04105,-.25,1000]];
  const percent=values.map((_,r)=>[r===4,false,false]);
  const payload=decorate({values,percent},[a,b],false,true);
  assert.deepEqual(payload.generalFormats,[
    {r:0,c:0,numFormat:"#,##0"}, {r:0,c:1,numFormat:"0.000"},
    {r:3,c:0,numFormat:"#,##0.00;(#,##0.00)"}, {r:3,c:1,numFormat:"0.000"},
    {r:4,c:1,numFormat:"0.00"}, {r:4,c:2,numFormat:"#,##0"}
  ]);
  assert.deepEqual(payload.styles,[{r:1,c:2,numFormat:'"$"0.00;("$"0.00)'}]);
  assert.equal(payload.widths,undefined);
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

test("every warning category highlights the same worksheet coordinate, even on an accepted cell",async()=>{
  const {decorate,numericWarnings}=await policy;
  const a=sample(),b=sample();
  const values=[...a.cells,["",""],...b.cells];
  for (const key of numericWarnings) {
    b.arithmetic={[key]:[[1,1]]};
    const payload={values,percent:values.map(()=>[false,false])};
    decorate(payload,[a,b],false,false);
    assert.deepEqual(payload.highlights,[{r:4,c:1}],key);
  }
});
