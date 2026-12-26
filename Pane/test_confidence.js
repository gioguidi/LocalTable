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

function repeated(vision,second,value,chosen=vision) {
  const x=sample(vision,second,value);
  Object.assign(x.decision,{value:chosen,corroborated:false,cropRepeat:chosen,crossCheck:chosen});
  if (chosen.includes(",")) x.report.groupedUS.push([1,1]);
  return x;
}

test("repeat crops need independent agreement on the exact printed sign, units, digits, and grouping",async()=>{
  for (const [a,b,n,allow] of [
    ["12,345","12.345",12345,true],["(1,230)","(1230)",-1230,true],
    ["2,345","2.345",2.345,false],["$ 12,345","$ 12.345",12345,true],
    ["1,234,567","1.234,567",1234567,false],["1,234,567","1 234.567",1234567,false],
    ["3,210","3.201",3210,false],["(1,230)","1230",-1230,false],
    ["2,345","$345",2345,false],["2,345","€ 2.345",2345,false],
    ["$ 2,345","R$ 2.345",2345,false],["23.45","23.45%",23.45,false],
    ["12,345","12,345k",12345,false]
  ]) {
    const x=repeated(a,b,n);
    x.decision.contested=true;
    await exercise(x,allow,a+" / "+b);
  }
  for (const mutate of [
    x=>{x.decision.crossCheck="";},x=>{x.decision.cropRepeat="12.345";},
    x=>{x.decision.targetedRetry=true;},x=>{x.report.groupedUS.shift();},
    x=>{x.report.scaleRisk=[[1,1]];},x=>{x.report.ambiguous=[[1,1]];},
    x=>{x.payload.percent[1][1]=true;},x=>{x.table.fallback=true;}
  ]) {
    const x=repeated("12,345","12.345",12345);
    x.decision.contested=true;
    mutate(x);
    await exercise(x,false,mutate);
  }
});

test("recovered separators must also match every digit and unit on the original crop",async()=>{
  for (const [previousCheck,allow] of [
    ["$ 2.340",true],["$ 2340",true],["$ 2.341",false],["$ 234.0",false],
    ["$ (2.340)",false],["2.340",false],["€ 2.340",false],["",false]
  ]) {
    const x=repeated("2,340","$ 2,340",2340,"$ 2,340");
    Object.assign(x.decision,{separatorRetry:true,previousCheck});
    await exercise(x,allow,previousCheck);
  }
});

test("a printed zero over a blank requires two readers even when repeated",async()=>{
  for (const [other,allow] of [["0",true],["",false],["00",false],["O",false]]) {
    const x=repeated("","0",0,"0");
    x.decision.crossCheck=other;
    await exercise(x,allow,other);
  }
  for (const second of ["-","(0)","$0","0%","10"]) {
    const x=repeated("0",second,0);
    await exercise(x,false,second);
  }
  const x=repeated("","0",0,"0");
  x.decision.targetedRetry=true;
  await exercise(x,false,"an invalid original reading is still a manual check");
});

test("annual peer support is confined to a checked sequence with matching amounts",async()=>{
  for (const change of [null,
    x=>{x.decision.cropConfirmed=false;},x=>{x.table.cells[0][3]="2022";x.table.checks[0][3]="2022";},
    x=>{x.report.groupedUS.pop();},x=>{x.report.groupedUS.shift();},
    x=>{x.table.checks[1][3]="12.740";},x=>{x.payload.values[1][3]=12.74;},
    x=>{x.payload.values[1][2]=12740;x.table.cells[1][2]=x.table.checks[1][2]="12,740";}
  ]) {
    const x=sample("4,567","4.567",4567);
    x.decision.cropConfirmed=true;
    x.table.cells=[["","2025","2024","2023"],["Cost","4,567","8,694","12,740"]];
    x.table.checks=structuredClone(x.table.cells);
    x.table.checks[1][1]="4.567";
    x.report.groupedUS=[[1,1],[1,2],[1,3]];
    x.payload.values=[x.table.cells[0],["Cost",4567,8694,12740]];
    x.payload.percent=x.payload.values.map(row=>row.map(()=>false));
    if (change) change(x);
    await exercise(x,!change,change);
  }
});

