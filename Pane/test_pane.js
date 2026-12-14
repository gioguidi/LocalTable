// Run node --test Pane/test_pane.js. All clipboard, Excel, DOM and HTTP inputs
// are synthetic. Use the shipped modules and exercise the actual pane handlers.
// The public-fixture benchmark can reuse the mock without registering tests.
const test = typeof module !== "undefined" && require.main===module ? require("node:test").test : ()=>{};
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const vm = require("node:vm");

const load = file => readFileSync(join(__dirname, "public", file),"utf8");
const moduleFor = file => import("data:text/javascript;base64,"+Buffer.from(load(file)).toString("base64"));
const policy = moduleFor("policy.js"), validation = moduleFor("validation.js");
const code = load("pane.js").replace(/^import .*$/gm,"").replace('await import("/excel.js");',"");
const settle = () => new Promise(resolve=>setImmediate(resolve));
function deferred() {
  let resolve;
  const promise = new Promise(done=>{ resolve=done; });
  return {promise,resolve};
}

const bounds = () => ({left:0,top:0,right:100,bottom:40,width:100,height:40});
function element() {
  const classes=new Set();
  return {
    children:[], dataset:{}, style:{}, value:"", checked:false,
    parentElement:{scrollTo(){},getBoundingClientRect:bounds}, getBoundingClientRect:bounds,
    get rows() { return this.children; },
    get cells() { return this.children; },
    get firstChild() { return this.children[0]; },
    classList:{
      add:(...names)=>names.forEach(name=>classes.add(name)),
      remove:(...names)=>names.forEach(name=>classes.delete(name)),
      contains:name=>classes.has(name),
      toggle:(name,toggle)=>toggle ? classes.add(name) : classes.delete(name)
    },
    appendChild(node) { node.parentElement=this; this.children.push(node); return node; },
    replaceChildren(...nodes) {
      this.children=nodes;
      this.textContent=nodes.map(n=>n.textContent).join(" ");
    },
    setAttribute(name,val) { this[name]=val; },
    removeAttribute(name) { delete this[name]; },
    addEventListener(name,fn) { this["on"+name]=fn; },
    querySelector(selector) { return selector==="span" ? element() : null; },
    createTHead() { return element(); },
    createTBody() { this.tBodies=[element()]; return this.tBodies[0]; },
    insertRow() { return this.appendChild(element()); },
    insertCell() { return this.appendChild(element()); }
  };
}

