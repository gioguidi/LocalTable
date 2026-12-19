const {test} = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const load = file => readFileSync(join(__dirname,"public",file),"utf8");
const dataURL = source => "data:text/javascript;base64,"+Buffer.from(source).toString("base64");
const source = load("validation.js").replace('"/policy.js"',JSON.stringify(dataURL(load("policy.js"))));
const validation = import(dataURL(source));
const exact = {exact:1,rounded:0,different:0,issues:[]};
const failed = {exact:0,rounded:0,different:1,issues:[[3,1]]};

test("each warning category and cell position binds manual confirmation to the current findings",async()=>{
  const {applyReports,warningKey,numericWarnings}=await validation;
  assert.deepEqual(numericWarnings,
    ["issues","caution","ambiguous","unconverted","mixedPercent","mixedCurrency","scaleRisk","groupingReview"]);
  const keys=new Set();
  for (const kind of numericWarnings) {
    const draft={cells:[["A","B"],["3","4"]],edited:new Set()};
    const apply=c=>{
      const report={...exact,[kind]:[[1,c]]};
      draft.scanReport=report;
      return applyReports([draft],{reports:[report]});
    };
    assert.equal(apply(0),true,kind);
    assert.equal(apply(0),false,kind);
    keys.add(warningKey(draft.arithmetic));
    assert.equal(apply(1),true,kind);
    keys.add(warningKey(draft.arithmetic));
  }
  assert.equal(keys.size,2*numericWarnings.length);
});

test("a late numeric warning stops the first click and clears after correction",async()=>{
  const {applyReports} = await validation;
  const draft = {arithmetic:exact,scanReport:exact,edited:new Set()};
  assert.equal(applyReports([draft],{reports:[failed]}),true);
  assert.equal(draft.arithmetic.different,1);
  assert.equal(applyReports([draft],{reports:[failed]}),false);
  assert.equal(applyReports([draft],{reports:[exact]}),false);
  assert.equal(draft.arithmetic.different,0);
});

test("saved spelling cannot hide failed totals or independent crop warnings",async()=>{
  const {applyReports} = await validation;
  const draft = {scanReport:{...failed,caution:[[1,1],[2,1]]},reused:new Set(["1:0"]),edited:new Set()};
  applyReports([draft],{reports:[exact]});
  assert.deepEqual(draft.arithmetic.issues,[[3,1]]);
  assert.deepEqual(draft.arithmetic.caution,[[1,1],[2,1]]);
  draft.edited.add("2:1");
  applyReports([draft],{reports:[exact]});
  assert.deepEqual(draft.arithmetic.caution,[[1,1]]);
});

test("grouping and balance evidence must point inside their own table",async()=>{
  const {applyReports}=await validation;
  const draft={cells:[["Item","Amount"]],edited:new Set()};
  for (const field of ["groupedUS","balanced"])
    for (const bad of [true,[[1,0]],[[0,2]],[[0,-1]],[[0,1,2]],[[0,"1"]]])
      assert.throws(()=>applyReports([draft],{reports:[{...exact,[field]:bad}]}));
});

test("repeated or masked coordinates do not earn confidence in the worksheet payload",async()=>{
  const {applyReports}=await validation;
  const draft={cells:[["A","3"],["B","7"],["Total","10"]],masks:new Set(),edited:new Set()};
  const apply=extra=>applyReports([draft],{reports:[{...exact,...extra}]});
  const balanced=[[0,1],[1,1],[2,1]];
  assert.equal(apply({balanced}),false);
  for (const extra of [{balanced,exact:0,rounded:1},{balanced:[[0,1],[2,1]]},
       {balanced:[[0,1],[0,1],[2,1]]},{groupedUS:[[1,1],[1,1]]}])
    assert.throws(()=>apply(extra),/verify/);
  draft.masks.add("1:1");
  assert.throws(()=>apply({balanced}),/verify/);
  assert.throws(()=>apply({groupedUS:[[1,1]]}),/verify/);
});

test("each block needs its own result before Auto-insert",async()=>{
  const {applyReports,validationWarning} = await validation;
  const drafts = [{checking:true},{checking:true}];
  assert.match(validationWarning(drafts[0]),/Checking/);
  assert.throws(()=>applyReports(drafts,{reports:[exact]}));
  assert.throws(()=>applyReports(drafts,{reports:[exact,{}]}));
  assert.equal(drafts[0].checking,true);
  assert.equal(applyReports(drafts,{reports:[exact,{...exact,ambiguous:[[1,1]]}]}),true);
  assert.equal(validationWarning(drafts[0]),"");
  assert.match(validationWarning(drafts[1]),/Ambiguous/);
});

test("new warning kinds, positions and invalid coordinates invalidate prior review",async()=>{
  const {applyReports,validationWarning}=await validation;
  const draft={cells:[["A","B"],["10%","20"]],edited:new Set()};
  const apply=extra=>applyReports([draft],{reports:[{...exact,...extra}]});
  assert.equal(apply({mixedPercent:[[1,1]]}),true);
  assert.match(validationWarning(draft),/percentage/);
  assert.equal(apply({mixedPercent:[[1,1]]}),false);
  assert.equal(apply({mixedPercent:[[1,0]]}),true);
  assert.equal(apply({unconverted:[[1,0]]}),true);
  assert.match(validationWarning(draft),/inserted as text/);
  for (const bad of [null,[0,1],[[1,2]],[[-1,1]],[[0,"1"]],[[1,0,1]]])
    assert.throws(()=>apply({unconverted:bad}),/verify/);
  assert.equal(apply({}),false);
  assert.equal(validationWarning(draft),"");
});

test("currency and scale findings are bound to cell positions and survive concurrent checks",async()=>{
  const {applyReports,validationWarning}=await validation;
  const draft={cells:[["Q1","Q2"],["€100","$1,234"]],edited:new Set()};
  const apply=extra=>applyReports([draft],{reports:[{...exact,...extra}]});
  const currency={mixedCurrency:[[1,0],[1,1]]};
  assert.equal(apply(currency),true);
  assert.match(validationWarning(draft),/currency/);
  assert.equal(apply({...currency,scaleRisk:[[1,1]]}),true);
  assert.match(validationWarning(draft),/1,000×.*currency/);
  assert.equal(apply({...currency,scaleRisk:[[1,1]]}),false);
  draft.edited.add("1:0");
  assert.equal(apply({scaleRisk:[[1,0]]}),true);
  assert.match(validationWarning(draft),/1,000×/);
  for (const key of ["mixedCurrency","scaleRisk","groupingReview"])
    assert.throws(()=>apply({[key]:[[0,5]]}),/verify/);
  assert.equal(apply({scaleRisk:[],mixedCurrency:[]}),false);
  assert.equal(validationWarning(draft),"");
});