test("corroborated damage does not extend to alternate valid amounts or unit changes",async()=>{
  for (const [a,b,n,allow] of [
    ["€1.234,70","€1.234,7C",1234.7,true],["$ 7.56","7.56 $",7.56,true],
    ["€1.234,70","€1.234,78",1234.7,false],["€1.234,70","€1.234,7C",12347,false],
    ["(321.5)","(321.5]",-321.5,true],["(321.5)","321.5]",-321.5,false],
    ["$ 7.56","7.56 ₹",7.56,false],["₹7.56","₽7.56",7.56,false],
    ["7.56 KRW","7.56 RUB",7.56,false],["₩ 7.56","₽ 7.56",7.56,false],
    ["586","S86",586,false],["$7.56","R$7.56",7.56,false]
  ]) {
    const x=equation(a,b,n);
    x.decision.cropConfirmed=true;
    await exercise(x,allow,a+" / "+b);
  }
});

test("manual review is always required for PDF text and scanned PDF pages",async()=>{
  for (const source of ["pdf","pdf-ocr"]) {
    const x=sample("4,567","4.567",4567);
    x.report.groupedUS.push([1,1]);
    x.table.source=source;
    await exercise(x,false,source);
    x.table.skippedPages=[1,3];
    const {$}=await exercise(x,false,source+" gaps");
    assert.match($("notice").textContent,/Skipped PDF pages 1, 3/);
  }
});

test("only the punctuation after the entire printed date is cosmetic",async()=>{
  for (const [alt,allow] of [
    ["September 24.",true],["september 24",true],["September 23,",false],
    ["September 24, 2024",false],["2025 September 24,",false],["September 24%",false]
  ]) {
    const x=sample("September 24,",alt,"September 24,");
    x.decision.contested=true;
    await exercise(x,allow,alt);
  }
});

test("a retained label note stays highlighted and needs exact checks on the entire row",async()=>{
  for (const [second,allow] of [
    ["Services ')",true],["Services",true],["Services (2)",false],
    ["Services (USD)",false],["Other services",false]
  ]) {
    const x=equation("932","932",932);
    x.table.cells[1][0]=x.payload.values[1][0]="Services (1)";
    x.table.checks[1][0]=second;
    x.table.decisions={"1:0":{...x.decision,value:"Services (1)"}};
    x.table.cells[3][2]=x.table.checks[3][2]="7,044";
    x.report.exact=2;
    x.report.balanced.push([1,2],[2,2],[3,2]);
    const {writes}=await exercise(x,allow,second);
    if (allow) {
      assert.deepEqual(Array.from(writes[0].highlights,p=>[p.r,p.c]),[[1,0]]);
      x.report.balanced.splice(3);
      await exercise(x,false,"the other amount in the row is unchecked");
    }
  }
});

test("a detached accounting sign blocks every import path with inline or detached currencies",async()=>{
  const {codes}=require("../Tests/currencies.json");
  const examples=[
    ...codes.map(code=>[["Item","Sign","Amount"],["Cost","−",code+" 21.50"]]),
    [["Item","Sign","Amount"],["Cost","−","R$ 15"]],
    [["Item","Sign","Amount"],["Cost","−","10 EUR"]],
    [["Item","Sign","Amount"],["Cost","−","ＣＨＦ １’２３４.５０"]],
    [["Item","Sign","Currency","Amount"],["Cost","-","CHF","21.50"]],
    [["Item","Amount","Currency","Sign"],["Cost","21.50","R$","−"]],
    [["Item","Amount","Sign"],["Cost","5,00 PLN","−"]],
    [["Item","","Currency","Amount",""],["Cost","(","CHF","1’234.20",")"]],
    [["Item","","Amount","Currency",""],["Cost","","1'234.20","CHF",")"]],
    [["Item","","Amount"],["Cost","(R$","1.234,20"]],
    [["Item","","Amount"],["Cost","CHF (","1.50"]],
    [["Item","Amount",""],["Cost","85",") EUR"]],
    [["Item","Sign","Amount"],["Cost","R$ −","21.50"]],
    [["Item","","Balance"],["Sales","CHF","70"],["Cost","-","17"]]
  ];
  for (const source of ["tsv","html",undefined]) for (const cells of examples) {
    const table={source,cells,checkStatus:"complete",checks:structuredClone(cells)};
    const payload={values:cells,percent:cells.map(row=>row.map(()=>false)),reports:[{exact:0,rounded:0,different:0,issues:[]}]};
    const {$}=await exercise({table,payload},false,JSON.stringify([source,cells]));
    assert.match($("notice").textContent,/separate accounting sign/,JSON.stringify([source,cells]));
  }
});