const grid = (value="100") => ({source:"tsv",cells:[["Item","Amount"],["Sales",value]]});
const clean = {exact:0,rounded:0,different:0,issues:[]};
async function pane(convertBody) {
  const nodes = new Map([...load("taskpane.html").matchAll(/ id="([^"]+)"/g)].map(m=>[m[1],element()]));
  const $ = id=>nodes.get(id);
  $("format").value="automatic";
  $("highlight").checked=true;
  const document = Object.assign(element(),{
    getElementById:$, createElement:element, createTextNode:textContent=>({textContent}),
    querySelector:()=>element()
  });
  const calls=[], writes=[], timers=new Map();
  const state = {scan:{tables:[grid()]}, reports:[clean]};
  const anchor = {address:"Demo!D4",sheetId:"sheet-id"};
  const excel = {
    ready:async()=>true, canUndo:()=>false, capture:async()=>anchor, destination:async()=>anchor.address,
    watch:async(update,changed)=>{ state.update=update; state.changed=changed; update(anchor.address); },
    insert:async(data,address)=>{ writes.push(data); return address; }
  };
  async function fetch(route,args) {
    const {body}=args;
    calls.push({route,body});
    let result;
    if (route==="/api/convert") {
      const request=JSON.parse(body);
      state.request=request;
      if (convertBody) {
        result=convertBody(body);
      } else {
        const reports=state.reports.slice(0,request.blockHeights?.length || 1);
        result={values:request.cells,percent:request.cells.map(r=>r.map(()=>false)),reports};
      }
      state.payload=result;
      const hold=state.holdConvert;
      if (hold) await hold;
    } else if (route==="/api/paste" && state.pasteError) result=state.pasteError;
    else {
      result=structuredClone(state.scan);
      if (state.holdScan) await state.holdScan;
    }
    return {ok:true,status:200,json:async()=>result};
  }
  const {assessment:scanAssessment,sourceName,Corrections,decorate,material} = await policy;
  const context = {scanAssessment,sourceName,Corrections,decorate,material,...await validation,
    location:{pathname:"/test/taskpane.html",search:"?source=clipboard"},fetch,document,
    window:{LTExcel:excel},innerHeight:760,AbortController,TextEncoder,btoa,
    Option:function(textContent,value){this.textContent=textContent;this.value=value;},
    requestAnimationFrame:fn=>fn(),
    setTimeout:fn=>{timers.set(fn,fn);return fn;},clearTimeout:id=>timers.delete(id)
  };
  vm.runInNewContext(code,context);
  await settle();
  async function flush() {
    await settle();
    for (const timer of [...timers.values()]) {
      timers.delete(timer);
      await timer();
    }
    await settle();
  }
  function paste(files,html="",text="") {
    document.onpaste({target:{},preventDefault(){},
      clipboardData:{files,getData:key=>key==="text/html" ? html : text}});
  }
  function toggle(id,checked=true) { $(id).checked=checked; $(id).onchange(); }
  return {$,state,excel,writes,calls,flush,paste,toggle,anchor};
}

test("legacy ribbon opens idle and a delayed anchor cannot replace the clicked clipboard",async()=>{
  const {$,state,excel,anchor,writes,calls,toggle,flush}=await pane();
  assert.equal(calls.length,0);
  const hold=deferred();
  excel.capture=()=>hold.promise;
  toggle("autoInsert");
  $("paste").onclick();
  assert.deepEqual(calls.map(c=>c.route),["/api/clipboard"]);
  state.scan={tables:[grid("999")]};
  hold.resolve(anchor);
  await flush();
  assert.equal(writes[0].values[1][1],"100");
});

test("rapid selection changes and cancellation block the old scan",async()=>{
  const {$,state,writes,toggle,flush}=await pane();
  toggle("autoInsert");
  const hold=deferred();
  state.holdScan=hold.promise;
  $("paste").onclick();
  state.changed();
  state.changed();
  hold.resolve();
  await flush();
  assert.equal(writes.length,0);
  assert.match($("notice").textContent,/selection changed/i);
  const second=deferred();
  state.holdScan=second.promise;
  $("paste").onclick();
  $("cancel").onclick();
  second.resolve();
  await flush();
  assert.equal(writes.length,0);
  assert.equal($("paste").disabled,false);
});

test("paste captures HTML and TSV now and only uses an explicitly permitted image fallback",async()=>{
  const {state,paste,calls,flush}=await pane();
  const file={type:"image/png"};
  const html="<table><tr><td>€ Id</td><td>23</td></tr></table>";
  const text="Name\tValue\n€ Id\t23";
  paste([file],html,text);
  await flush();
  assert.equal(calls[0].route,"/api/paste");
  const snapshot=JSON.parse(calls[0].body);
  assert.equal(Buffer.from(snapshot.clipboardHTML,"base64").toString(),html);
  assert.equal(snapshot.clipboardTSV,text);
  assert.equal(calls[1].route,"/api/convert");
  state.pasteError={error:"Clipboard unstable"};
  paste([file],html,text);
  await flush();
  assert.equal(calls.at(-1).route,"/api/paste");
  state.pasteError.allowImageFallback=true;
  paste([file],html,text);
  await flush();
  assert.deepEqual(calls.at(-2),{route:"/api/read",body:file});
  const pdf={type:"application/pdf"};
  paste([pdf]);
  await flush();
  assert.equal(calls.at(-2).body,pdf);
  const n=calls.length;
  paste([file,file]);
  paste([],"","ordinary text");
  await flush();
  assert.equal(calls.length,n);
  assert.ok(!calls.some(c=>c.route==="/api/clipboard"));
});

test("a hidden stacked warning stays visible and needs a confirmation for the same selection",async()=>{
  const {$,state,writes,calls,toggle,flush}=await pane();
  state.scan={tables:[{...grid(),redacted:["1:1"]},grid("1,200")]};
  state.reports=[clean,{...clean,ambiguous:[[1,1]]}];
  $("paste").onclick();
  await flush();
  toggle("stack");
  await flush();
  const body=JSON.parse(calls.at(-1).body);
  assert.deepEqual(body.redacted,[["1:1"],[]]);
  assert.equal(body.cells[1][1],"");
  assert.equal($("confidence").dataset.level,"review");
  assert.match($("stackWarnings").children[0].textContent,/Table 2.*[Aa]mbiguous/);
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.equal($("tablePicker").value,"1");
  assert.equal($("insert").textContent,"Insert anyway");
  state.changed();
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,0);
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,1);
  assert.equal(writes[0].values.length,5);
});

