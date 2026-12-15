// Exercise the real preview, final validation and Auto-insert gate together.
const {test} = require("node:test");
const assert = require("node:assert/strict");
const {pane} = require("./test_pane.js");

function sample(vision, second, value) {
  const cells=[["Item","2025","2024"],["Net income",vision,"806"],
    ["Sales","8,104","6,238"],["Expenses","(2,287)","(1,090)"]];
  const checks=structuredClone(cells);
  checks[1][1]=second;
  const decision={value:vision,corroborated:true,uncertain:true,passes:3,reason:"Crop differs."};
  const table={cells,checks,decisions:{"1:1":decision},checkStatus:"complete"};
  const values=[cells[0],["Net income",value,806],["Sales",8104,6238],["Expenses",-2287,-1090]];
  const report={exact:0,rounded:0,different:0,issues:[],groupedUS:[[2,1],[3,1]]};
  const payload={values,percent:values.map(row=>row.map(()=>false)),reports:[report]};
  return {table,payload,decision,report};
}

async function exercise({table,payload}, allow, reason) {
  const {$,state,flush,writes,toggle}=await pane(()=>structuredClone(payload));
  state.scan={tables:[table]};
  toggle("autoInsert");
  $("paste").onclick();
  await flush(); await flush();
  assert.equal(writes.length,allow ? 1 : 0,String(reason));
  return {$,writes};
}

test("a damaged final stroke requires independent confirmation and checked financial peers", async()=>{
  for (const [vision,second,value] of [["821","82]",821],["11,891","11,89]",11891],["5,081","5,08 |",5081]]) {
    const source=sample(vision,second,value);
    if (vision.includes(",")) source.report.groupedUS.push([1,1]);
    source.decision.cropConfirmed=second.endsWith("|");
    const {$,writes}=await exercise(source,true,vision);
    assert.equal(writes[0].values[1][1],value);
    assert.equal(writes[0].highlights,undefined);
    $("resolvedChoices").onclick();
    assert.equal($("tessText").textContent,second);
    assert.match($("decisionReason").textContent,/final digit/);
  }
  for (const mutate of [
    x=>{x.decision.corroborated=false;},
    x=>{x.decision.contested=true;},
    x=>{x.decision.separatorRetry=true;},
    x=>{x.table.cells[1][0]="Account number";},
    x=>{x.table.checks[1][2]="807";},
    x=>{x.table.checks[1][1]="82 |";},
    x=>{x.table.checks[1][1]="81]";},
    x=>{x.table.checks[1][1]="822";},
    x=>{x.table.checks[1][1]="82%";},
    x=>{x.table.checks[1][1]="$82]";},
    x=>{x.report.groupedUS.pop();},
    x=>{x.payload.values[1][1]=82;},
    x=>{x.payload.percent[1][1]=true;},
    x=>{x.report.ambiguous=[[1,1]];},
    x=>{x.report.different=1;},
  ]) {
    const x=sample("821","82]",821);
    mutate(x);
    await exercise(x,false,mutate);
  }
});

test("currency and mixed grouping keep every digit, sign and unit",async()=>{
  for (const [a,b,n,allow] of [
    ["$ 6,341","$6.341",6341,true],["$ (6,341)","$ (6.341)",-6341,true],
    ["4,012,671","4.012.671",4012671,true],["4,012,671","4 012 671",4012671,true],
    ["4,012,671","4.012,671",4012671,false],["4,012,671","4 012,671",4012671,false],
    ["4,012,671","4 012.671",4012671,false],["4,012,671","4,012 671",4012671,false],
    ["4.012,671","4,012,671",4012671,false],["4,012.671","4,012,671",4012671,false],
    ["4 012,671","4,012,671",4012671,false],["4 012.671","4,012,671",4012671,false],
    ["$ 4,012,671","$4.012,671",4012671,false],["(4,012,671)","(4 012.671)",-4012671,false],
    ["4,012,671","4.012.67]",4012671,false],
    ["$ 6,341","6.341",6341,false],["6,341","$6.341",6341,false],
    ["$ 6,341","€ 6.341",6341,false],["$ (6,341)","$ 6.341",-6341,false],
    ["4,012,671","4,012.671",4012671,false],["4,012,671","4.012,677",4012671,false],
    ["4,012,671","4.012,671",4012.671,false]
  ]) {
    const x=sample(a,b,n);
    x.report.groupedUS.push([1,1]);
    await exercise(x,allow,a+" vs "+b);
  }
});

test("a dollar-bearing peer must preserve the only printed currency", async()=>{
  for (const [other,allow] of [["8,104",true],["€8,104",false],["8.104",false]]) {
    const x=sample("6,341","6.341",6341);
    x.report.groupedUS.push([1,1]);
    x.table.cells[2][1]="$8,104";
    x.table.checks[2][1]=other;
    x.table.decisions["2:1"]={value:"$8,104",uncertain:false,reason:"Currency.",passes:1};
    await exercise(x,allow,other);
  }
});