test("a damaged glyph requires all readers, immutable peers and exact conversion",async()=>{
  const example=()=>{
    const x=sample("427","42?",427);
    Object.assign(x.decision,{crossCheck:"427",cropRepeat:"427"});
    return x;
  };
  const trusted=await exercise(example(),true,"identical confirmed digits");
  assert.equal(trusted.$("reviewChoices").hidden,true);
  for (const alternative of ["421","42-","?27","42%","(427)","42$","4.27","42","4?.7"]) {
    const x=example();
    x.table.checks[1][1]=alternative;
    const {state,$,flush}=await pane(()=>structuredClone(x.payload));
    state.scan={tables:[x.table]};
    $("paste").onclick();await flush();await flush();
    assert.equal($("reviewChoices").hidden,false,alternative);
  }
});

test("a verified amount beside a gridline stays inspectable and requires manual insertion",async()=>{
  for (const [a,b,n,percent=false] of [
    ["$80","| $80",80],["-24.80","| -24.80 |",-24.8],["(60)","(60) |",-60],
    ["0","0 |",0],["12,345","| 12,345",12345],["2.5%","| 2.5%",.025,true],
    ["-4%","-4% |",-.04,true]
  ]) {
    const x=sample(a,b,n);
    if (a.includes(",")) x.report.groupedUS.push([1,1]);
    x.payload.percent[1][1]=percent;
    const {$}=await exercise(x,false,b);
    assert.equal($("reviewChoices").hidden,true,b);
    assert.match($("confidence").textContent,/alignment/);
    $("resolvedChoices").onclick();
    assert.equal($("tessText").textContent,b);
    assert.match($("decisionReason").textContent,/vertical line/);
  }
});

test("gridline checks preserve ambiguous strokes, numeric warnings and contrary evidence",async()=>{
  for (const [a,b,n,percent=false] of [
    ["12","12|",12],["12","|12",12],["12","1 | 2",12],["12","| 12 3",12],
    ["12","| 12%",12],["12","| $12",12],["-12","| 12",-12],["-12","| -12",12],
    ["12.1","| 12.10",12.1],["12,345","| 12,345",12345],["12","| 12","12"],
    ["12%","| 12%",12,true],["12%","| 12%",.12],["12","| 12",.12,true]
  ]) {
    const x=sample(a,b,n);
    x.payload.percent[1][1]=percent;
    const {$}=await exercise(x,false,b);
    assert.equal($("reviewChoices").hidden,false,b);
  }
  for (const change of [
    x=>{x.decision.corroborated=false;},x=>{x.decision.contested=true;},
    x=>{x.decision.corroborated=false;x.decision.crossCheck="12";},
    x=>{x.decision.crossCheck="121";},x=>{x.decision.cropRepeat="121";},
    x=>{x.decision.previousCheck="121";},x=>{x.decision.targetedRetry=true;},
    x=>{x.table.layoutWarning=true;},x=>{x.table.estimated=true;},x=>{x.table.recovered=true;},
    x=>{x.table.fallback=true;},x=>{x.table.thirdReaderWarning="Reader unavailable";},
    x=>{x.report.ambiguous=[[1,1]];},x=>{x.report.different=1;}
  ]) {
    const x=sample("12","12 |",12);
    change(x);
    const {$}=await exercise(x,false,change);
    assert.equal($("reviewChoices").hidden,false,String(change));
  }
});