test("all numeric warning categories pause Auto-insert on a hidden block",async()=>{
  for (const key of ["ambiguous","mixedPercent","unconverted","mixedCurrency","scaleRisk"]) {
    const {$,state,writes,toggle,flush}=await pane();
    state.scan={tables:[grid(),grid()]};
    state.reports=[clean,{...clean,[key]:[[1,1]]}];
    toggle("autoInsert");
    $("paste").onclick();
    await flush();
    assert.equal(writes.length,0,key);
    assert.match($("notice").textContent,/Auto-insert skipped.*Table 2/);
    $("stackWarnings").children[0].onclick();
    assert.match($("totals").textContent,/B2/);
  }
});

test("corroboration never hides a disputed amount in the second table",async()=>{
  const {$,state,writes,toggle,flush}=await pane();
  state.scan={tables:[grid(),{
    cells:grid("1,200 USD").cells,checks:grid("1,900 USD").cells,checkStatus:"complete",
    decisions:{"1:1":{value:"1,200 USD",uncertain:false,corroborated:true,reason:"Retried",passes:2}}
  }]};
  state.reports=[clean,clean];
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.match($("notice").textContent,/Auto-insert skipped.*Table 2/);
  assert.equal($("confidence").dataset.level,"review");
  $("stackWarnings").children[0].onclick();
  assert.match($("summary").textContent,/1 uncertain/);
});

test("an enlarged crop cannot erase an earlier separator dispute or authorize insertion",async()=>{
  const {$,state,writes,toggle,flush}=await pane();
  state.scan={tables:[{
    cells:grid("$ 1,200").cells,checks:grid("$1,200").cells,checkStatus:"complete",
    decisions:{"1:1":{value:"$1,200",previousCheck:"$1.200",separatorRetry:true,
      uncertain:false,corroborated:true,reason:"Enlarged crop.",passes:3}}
  }]};
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.equal($("confidence").dataset.level,"review");
  assert.match($("summary").textContent,/1 uncertain/);
  assert.match($("notice").textContent,/Auto-insert skipped.*reread/);
  $("reviewChoices").onclick();
  assert.match($("decisionReason").textContent,/Earlier crop reading was “\$1\.200”/);
  $("useTesseract").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.equal($("confidence").dataset.level,"ready");
});

test("an integrity warning pauses automatic image writes and disappears on the next healthy scan",async()=>{
  const {$,state,writes,toggle,flush}=await pane();
  const cells=grid().cells;
  state.scan={thirdReaderWarning:"Reader verification failed. Run localtable check.",
    tables:[{cells,checks:structuredClone(cells),checkStatus:"complete"}]};
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.equal($("confidence").dataset.level,"review");
  assert.match($("checked").textContent,/localtable check/);
  assert.equal($("checked").hidden,false);
  delete state.scan.thirdReaderWarning;
  $("paste").onclick();
  await flush();
  assert.equal(writes.length,1);
  assert.doesNotMatch($("checked").textContent,/localtable check/);
});

test("changing PDF tables uses the corresponding page or hides the original",async()=>{
  const {$,state,flush}=await pane();
  const image="data:image/png;base64,";
  state.scan={tables:[2,4,6].map(page=>({...grid(),page,source:"pdf"})),
    preview:image+"AA==",pagePreviews:{"4":image+"AQ=="}};
  $("paste").onclick();
  await flush();
  const pick=i=>$("tablePicker").onchange({target:{value:String(i)}});
  assert.equal($("picture").src,state.scan.preview);
  pick(1);
  assert.equal($("picture").src,state.scan.pagePreviews["4"]);
  assert.match($("originalLabel").textContent,/Page 4/);
  pick(2);
  assert.equal($("picture").src,undefined);
  assert.equal($("toggle").hidden,true);
  assert.match($("missingPage").textContent,/page 6/);
  await flush();
});

