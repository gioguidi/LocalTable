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
  const state = {scan:{tables:[grid()]}, reports:[clean], signals:[], timers, intervals:new Set(), now:0};
  const anchor = {address:"Demo!D4",sheetId:"sheet-id"};
  const excel = {
    ready:async()=>true, canUndo:()=>false, capture:async()=>anchor, destination:async()=>anchor.address,
    watch:async(update,changed)=>{ state.update=update; state.changed=changed; update(anchor.address); },
    insert:async(data,address)=>{ writes.push(data); return address; }
  };
  async function fetch(route,args) {
    const {body}=args;
    calls.push({route,body});
    state.signals.push(args.signal);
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
    performance:{now:()=>state.now},
    setInterval:fn=>{state.intervals.add(fn);return fn;},clearInterval:id=>state.intervals.delete(id),
    requestAnimationFrame:fn=>fn(),
    setTimeout:(fn,delay)=>{timers.set(fn,delay);return fn;},clearTimeout:id=>timers.delete(id)
  };
  vm.runInNewContext(code,context);
  await settle();
  async function flush() {
    await settle();
    for (const timer of [...timers.keys()]) {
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

test("scan progress reports elapsed time, cancels cleanly, and restarts at zero",async()=>{
  const {$,state,flush}=await pane();
  const hold=deferred();
  state.holdScan=hold.promise;
  assert.equal($("loading").hidden,true);
  assert.equal(state.intervals.size,0);
  $("paste").onclick();
  assert.equal($("loading").hidden,false);
  assert.equal($("loadingText").textContent,"Reading table…");
  assert.equal($("cancel").hidden,false);
  assert.equal(state.intervals.size,1);
  state.now=1700;
  for (const tick of state.intervals) tick();
  assert.equal($("elapsed").textContent,"1.7 s");
  $("cancel").onclick();
  assert.equal(state.intervals.size,0);
  assert.equal($("loading").hidden,true);
  $("paste").onclick();
  assert.equal($("elapsed").textContent,"0.0 s");
  hold.resolve();
  await flush();
  assert.equal($("loading").hidden,true);
  assert.equal(state.intervals.size,0);
  assert.equal($("review").hidden,false);
});

test("a failed scan clears the elapsed timer without showing stale progress",async()=>{
  const {$,state,flush}=await pane();
  state.scan={error:"Missing image"};
  $("paste").onclick();
  await flush();
  assert.equal($("loading").hidden,true);
  assert.equal(state.intervals.size,0);
  assert.match($("notice").textContent,/Missing image/);
});

test("recognition times out at five seconds and a late reply cannot replace a newer import",async()=>{
  const {$,state,writes,calls,toggle,flush}=await pane();
  const hold=deferred();
  state.holdScan=hold.promise;
  toggle("autoInsert");
  $("paste").onclick();
  assert.deepEqual(calls.map(c=>c.route),["/api/clipboard"]);
  assert.deepEqual([...state.timers.values()],[5000]);
  await flush();
  assert.ok(state.signals[0].aborted);
  assert.equal(state.intervals.size,0);
  assert.equal($("loading").hidden,true);
  assert.match($("notice").textContent,/5-second limit/);
  assert.equal($("paste").disabled,false);
  assert.equal(writes.length,0);
  state.holdScan=null;
  state.scan={tables:[grid("321")]};
  $("paste").onclick();
  await flush();
  hold.resolve();
  await flush();
  assert.equal(writes.length,1);
  assert.equal(writes[0].values[1][1],"321");
  assert.equal(state.timers.size,0);
});

test("a paste and its image fallback share the same timeout and cancellation releases it",async()=>{
  const {$,state,paste,calls,writes,flush}=await pane();
  const hold=deferred();
  state.holdScan=hold.promise;
  state.pasteError={error:"Use pixels",allowImageFallback:true};
  paste([{type:"image/png"}],"","Name\tCost");
  const initial=[...state.timers.keys()];
  assert.equal(initial.length,1);
  await settle();
  assert.deepEqual(calls.map(c=>c.route),["/api/paste","/api/read"]);
  assert.deepEqual([...state.timers.keys()],initial);
  assert.equal(state.signals[0],state.signals[1]);
  $("cancel").onclick();
  await settle();
  assert.equal(state.timers.size,0);
  assert.ok(state.signals[1].aborted);
  hold.resolve();
  await flush();
  assert.equal(writes.length,0);
  assert.equal($("notice").textContent,"");
});

test("the recognition timer ends before a delayed Excel selection, conversion, or write",async()=>{
  const {$,state,excel,anchor,toggle,flush}=await pane();
  const capture=deferred(), conversion=deferred(), insertion=deferred();
  let started=false;
  excel.capture=()=>capture.promise;
  excel.insert=async()=>{started=true;await insertion.promise;return anchor.address;};
  state.holdConvert=conversion.promise;
  toggle("autoInsert");
  $("paste").onclick();
  await settle();
  assert.equal(state.timers.size,0);
  assert.equal($("loadingText").textContent,"Checking destination…");
  capture.resolve(anchor);
  await settle();
  assert.equal($("loadingText").textContent,"Checking numbers…");
  assert.equal($("cancel").hidden,false);
  assert.equal(state.timers.size,0);
  assert.notEqual(state.signals[0],state.signals[1]);
  conversion.resolve();
  await settle();
  assert.ok(started);
  assert.equal($("loading").hidden,false);
  assert.equal($("loadingText").textContent,"Inserting into Excel…");
  assert.equal($("cancel").hidden,true);
  assert.equal(state.timers.size,0);
  assert.equal(state.signals[1].aborted,false);
  insertion.resolve();
  await flush();
  assert.equal(state.intervals.size,0);
  assert.equal($("loading").hidden,true);
  assert.equal($("paste").disabled,false);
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
  assert.match($("checked").textContent,/Tesseract read the table without Apple Vision/);
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.equal($("insert").textContent,"Insert anyway");
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,1);
});

test("TSV, HTML and matching image readers pause on a detached accounting sign",async()=>{
  for (const source of ["tsv","html","image"]) {
    const {$,state,writes,toggle,paste,flush}=await pane();
    const cells=source==="image"
      ? [["Item","","Amount"],["Revenue","$","900.00"],["Returns","−","125.00"]]
      : [["Item",source==="tsv"?"":"Amount",source==="tsv"?"Amount":"",""],
         ["Revenue","$","900.00",""],["Returns","(","125.00",")"]];
    const table=source==="image" ? {cells,checks:structuredClone(cells),checkStatus:"complete"} : {cells,source};
    state.scan={tables:[table]};
    toggle("autoInsert");
    if (source==="tsv") paste([],"",cells.map(row=>row.join("\t")).join("\n"));
    else if (source==="html") paste([],"<table><tr><th>Item</th><th colspan='3'>Amount</th></tr>"+
      "<tr><td>Revenue</td><td>$</td><td>900.00</td><td></td></tr>"+
      "<tr><td>Returns</td><td>(</td><td>125.00</td><td>)</td></tr></table>");
    else $("paste").onclick();
    await flush();
    assert.equal(writes.length,0,source);
    assert.match($("notice").textContent,/Auto-insert skipped.*Row 3.*accounting sign/);
    assert.equal($("confidence").dataset.level,"review");
    assert.deepEqual(state.request.cells,cells);
  }
});

test("a separate minus read as a possible border still pauses automatic writes",async()=>{
  for (const [vision,second] of [["−",""],["","−"]]) {
    const {$,state,writes,toggle,flush}=await pane();
    const rows=mark=>[["Line","","Amount"],["Sales","$","900"],["Returns",mark,"125"]];
    state.scan={tables:[{cells:rows(vision),checks:rows(second),checkStatus:"complete",
      decisions:{"2:1":{value:"",uncertain:true,reason:"Possible border",passes:1}}}]};
    toggle("autoInsert");
    $("paste").onclick();
    await flush();
    assert.equal(writes.length,0);
    assert.match($("notice").textContent,/Auto-insert skipped.*Row 3.*accounting sign/);
  }
});

test("a split sign in a second table blocks stacking while year-column placeholders do not",async()=>{
  const {$,state,writes,toggle,flush}=await pane();
  const years={source:"tsv",cells:[["Line","2024","2023"],["Expense","-","125.00"]]};
  const signs={source:"html",cells:[["Line","Sign","Amount"],["Returns","-","125.00"]]};
  state.scan={tables:[years,signs]};
  state.reports=[clean,clean];
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.match($("notice").textContent,/Auto-insert skipped.*Table 2.*accounting sign/);
  state.scan={tables:[years]};
  $("paste").onclick();
  await flush();
  assert.equal(writes.length,1);
  assert.deepEqual(writes[0].values,years.cells);
});

module.exports={pane};