test("an attached line or gridline retry needs a detached edge in another row, plus its own reader",async()=>{
  for (const [amount,crop,peer,resolve,retry=false,value=Number(amount)] of [
    ["80","|80","| 8,104",true],["80","80|","8,104 |",true],
    ["80","|80|","| 8,104 |",true],["80","| 80","| 8,104",true,true],
    ["80","|80|","| 8,104",false],["80","|80","8,104 |",false],
    ["80","|80","|8,104",false],["80","|80","| 8,105",false],
    ["80","| 80","8,104 |",false,true],["1","1|","8,104 |",false],
    ["80","|180","| 8,104",false],["80","|-80","| 8,104",false],
    ["-80","|-80","| 8,104",true],["-80","|-80","| 8,104",false,false,80],
    ["(80)","(80)|","8,104 |",true,false,-80],["80%","|80%","| 8,104",true,false,.8],
    ["80%","|80%","| 8,104",false,false,80],["80%","|80","| 8,104",false,false,.8]
  ]) {
    const x=sample(amount,crop,value);
    x.payload.percent[1][1]=amount.endsWith("%");
    x.decision.targetedRetry=retry;
    x.table.checks[2][1]=peer;
    x.table.decisions["2:1"]={...x.decision,value:"8,104",targetedRetry:false};
    const {$}=await exercise(x,false,crop);
    assert.equal($("grid").tBodies[0].rows[1].cells[2].classList.contains("flag"),!resolve,crop);
    if (!resolve) continue;
    for (const decision of [{corroborated:false},{previousCheck:"180"}]) {
      const changed=structuredClone(x);
      Object.assign(changed.decision,decision);
      const blocked=await exercise(changed,false,crop);
      assert.equal(blocked.$("grid").tBodies[0].rows[1].cells[2].classList.contains("flag"),true,crop);
    }
  }
});

test("a verified gridline retry can clear a mark but cannot insert a table",async()=>{
  for (const previousCheck of [undefined,"180"]) {
    const x=sample("80","|80",80);
    Object.assign(x.decision,{corroborated:false,targetedRetry:true,cropRepeat:"80",previousCheck});
    x.table.checks[2][1]="| 8,104";
    x.table.decisions["2:1"]={value:"8,104",corroborated:true,uncertain:true,passes:3,reason:"Crop differs."};
    const {$}=await exercise(x,false,"retry");
    assert.equal($("grid").tBodies[0].rows[1].cells[2].classList.contains("flag"),previousCheck!==undefined);
  }
});

test("a detached border and another Vision reading need a second row with the same edge",async()=>{
  for (const [crop,peer,conflict,resolve] of [
    ["| 80","| 8,104",false,true],["80 |","8,104 |",false,true],
    ["80 |","| 8,104",false,false],["|80","| 8,104",false,false],
    ["| 80","| 8,104",true,false],["| 80","| 8,105",false,false],
    ["| 81","| 8,104",false,false],["| -80","| 8,104",false,false]
  ]) {
    const x=sample("80",crop,80);
    Object.assign(x.decision,{corroborated:false,crossCheck:"80",reviewConflict:conflict});
    x.table.checks[2][1]=peer;
    x.table.decisions["2:1"]={...x.decision,value:"8,104",crossCheck:"8,104"};
    const {$}=await exercise(x,false,crop);
    assert.equal($("grid").tBodies[0].rows[1].cells[2].classList.contains("flag"),!resolve,crop);
  }
});

test("repeated border-free crops stay inspectable, never authorize a write, and cannot override conflicting evidence",async()=>{
  const retry=second=>{
    const x=sample("80",second,80);
    Object.assign(x.decision,{corroborated:false,reviewRepeat:"80"});
    return x;
  };
  for (const crop of ["ja","| en","[ss","[80","| 80"]) {
    const {$}=await exercise(retry(crop),false,crop);
    assert.equal($("reviewChoices").hidden,true,crop);
    $("resolvedChoices").onclick();
    assert.equal($("tessText").textContent,crop);
  }
  for (const crop of ["","|","na |","nil","note","usd","kg/m","[%","80%","[81","[80]","-80","8o","(80)"]) {
    const {$}=await exercise(retry(crop),false,crop);
    assert.equal($("reviewChoices").hidden,false,crop);
  }
  for (const change of [
    x=>{x.decision.reviewRepeat="81";},x=>{x.decision.reviewConflict=true;},
    x=>{x.decision.previousCheck="18";},x=>{x.decision.targetedRetry=true;},
    x=>{x.decision.contested=true;},x=>{x.table.layoutWarning=true;},
    x=>{x.table.checkStatus="partial";},x=>{x.table.checks[1][2]="807";},
    x=>{x.payload.values[1][2]="806";},x=>{x.table.recovered=true;},
    x=>{x.report.scaleRisk=[[1,2]];},x=>{x.report.groupingReview=[[1,1]];},
    x=>{x.payload.percent[1][1]=true;},x=>{x.payload.values[1][1]=-80;}
  ]) {
    const x=retry("ja");
    change(x);
    const {$}=await exercise(x,false,change);
    assert.equal($("grid").tBodies[0].rows[1].cells[2].classList.contains("flag"),true,String(change));
  }
});