test("exact balanced groups outside the normal currency report also need a matching crop", async()=>{
  for (const cropConfirmed of [true,false]) {
    const x=sample("6,341","6.341",6341);
    x.table.cells[3]=["Total","14,445","7,044"];
    x.table.checks[3]=[...x.table.cells[3]];
    x.payload.values[3]=["Total",14445,7044];
    Object.assign(x.report,{exact:1,balanced:[[1,1],[2,1],[3,1]],groupedUS:[]});
    x.decision.cropConfirmed=cropConfirmed;
    await exercise(x,cropConfirmed,"a crop is required");
    x.report.exact=0;
    x.report.rounded=1;
    await exercise(x,false,"a rounded sum must not certify the separator");
  }
});

function equation(first,other,amount) {
  const x=sample(first,other,amount);
  x.table.cells[3]=["Total",String(8104+amount),"7,044"];
  x.table.checks[3]=[...x.table.cells[3]];
  x.payload.values[3]=["Total",8104+amount,7044];
  Object.assign(x.report,{exact:1,balanced:[[1,1],[2,1],[3,1]],groupedUS:[[2,1]]});
  return x;
}

test("an exact equation can support retained decimal places or a clipped closing parenthesis",async()=>{
  for (const [a,b,n] of [
    ["1,234.50","1234.50",1234.5],["€1.234,50","€1234,50",1234.5],
    ["($153.16)","($153.16",-153.16],["(91)","(91",-91]
  ]) {
    const x=equation(a,b,n);
    const {$,writes}=await exercise(x,true,a);
    assert.equal(writes[0].values[1][1],n);
    assert.equal(writes[0].highlights,undefined);
    $("resolvedChoices").onclick();
    assert.match($("decisionReason").textContent,/balance exactly/);
  }
  for (const cropConfirmed of [true,false]) {
    const x=equation("1,234.50","1.234.50",1234.50);
    x.decision.cropConfirmed=cropConfirmed;
    await exercise(x,cropConfirmed,"the second decimal must be independently verified");
    x.table.checks[1][1]="1.234.51";
    await exercise(x,false,"different decimal digits require review");
  }
  for (const mutate of [
    x=>{x.report.exact=0;x.report.rounded=1;},
    x=>{x.report.balanced=[[0,2],[1,2],[2,2]];},
    x=>{x.decision.contested=true;},
    x=>{x.decision.corroborated=false;},
    x=>{x.payload.values[1][1]=153.16;},
    x=>{x.payload.percent[1][1]=true;},
    x=>{x.report.scaleRisk=[[1,1]];},
    x=>{x.table.checks[1][1]="$153.16";},
    x=>{x.table.checks[1][1]="($153.18";},
    x=>{x.table.checks[1][1]="(153.16";},
    x=>{x.table.checks[1][1]="($15316";},
    x=>{x.table.checks[1][1]="($153.16%";},
    x=>{x.table.checkStatus="partial";}
  ]) {
    const x=equation("($153.16)","($153.16",-153.16);
    mutate(x);
    await exercise(x,false,mutate);
  }
});

test("a detached S under earnings per share stays visible with two dollar peers",async()=>{
  for (const [heading,other,mark,allow] of [
    ["Earnings per share:","Earnings per share:","S 8.63",true],
    ["Earnings per share:","Earnings per year:","S 8.63",false],
    ["Units","Units","S 8.63",false],
    ["Earnings per share:","Earnings per share:","S$ 8.63",false],
    ["Earnings per share:","Earnings per share:","S 8.83",false]
  ]) {
    const cells=[[heading,"","",""],["Basic","$ 24.61","$ 15.19","8.63"]];
    const checks=structuredClone(cells);
    checks[0][0]=other; checks[1][3]=mark;
    const decisions={"1:3":{value:"8.63",uncertain:true,passes:2,reason:"Detached mark."}};
    const table={cells,checks,decisions,checkStatus:"complete"};
    const values=[cells[0],["Basic",24.61,15.19,8.63]];
    const payload={values,percent:values.map(row=>row.map(()=>false)),reports:[{exact:0,rounded:0,different:0,issues:[]}]};
    const {writes}=await exercise({table,payload},allow,heading+" vs "+mark);
    if (allow) assert.deepEqual(Array.from(writes[0].highlights,p=>[p.r,p.c]),[[1,3]]);
  }
});

test("a disputed minus blocks auto-insert with either two or three readers", async () => {
  for (const confirmed of [false, true]) {
    const value = confirmed ? -0.0498 : 0.0498;
    const sampleData = sample("4.98%", "-4.98%", value);
    sampleData.payload.percent[1][1] = true;
    Object.assign(sampleData.decision, {
      signRetry:true, corroborated:confirmed, value:confirmed ? "-4.98%" : "4.98%"
    });
    await exercise(sampleData, false, "the sign must remain visible for review");
  }
});