test("a late result for an old locale cannot erase a newer warning",async()=>{
  const {$,state,flush}=await pane();
  $("paste").onclick();
  await settle();
  const hold=deferred();
  state.holdConvert=hold.promise;
  const old=flush();
  await settle();
  state.holdConvert=null;
  state.reports=[{...clean,unconverted:[[1,1]]}];
  $("format").value="italian";
  $("format").onchange();
  await flush();
  hold.resolve();
  await old;
  assert.match($("totals").textContent,/Kept as text.*B2/);
  assert.equal($("confidence").dataset.level,"review");
});

test("a number format can be chosen before reading and applies to all tables",async()=>{
  const {$,state,writes,calls,toggle,flush}=await pane();
  assert.equal($("numberSettings").hidden,false);
  assert.equal($("format").value,"automatic");
  $("format").value="us";
  $("format").onchange();
  assert.equal(calls.length,0);
  assert.equal($("numberNote").hidden,false);
  state.scan={tables:[grid("1,200"),grid("2,500")]};
  state.reports=[clean,clean];
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  assert.equal(state.request.numbers,"us");
  assert.deepEqual(state.request.blockHeights,[2,2]);
  assert.equal(writes.length,1);
});

test("changing Numbers rechecks the stack without silently inserting it",async()=>{
  const {$,state,writes,toggle,flush}=await pane();
  state.scan={tables:[grid(),grid("1,234")]};
  state.reports=[clean,{...clean,ambiguous:[[1,1]]}];
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  assert.equal($("format").value,"automatic");
  assert.match($("stackWarnings").children[0].textContent,/US or Italian/);
  state.reports=[clean,clean];
  $("format").value="us";
  $("format").onchange();
  await flush();
  assert.equal(state.request.numbers,"us");
  assert.equal(writes.length,0);
  assert.equal($("confidence").dataset.level,"ready");
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,1);
});

test("scale and currency warnings survive manual number selection and edits reset consent",async()=>{
  const {$,state,writes,toggle,flush}=await pane();
  state.reports=[{...clean,scaleRisk:[[1,1]],mixedCurrency:[[1,1]]}];
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.match($("confidence").textContent,/1,000×.*currency/);
  assert.match($("totals").textContent,/1,000×.*B2.*currency.*B2/);
  $("format").value="us";
  $("format").onchange();
  await flush();
  assert.equal($("confidence").dataset.level,"review");
  $("insert").onclick();
  await flush();
  assert.equal($("insert").textContent,"Insert anyway");
  const input=$("grid").tBodies[0].children[1].children[2].children[0];
  input.value="1,200";
  input.oninput();
  await flush();
  assert.equal($("insert").textContent,"Insert table");
  assert.equal(state.request.cells[1][1],"1,200");
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,0);
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,1);
  assert.match($("notice").textContent,/1,000×.*currency/);
});

test("a partially repaired layout requires manual review even when values agree",async()=>{
  const {$,state,writes,toggle,flush}=await pane();
  const cells=grid().cells;
  state.scan={tables:[{cells,checks:cells,checkStatus:"complete",estimated:true,recovered:true,layoutWarning:true}]};
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.equal($("confidence").dataset.level,"review");
  assert.match($("checked").textContent,/row and column/);
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.equal($("insert").textContent,"Insert anyway");
});

test("matching Tesseract passes still require a deliberate insert without Vision",async()=>{
  const {$,state,writes,toggle,flush}=await pane();
  const cells=grid().cells;
  state.scan={tables:[{cells,checks:cells,checkStatus:"complete",estimated:true,recovered:true,fallback:true}]};
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.match($("checked").textContent,/Only Tesseract/);
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.equal($("insert").textContent,"Insert anyway");
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,1);
});

module.exports={pane};