test("a border retry can use a matching column header when the rest of the row is disputed",async()=>{
  for (const [header,marked] of [["| 2025",false],["| 2026",true],["|2025",true]]) {
    const x=sample("80","[80",80);
    Object.assign(x.decision,{corroborated:false,reviewRepeat:"80"});
    x.table.checks[0][1]=header;
    x.table.checks[1][2]="807";
    x.table.decisions["0:1"]={value:"2025",uncertain:true,reason:"Header differs.",passes:2};
    const {$}=await exercise(x,false,header);
    assert.equal($("grid").tBodies[0].rows[1].cells[2].classList.contains("flag"),marked,header);
  }
});

test("a precise decimal beside a gridline needs an unambiguous scale and exact conversion",async()=>{
  for (const [amount,value,peer,typed,resolve] of [
    ["0.0064",.0064,"12",12,true],["12.345",12.345,"10.5",10.5,true],
    ["12.345",12.345,"10",10,false],["12.345",12.345,"10.5","10.5",false],
    ["12.345",12345,"10.5",10.5,false],["0.0064",.064,"10.5",10.5,false]
  ]) {
    const x=sample(amount,"| "+amount,value);
    x.table.cells[2][1]=x.table.checks[2][1]=peer;
    x.payload.values[2][1]=typed;
    x.report.groupedUS=[];
    const {$}=await exercise(x,false,amount);
    assert.equal($("reviewChoices").hidden,resolve,amount);
  }
});

test("a separate crop can confirm a gridline amount only for the current conversion",async()=>{
  for (const evidence of [{cropConfirmed:true},{cropRepeat:"180"}]) {
    const x=sample("180","| 180",180);
    Object.assign(x.decision,{corroborated:false,...evidence});
    const {$,writes,flush,state,toggle}=await pane(()=>structuredClone(x.payload));
    state.scan={tables:[x.table]};
    toggle("autoInsert");
    $("paste").onclick();
    await flush(); await flush();
    const cell=$("grid").tBodies[0].rows[1].cells[2];
    assert.equal(cell.classList.contains("flag"),false);
    assert.equal(writes.length,0);
    x.payload.values[1][1]=18;
    $("insert").onclick();
    await flush();
    assert.equal(cell.classList.contains("flag"),true);
    assert.equal(writes.length,0);
    assert.equal($("insert").textContent,"Insert anyway");
  }
});

test("unambiguous fixed-point amounts keep the printed digits, units, and precision",async()=>{
  for (const [first,second,value,percent=false] of [
    ["1 234,56","1234,56",1234.56],
    ["2 712,60","2712,60",2712.6],
    ["174,365.8","174365.8",174365.8],
    ["€1.243,56","€ 1243,56",1243.56],
    ["(1'452.23 CHF)","(1’452.23 CHF)",-1452.23],
    ["R$ 1.333,40","R$ 1333,40",1333.4],
    ["CHF 9'502.31","CHF 9502.31",9502.31],
    ["₹ 10,000.00","₹ 10000.00",10000],
    ["4,978.91","4.978,91",4978.91],
    ["−4,03%","-4.03%",-.0403,true],
    ["(99,10%)","(99.10%)",-.991,true],
    ["0.10%","0,10%",.001,true],
    ["1,277.92","1.277.92",1277.92],
    ["€3.199,12","€3.199.12",3199.12]
  ]) {
    const x=sample(first,second,value);
    x.decision.cropConfirmed=true;
    x.payload.percent[1][1]=percent;
    const {$,writes}=await exercise(x,true,first+" / "+second);
    assert.equal(writes[0].values[1][1],value);
    assert.equal(writes[0].percent[1][1],percent);
    assert.equal(writes[0].highlights,undefined);
    $("resolvedChoices").onclick();
    assert.equal($("tessText").textContent,second);
  }
});

test("spacing at a decimal or percent mark requires the same converted amount and scale",async()=>{
  for (const [a,b,value,percent] of [
    ["£42,912.55","£42 ,912.55",42912.55,false],["97,41","97, 41",97.41,false],
    ["14 %","14%",.14,true],["-0.95%","-0.95 %",-.0095,true]
  ]) {
    const x=sample(a,b,value);
    x.decision.crossCheck=a;
    x.payload.percent[1][1]=percent;
    const {$,writes}=await exercise(x,true,a);
    assert.equal(writes[0].highlights,undefined);
    $("resolvedChoices").onclick();
    assert.equal($("tessText").textContent,b);
    // Matching digits cannot override a different conversion result.
    x.payload.values[1][1]=value*100;
    const changed=await exercise(x,false,a);
    assert.equal(changed.$("reviewChoices").hidden,false);
  }
});

test("matching digits cannot clear a change of unit, sign, scale, precision, or a stale decision",async()=>{
  for (const [a,b,n,percent=false] of [
    ["12.34","12,35",12.34],["2,87%","2.87",.0287,true],["2,87%","2.87%",2.87,true],
    ["(12.30)","12,30",-12.3],["-12,30","12.30",-12.3],["12.30","12,3",12.3],
    ["CHF 1'234.50","USD 1'234.50",1234.5],["1 345,55 EUR","1345,55",1345.55],
    ["R$ 21.40","$ 21,40",21.4],["12.30*","12,30",12.3],["12.30","¹²,30",12.3],
    ["12.30","12,30%",12.3],["1.234,567","1,234.567",1234.567],
    ["£ 1,932.56","€ 1932.56",1932.56],["3'479.37","3°479.37",3479.37],
    ["04,00","4.00",4],["1,021.42","1.021.24",1021.42],["4,100.30","4.100.30",4.1003],
    ["1,231.45","12,31.45",1231.45],["1,231.45","1.231.45",123145]
  ]) {
    const x=sample(a,b,n);
    x.decision.cropConfirmed=true;
    x.payload.percent[1][1]=percent;
    await exercise(x,false,a+" / "+b);
  }
  for (const change of [
    x=>{x.decision.corroborated=false;},x=>{x.decision.contested=true;},
    x=>{x.decision.signRetry=true;},x=>{x.decision.targetedRetry=true;},
    x=>{x.decision.previousCheck="12.35";},x=>{x.table.checkStatus="partial";},
    x=>{x.report.scaleRisk=[[1,1]];},x=>{x.report.mixedPercent=[[1,1]];},
    x=>{x.report.mixedCurrency=[[1,1]];},x=>{x.report.unconverted=[[1,1]];},
    x=>{x.payload.values[1][1]="12.34";},x=>{x.payload.percent[1][1]=true;},
    x=>{x.table.fallback=true;},x=>{x.table.layoutWarning=true;}
  ]) {
    const x=sample("12,34","12.34",12.34);
    x.decision.cropConfirmed=true;
    change(x);
    await exercise(x,false,change);
  }
});

test("only uniformly repeated thousands marks are unambiguous without column hints",async()=>{
  for (const [a,b,n,allow] of [
    ["1,234,567","1.234.567",1234567,true],["1.234.567","1,234,567",1234567,true],
    ["(1,234,567)","(1.234.567)",-1234567,true],
    ["1,234,567","1.234,567",1234567,false],["1.234.567","1,234.567",1234567,false],
    ["1,234,567","1 234.567",1234567,false],["1,234,567","1234567",1234567,false],
    ["1,234,567","1.234.567",1234.567,false],["1,234","1.234",1234,false],
    ["1,234,567","1.243.567",1234567,false],["1,234,567","1.234.567%",1234567,false]
  ]) {
    const x=sample(a,b,n);
    x.report.groupedUS=[];
    await exercise(x,allow,a+" / "+b);
  }
});

test("a crop that changes words or diacritics needs an independent spelling check",async()=>{
  for (const [first,second,chosen,cropConfirmed,corroborated,allow] of [
    ["Pêche","Peche","Peche",true,false,false],
    ["Pêche","Peche","Pêche",false,false,false],
    ["Pêche","Peche","Pêche",true,false,true],
    ["Working capital","Working capitai","Working capitai",true,false,false],
    ["Working capitaI","Working capital","Working capital",false,true,true],
    ["Materials","MATERIALS","Materials",false,false,true]
  ]) {
    const x=sample("174","174",174);
    x.table.cells[1][0]=first;
    x.table.checks[1][0]=second;
    x.table.decisions={"1:0":{...x.decision,value:chosen,cropConfirmed,corroborated,uncertain:false}};
    x.payload.values[1][0]=chosen;
    const {$}=await exercise(x,allow,first+" / "+second);
    if (!allow) {
      assert.match($("notice").textContent,/spelling/);
      assert.equal($("grid").tBodies[0].rows[1].cells[1].classList.contains("flag"),true);
    }
  }
});

test("short, punctuated, and interior labels need the same spelling evidence",async()=>{
  for (const [r,c,first,second] of [
    [1,1,"North","South"],[0,1,"US","UK"],[1,0,"Current:","Deferred:"],
    [1,2,"À","A"],[1,0,"Long description ".repeat(6)+"East","Long description ".repeat(6)+"West"]
  ]) {
    const x=sample("137","137",137);
    x.table.cells[r][c]=first;
    x.table.checks[r][c]=second;
    x.table.decisions={[r+":"+c]:{...x.decision,value:first,uncertain:false,corroborated:false}};
    x.payload.values[r][c]=first;
    const {$}=await exercise(x,false,first);
    assert.match($("notice").textContent,/spelling/);
    assert.equal($("grid").tBodies[0].rows[r].cells[c+1].classList.contains("flag"),true);
  }
  const x=sample("10 CHF","10 CAD",10);
  x.decision.corroborated=false;
  const {$}=await exercise(x,false,"currency conflicts use the figure and unit check");
  assert.match($("notice").textContent,/figure or unit/);
});

test("disputed separators cannot serve as peer evidence for one another",async()=>{
  for (const disputed of [1,2,3]) {
    const x=sample("6,341","6.341",6341);
    x.report.groupedUS.push([1,1]);
    for (let r=2;r<=disputed;r++) {
      const value=x.table.cells[r][1];
      x.table.checks[r][1]=value.replace(",",".");
      x.table.decisions[r+":1"]={...x.decision,value};
    }
    const {$}=await exercise(x,disputed===1,disputed+" disputed readings");
    if (disputed>1) {
      for (let r=1;r<=disputed;r++)
        assert.equal($("grid").tBodies[0].rows[r].cells[2].classList.contains("flag"),true);
    }
  }
});

test("matching OCR can still merge a fraction or include an edge rule",async()=>{
  for (const [raw,allow] of [["12/7",false],["3 2⁄5",false],["| North",false],
      ["Assets |",false],["10/25/2026",true],["Units / case",true],["A | B",true]]) {
    const cells=[["Item","Units"],[raw,"3"]];
    const table={cells,checks:structuredClone(cells),decisions:{},checkStatus:"complete"};
    const values=[cells[0],[raw,3]];
    const payload={values,percent:values.map(row=>row.map(()=>false)),
      reports:[{exact:0,rounded:0,different:0,issues:[]}]};
    const {$}=await exercise({table,payload},allow,raw);
    if (!allow) assert.match($("confidence").textContent,/fraction|border/);
  }
});

test("priority keeps numerical and sign conflicts in review without promoting noisy text",async()=>{
  for (const [other,priority] of [
    ["43",true],["-34",true],["(34)",true],["34%",true],["3.4",true],["ja",false]
  ]) {
    const x=sample("34",other,34);
    const {$}=await exercise(x,false,other);
    const cell=$("grid").tBodies[0].rows[1].cells[2];
    assert.ok(cell.classList.contains("flag"),other);
    assert.equal(cell.classList.contains("critical"),priority,other);
  }
  for (const change of [
    x=>{x.decision.reviewConflict=true;},
    x=>{x.report.scaleRisk=[[1,1]];},
    x=>{x.report.issues=[[1,1]]; x.report.different=1;}
  ]) {
    const x=sample("34","ja",34);
    change(x);
    const {$}=await exercise(x,false,change);
    const cell=$("grid").tBodies[0].rows[1].cells[2];
    assert.ok(cell.classList.contains("flag") && cell.classList.contains("critical"),String(change));
  }
});

test("the summary prioritizes figures over spelling and keeps layout warnings first",async()=>{
  for (const [a,b] of [["34","43"],["34 CHF","34 CAD"],["34","34%"]]) {
    const x=sample(a,b,34);
    x.table.checks[1][0]="Net incame";
    x.table.decisions["1:0"]={...x.decision,value:"Net income",corroborated:false};
    for (const layoutWarning of [false,true]) {
      const current=structuredClone(x);
      current.table.layoutWarning=layoutWarning;
      const {$}=await exercise(current,false,b);
      const message=layoutWarning ? /layout/ : /figure or unit marked in red/;
      assert.match($("confidence").textContent,message);
      assert.match($("notice").textContent,message);
    }
  }
});

test("an unconfirmed number supplied only by a crop is a priority",async()=>{
  for (const [second,evidence,priority,allow=false] of [
    ["17",{},true],["-17",{},true],["ia",{},false],
    ["17",{cropConfirmed:true},false,true],["17",{cropRepeat:"17"},false]
  ]) {
    const x=sample("",second,Number(second)||second);
    Object.assign(x.decision,{value:second,corroborated:false},evidence);
    const {$}=await exercise(x,allow,JSON.stringify([second,evidence]));
    const cell=$("grid").tBodies[0].rows[1].cells[2];
    assert.equal(cell.classList.contains("critical"),priority,second);
  }
});

test("prior conflicting digits stay red even when later crops agree inside a rule",async()=>{
  for (const second of ["| 94","94 |","| 94 |"]) {
    const x=sample("94",second,94);
    Object.assign(x.decision,{cropConfirmed:true,cropRepeat:"94",crossCheck:"94",
      reviewConflict:true,uncertain:false});
    const {$}=await exercise(x,false,second);
    const cell=$("grid").tBodies[0].rows[1].cells[2];
    assert.ok(cell.classList.contains("critical") && cell.classList.contains("flag"));
    assert.equal($("reviewChoices").hidden,false);
  }
});

test("noisy crops cannot suppress missing markers, units, conflicting amounts or stale support",async()=>{
  const noisy=other=>{
    const x=sample("34",other,34);
    x.decision.cropConfirmed=true;
    return x;
  };
  async function marked(x,reason){
    const {$}=await exercise(x,false,reason);
    assert.ok($("grid").tBodies[0].rows[1].cells[2].classList.contains("flag"),String(reason));
  }
  for(const other of ["ua","na","nil","N/A","na?","null","missing","kg","USD","bps","S","x","34%","-34","34.0","34O","(34)","3?"])
    await marked(noisy(other),other);
  for (const change of [
    x=>{x.decision.corroborated=false;},x=>{x.decision.cropConfirmed=false;},
    x=>{x.decision.crossCheck="31";},x=>{x.decision.contested=true;},
    x=>{x.decision.reviewConflict=true;},x=>{x.decision.previousCheck="31";},
    x=>{x.decision.targetedRetry=true;},x=>{x.decision.signRetry=true;},
    x=>{x.table.cells[1][0]="Invoice number";},x=>{x.table.layoutWarning=true;},
    x=>{x.table.recovered=true;},x=>{x.table.estimated=true;},
    x=>{x.payload.values[1][1]=-34;},x=>{x.payload.percent[1][1]=true;},
    x=>{x.report.scaleRisk=[[1,1]];},x=>{x.report.different=1;},
    x=>{x.table.checkStatus="partial";x.table.checks[1][2]=null;},
    x=>{x.table.checks[1][0]="Costs";x.table.checks[0][1]="2014";x.table.checks[1][2]="816";}
  ]) {
    const x=noisy("ua");
    change(x);
    await marked(x,change);
  }
});
