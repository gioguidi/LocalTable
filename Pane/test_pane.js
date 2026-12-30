// Run node --test Pane/test_pane.js. All clipboard, Excel, DOM and HTTP inputs
// are synthetic. Use the shipped modules and exercise the actual pane handlers.
// The public-fixture benchmark can reuse the mock without registering tests.
const test = typeof module !== "undefined" && require.main===module ? require("node:test").test : ()=>{};
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const vm = require("node:vm");

const load = file => readFileSync(join(__dirname, "public", file),"utf8");
const dataURL = text => "data:text/javascript;base64,"+Buffer.from(text).toString("base64");
const moduleFor = file => import(dataURL(load(file)));
const policy = moduleFor("policy.js");
const validationSource = load("validation.js").replace('"/policy.js"',JSON.stringify(dataURL(load("policy.js"))));
const validation = import(dataURL(validationSource));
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
    createTHead() { return this.tHead=element(); },
    createTBody() { this.tBodies=[element()]; return this.tBodies[0]; },
    insertRow() { return this.appendChild(element()); },
    insertCell() { return this.appendChild(element()); }
  };
}

const grid = (value="100") => ({source:"tsv",cells:[["Item","Amount"],["Sales",value]]});
const clean = {exact:0,rounded:0,different:0,issues:[]};
async function pane(convertBody, host) {
  const nodes = new Map([...load("taskpane.html").matchAll(/ id="([^"]+)"/g)].map(m=>[m[1],element()]));
  const $ = id=>nodes.get(id);
  $("format").value="automatic";
  $("highlight").checked=true;
  const document = Object.assign(element(),{
    getElementById:$, createElement:element, createTextNode:textContent=>({textContent}),
    body:element(),
    querySelector:()=>element()
  });
  const calls=[], writes=[], timers=new Map();
  const state = {scan:{tables:[grid()]}, reports:[clean], signals:[], timers, intervals:new Set(), now:0};
  const anchor = {address:"Demo!D4",sheetId:"sheet-id"};
  const excel = host || {
    ready:async()=>true, canUndo:()=>false, capture:async()=>anchor, destination:async()=>anchor.address,
    watch:async(update,changed)=>{ state.update=update; state.changed=changed; update(anchor.address); },
    insert:async(data,address)=>{ writes.push(data); return address; }
  };
  async function fetch(route,args) {
    const {body}=args;
    calls.push({route,body});
    state.signals.push(args.signal);
    if (route===state.busyRoute) return {ok:false,status:503};
    let result;
    if (route==="/api/pdf") result={pageCount:state.pageCount || 1,maxPages:20};
    else if (route==="/api/page") {
      const page=Number(args.headers["X-LocalTable-Page"]);
      result=structuredClone(state.pages?.[page] || {page,pageCount:state.pageCount || 1,tables:[{...grid(),page,source:"pdf"}]});
      if (state.holdPage===page) await state.pageWait;
    } else if (route==="/api/convert") {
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
  const {assessment:scanAssessment,...decisions} = await policy;
  const context = {...await moduleFor("document.js"),scanAssessment,...decisions,...await validation,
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
  return {$,state,excel,writes,calls,flush,paste,toggle,anchor,document};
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

test("recognition times out at eight seconds and a late reply cannot replace a newer import",async()=>{
  const {$,state,writes,calls,toggle,flush}=await pane();
  const hold=deferred();
  state.holdScan=hold.promise;
  toggle("autoInsert");
  $("paste").onclick();
  assert.deepEqual(calls.map(c=>c.route),["/api/clipboard"]);
  assert.deepEqual([...state.timers.values()],[8000]);
  await flush();
  assert.ok(state.signals[0].aborted);
  assert.equal(state.intervals.size,0);
  assert.equal($("loading").hidden,true);
  assert.match($("notice").textContent,/8-second limit/);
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

test("a mixed PDF and text paste still requires PDF page selection",async()=>{
  const {$,toggle,state,paste,calls,writes,flush}=await pane();
  toggle("autoInsert");
  state.pageCount=23;
  const file={type:"application/pdf"};
  paste([file],"<table><tr><td>23</td></tr></table>","Item\t23");
  await flush();
  assert.deepEqual(calls.map(c=>c.route),["/api/pdf"]);
  assert.equal(calls[0].body,file);
  assert.equal($("pages").hidden,false);
  assert.equal(writes.length,0);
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
  for (const key of ["ambiguous","mixedPercent","unconverted","mixedCurrency","scaleRisk","groupingReview"]) {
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

function groupingScan() {
  const cells=[["Item","Amount"],["Sales","6,341"],["Cash","8,104"],["Expenses","(2,287)"]];
  const checks=structuredClone(cells);
  checks[1][1]="6.341";
  const decisions={"1:1":{value:"6,341",corroborated:true,uncertain:true,passes:3,reason:"Separator differs."}};
  return {cells,checks,decisions,checkStatus:"complete"};
}
function groupedPayload() {
  const values=[["Item","Amount"],["Sales",6341],["Cash",8104],["Expenses",-2287]];
  return {values,percent:values.map(()=>[false,false]),
    reports:[{...clean,groupedUS:[[1,1],[2,1],[3,1]]}]};
}

test("only confirmed grouping can leave review after conversion, with both readings available",async()=>{
  const {$,state,flush,writes,toggle}=await pane(groupedPayload);
  state.scan={tables:[groupingScan()]};
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  assert.equal(writes.length,1);
  assert.equal(writes[0].values[1][1],6341);
  assert.equal(writes[0].highlights,undefined);
  assert.equal($("confidence").dataset.level,"ready");
  assert.equal($("reviewChoices").hidden,true);
  assert.equal($("resolvedChoices").hidden,false);
  const cell=$("grid").tBodies[0].rows[1].cells[2];
  assert.equal(cell.classList.contains("flag"),false);
  $("resolvedChoices").onclick();
  assert.equal($("visionText").textContent,"6,341");
  assert.equal($("tessText").textContent,"6.341");
  assert.match($("decisionReason").textContent,/thousands separator/);
  $("format").value="italian";
  $("format").onchange();
  await flush();
  assert.equal($("confidence").dataset.level,"review");
  assert.equal(cell.classList.contains("flag"),true);
  assert.equal($("resolvedChoices").hidden,true);
  assert.equal($("visionText").textContent,"6,341");
  assert.equal(writes.length,1);
});

test("a missing check elsewhere blocks insertion without marking a verified amount",async()=>{
  for (const missingPeer of [false,true]) {
    const t=groupingScan();
    t.checkStatus="partial";
    t.checks[2][missingPeer ? 1 : 0]=null;
    const {$,state,flush,writes,toggle}=await pane(groupedPayload);
    state.scan={tables:[t]};
    toggle("autoInsert");
    $("paste").onclick();
    await flush(); await flush();
    assert.equal(writes.length,0);
    assert.equal($("confidence").dataset.level,"review");
    assert.match($("checked").textContent,/1 cell lacks a second reading/);
    assert.match($("confidence").textContent,/unmarked cells/);
    const row=$("grid").tBodies[0].rows[1];
    assert.equal(row.cells[2].classList.contains("flag"),missingPeer);
    assert.equal($("resolvedChoices").hidden,missingPeer);
    assert.equal($("reviewChoices").hidden,!missingPeer);
  }
});

test("accepting a confirmed amount preserves the evidence for other rows, but editing it does not",async()=>{
  const t=groupingScan();
  t.checks[2][1]="8104";
  t.decisions["2:1"]={...t.decisions["1:1"],value:"8,104"};
  // The first amount, sign, and separators already agree. Keeping the
  // dollar glyph is safe, so this row can support the one disputed row.
  t.cells[1][1]="$ 6,341";
  t.checks[1][1]="6,341";
  t.decisions["1:1"]={value:"$ 6,341",uncertain:false,passes:1,reason:"Printed currency."};
  const {$,state,flush,writes}=await pane(groupedPayload);
  state.scan={tables:[t]};
  $("paste").onclick();
  await flush(); await flush();
  assert.equal($("resolvedChoices").textContent,"View 2 resolved");
  $("resolvedChoices").onclick();
  $("useVision").onclick();
  assert.equal($("visionText").textContent,"8,104");
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,1);
  assert.equal(writes[0].highlights,undefined);
  assert.equal($("confidence").dataset.level,"ready");
  const input=$("grid").tBodies[0].rows[1].cells[2].firstChild;
  input.value="6,342";
  input.oninput();
  await flush();
  assert.equal($("confidence").dataset.level,"review");
  assert.equal($("visionText").textContent,"8,104");
  assert.equal($("resolvedChoices").hidden,true);
  assert.equal($("summary").textContent,"1 uncertain");
});

test("a confident currency mark cannot hide a separate number warning",async()=>{
  const cells=[["Item","Amount"],["Sales","16.673"]];
  const scan={cells,checks:[cells[0],["Sales","$ 16.673"]],checkStatus:"complete",
    decisions:{"1:1":{value:"$ 16.673",passes:1,uncertain:false,reason:"Printed currency."}}};
  const {$,state,flush}=await pane();
  state.scan={tables:[scan]};
  state.reports=[{...clean,scaleRisk:[[1,1]],ambiguous:[[1,1]]}];
  $("paste").onclick();
  await flush(); await flush();
  assert.equal($("confidence").dataset.level,"review");
  assert.equal($("summary").textContent,"1 uncertain");
  assert.equal($("resolvedChoices").hidden,true);
  $("reviewChoices").onclick();
  assert.match($("decisionReason").textContent,/number warning/);
});

test("a lost grouping confirmation at insert time pauses the write",async()=>{
  let conversions=0;
  const {$,state,flush,writes}=await pane(()=>{
    const payload=groupedPayload();
    if (++conversions>1) delete payload.reports[0].groupedUS;
    return payload;
  });
  state.scan={tables:[groupingScan()]};
  $("paste").onclick();
  await flush(); await flush();
  assert.equal($("confidence").dataset.level,"ready");
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.equal($("confidence").dataset.level,"review");
  assert.equal($("summary").textContent,"1 uncertain");
});

test("a deferred separator cannot authorize a write without complete independent evidence",async()=>{
  for (const change of [
    t=>{ t.decisions["1:1"].corroborated=false; },
    t=>{ t.decisions["1:1"].contested=true; },
    t=>{ t.decisions["1:1"].separatorRetry=true; },
    t=>{ t.decisions["1:1"].value="6.341"; },
    t=>{ t.checks[1][1]="6.342"; },
    t=>{ t.checks[1][1]="(6.341)"; },
    t=>{ t.checks[1][1]="$6.341"; },
    t=>{ t.checks[1][1]="6.341%"; },
    t=>{ t.checks[1][1]="6.34"; },
    t=>{ t.fallback=true; },
    t=>{ t.layoutWarning=true; },
    t=>{ t.checkStatus="partial"; },
    (t,p)=>{ p.values[1][1]=6.341; },
    (t,p)=>{ p.values[1][1]="6,341"; },
    (t,p)=>{ p.percent[1][1]=true; },
    (t,p)=>{ p.reports[0].scaleRisk=[[1,1]]; },
    (t,p)=>{ p.reports[0].groupedUS.pop(); },
    (t,p)=>{ delete p.reports[0].groupedUS; },
    (t,p)=>{ p.reports[0].different=1; },
    (t,p)=>{ p.values[3][1]=8104; t.checks[3][1]=t.cells[3][1]="8,104"; },
    t=>{ t.arithmetic={...clean,caution:[[1,1]]}; }
  ]) {
    const scan=groupingScan(), payload=groupedPayload();
    change(scan,payload);
    const {$,state,flush,toggle,writes}=await pane(()=>structuredClone(payload));
    state.scan={tables:[scan]};
    toggle("autoInsert");
    $("paste").onclick();
    await flush(); await flush();
    assert.equal(writes.length,0,String(change));
    assert.equal($("confidence").dataset.level,"review",String(change));
  }
});

test("only unresolved differences enter the default queue and Excel highlights",async()=>{
  const t=groupingScan();
  t.cells[2][0]="Cash and deposits";
  t.checks[2][0]="Cash and deposits........";
  t.decisions["2:0"]={value:t.cells[2][0],passes:2,reason:"Noisy label.",uncertain:true};
  t.checks[3][1]="(2,288)";
  t.decisions["3:1"]={value:t.cells[3][1],passes:3,reason:"Different figure.",uncertain:true,corroborated:true};
  const {$,state,flush,writes}=await pane(groupedPayload);
  state.scan={tables:[t]};
  $("paste").onclick();
  await flush(); await flush();
  assert.match($("summary").textContent,/2 uncertain/); // one trusted peer is not enough
  assert.equal($("resolvedChoices").textContent,"View 1 resolved");
  $("reviewChoices").onclick();
  assert.match($("difference").textContent,/B2 .*1 of 2/);
  $("next").onclick();
  assert.match($("difference").textContent,/B4 .*2 of 2/);
  $("resolvedChoices").onclick();
  assert.match($("difference").textContent,/A3 .*1 of 1/);
  assert.equal($("keepRemaining").hidden,true);
  assert.equal($("grid").tBodies[0].rows[2].cells[1].classList.contains("flag"),false);
  $("insert").onclick();
  await flush();
  assert.deepEqual(Array.from(writes[0].highlights,h=>[h.r,h.c]),[[1,1],[3,1]]);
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
  assert.match($("stackWarnings").children[0].textContent,/US or European/);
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

test("a proposed thousands separator requires an explicit second click",async()=>{
  const {$,state,writes,toggle,flush}=await pane(()=>({
    values:[["Item","Amount"],["Sales",6325]],percent:[[false,false],[false,false]],
    reports:[{...clean,groupingReview:[[1,1]]}]
  }));
  state.scan={tables:[grid("6,325")]};
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.equal($("confidence").dataset.level,"review");
  assert.match($("totals").textContent,/separators in 1 cell .*B2.*6,325 → 6325/);
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,0);
  assert.equal($("insert").textContent,"Insert anyway");
  $("insert").onclick();
  await flush();
  assert.equal(writes.length,1);
  assert.match($("notice").textContent,/proposed number separators/);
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

test("matching OCR readings cannot clear a combined heading and a space-grouped amount under it",async()=>{
  const {$,state,writes,toggle,flush}=await pane();
  const cells=[["Item","2025 2024","2023"],["Fees","274 319","1 240"]];
  state.scan={tables:[{cells,checks:structuredClone(cells),checkStatus:"complete"}]};
  toggle("autoInsert");
  $("paste").onclick();
  await flush(); await flush();
  assert.equal(writes.length,0);
  assert.match($("notice").textContent,/layout/);
  assert.match($("checked").textContent,/unmarked cells/);
  assert.match($("totals").textContent,/merged figures.*B1, B2/);
  const headings=$("grid").tHead.rows[0].cells;
  assert.ok(headings[2].classList.contains("checkColumn"));
  assert.match(headings[2]["aria-label"],/column B/);
  assert.ok(!headings[3].classList.contains("checkColumn"));
  const row=$("grid").tBodies[0].rows[1];
  assert.ok(row.cells[2].classList.contains("numericWarning"));
  assert.ok(!row.cells[3].classList.contains("numericWarning"));
  assert.equal(row.cells[2].firstChild.value,"274 319");
  $("format").value="us"; $("format").onchange();
  await flush();
  $("insert").onclick(); await flush();
  assert.equal(writes.length,0);
  assert.equal($("insert").textContent,"Insert anyway");
  $("insert").onclick(); await flush();
  assert.deepEqual(Array.from(writes[0].highlights,p=>[p.r,p.c]),[[0,1],[1,1]]);
});

test("only visible OCR pairs can trigger a merged column warning",async()=>{
  for (const [value,source,masked,warn] of [
    ["$ 3,404 $ 2,152",undefined,false,true],["(2,308) (1,497)","pdf-ocr",false,true],
    ["(2,308) (1,497)","tsv",false,false],["2025 2024","html",false,false],
    ["2025 2024",undefined,true,false],["12 345,67",undefined,false,false],
    ["(1 204)",undefined,false,false],["£ 4 005.04",undefined,false,false],
    ["12 345 678",undefined,false,false],["9481 33",undefined,false,false]
  ]) {
    const {$,state,flush}=await pane();
    const cells=grid(value).cells;
    state.scan={tables:[{cells,checks:structuredClone(cells),checkStatus:"complete",source,
      redacted:masked ? ["1:1"] : []}]};
    $("paste").onclick(); await flush();
    assert.equal($("totals").textContent.includes("merged figures"),warn,value);
  }
});

function wrappedTitle(count=1) {
  const lines=["Statement of income","and retained earnings"];
  const title=n=>n===2 ? lines : [lines.join(" ")];
  const cells=[...title(count).map(s=>[s,"",""]),["Item","North","South"],
    ["Sales","5,500","980"],["Costs","(360)","(40)"]];
  const checks=structuredClone(cells);
  checks[count+2][1]="360";
  const key=(count+2)+":1";
  return {cells,checks,checkStatus:"complete",layoutWarning:true,reviewRow:count+1,reviewLastRow:count+2,
    titleOption:{count,lines:title(3-count)},styles:[{r:count+1,c:0,bold:true}],
    arithmetic:{...clean,caution:[[count+2,2]]},snippets:{[key]:"data:image/png;base64,AAAA"},
    decisions:{[key]:{value:"(360)",passes:2,reason:"Check the sign",uncertain:true}}};
}

test("choosing title rows moves the body and its evidence together and resets confirmation",async()=>{
  for (const count of [1,2]) {
    const {$,state,flush,writes,toggle}=await pane(body=>{
      const {cells}=JSON.parse(body);
      return {values:cells,reports:[{...clean,scaleRisk:[[cells.length-2,1]]}]};
    });
    const n=3-count, original=wrappedTitle(count);
    state.scan={tables:[original]};
    toggle("autoInsert");
    toggle("formatting");
    $("paste").onclick(); await flush();
    assert.equal(writes.length,0);
    assert.equal($("titleCheck").hidden,false);
    assert.equal($("oneTitle")["aria-pressed"],count===1);
    $("insert").onclick(); await flush();
    assert.equal($("insert").textContent,"Insert anyway");
    const pick=i=>$(i===1 ? "oneTitle" : "twoTitles").onclick();
    pick(n); await flush();
    assert.equal($("insert").textContent,"Insert table");
    assert.equal($("titleLines").children.length,2*n);
    assert.doesNotMatch($("checked").textContent,/lacks? a second reading/);
    assert.deepEqual(state.request.cells,wrappedTitle(n).cells);
    assert.equal($("goToRow").textContent,"Row "+(n+2));
    assert.equal($("goToLastRow").textContent,"Row "+(n+3));
    assert.ok($("totals").textContent.includes("1,000× error (B"+(n+2)+")"));
    assert.ok($("totals").textContent.includes("close-up (C"+(n+3)+")"));
    $("reviewChoices").onclick();
    assert.equal($("snippet").src,"data:image/png;base64,AAAA");
    assert.match($("decisionReason").textContent,/Check the sign/);
    assert.equal($("visionText").textContent,"(360)");
    assert.equal($("tessText").textContent,"360");
    assert.ok($("difference").textContent.startsWith("B"+(n+3)));
    pick(count); await flush();
    assert.deepEqual(state.request.cells,original.cells);
    pick(n); await flush();
    $("insert").onclick(); await flush();
    assert.equal(writes.length,0);
    $("insert").onclick(); await flush();
    assert.equal(writes.length,1);
    assert.deepEqual(writes[0].values,wrappedTitle(n).cells);
    assert.ok(writes[0].styles.some(s=>s.r===n+1 && s.c===0 && s.bold));
    assert.deepEqual(Array.from(writes[0].highlights,p=>[p.r,p.c]),[[n+1,1],[n+2,1],[n+2,2]]);
  }
});

test("a stale conversion cannot put warnings back at the old title offsets",async()=>{
  const {$,state,flush,writes}=await pane();
  const hold=deferred();
  state.scan={tables:[wrappedTitle()]};
  state.holdConvert=hold.promise;
  state.reports=[{...clean,scaleRisk:[[2,1]]}];
  $("paste").onclick();
  const initial=flush();
  await settle();
  await settle();
  assert.equal(state.request.cells.length,4);
  state.holdConvert=null;
  state.reports=[{...clean,scaleRisk:[[3,1]]}];
  $("twoTitles").onclick();
  assert.ok(state.signals.at(-1).aborted);
  await flush();
  hold.resolve(); await initial;
  assert.match($("totals").textContent,/1,000× error \(B4\)/);
  assert.equal(writes.length,0);
});

test("title choices never discard a user's edit or accepted reading",async()=>{
  for (const action of ["edit","keep","change"]) {
    const {$,state,flush}=await pane();
    state.scan={tables:[wrappedTitle()]};
    $("paste").onclick(); await flush();
    if (action==="edit") {
      const input=$("grid").tBodies[0].rows[0].cells[1].firstChild;
      input.value="Edited title"; input.oninput();
    } else {
      $("reviewChoices").onclick();
      $(action==="keep" ? "useVision" : "useTesseract").onclick();
    }
    await flush();
    assert.equal($("titleCheck").hidden,true);
    assert.equal($("titleLines").children.length,0);
    $("twoTitles").onclick(); await flush();
    assert.equal(state.request.cells.length,4);
    if (action==="edit") assert.equal(state.request.cells[0][0],"Edited title");
    else {
      assert.equal(state.request.cells[3][1],action==="keep" ? "(360)" : "360");
      assert.equal($("choicesBar").hidden,true);
    }
  }
});

test("conflicting, masked or malformed titles cannot be replaced or trigger Auto-insert",async()=>{
  const {$,state,flush,writes,toggle}=await pane();
  toggle("autoInsert");
  for (const alter of [
    t=>t.layoutWarning=false,t=>t.fallback=true,t=>t.source="tsv",t=>t.source="pdf-ocr",t=>t.redacted=["3:2"],
    t=>t.cells[1][1]="Value",t=>t.checks[1][0]="Disputed",t=>t.decisions["0:0"]={},
    t=>t.arithmetic.caution=[[0,0]],t=>t.reviewRow=1,t=>t.titleOption.count=1,
    t=>t.titleOption.lines=[12],t=>t.titleOption.lines=["Different text"],t=>t.titleOption.lines=[],
    t=>t.titleOption.lines=null,t=>t.titleOption.count="2",
    t=>{ t.cells[1][0]=t.checks[1][0]="=TOTAL"; t.titleOption.lines=[t.cells[0][0]+" =TOTAL"]; }
  ]) {
    const t=wrappedTitle(2);
    alter(t);
    state.scan={tables:[t]};
    $("paste").onclick(); await flush();
    assert.equal($("titleCheck").hidden,true,String(alter));
    assert.equal($("confidence").dataset.level,"review");
    assert.equal(writes.length,0);
  }
  // The option alone must block an otherwise clean automatic write.
  state.scan={tables:[{...grid(),titleOption:{count:1,lines:[]}}]};
  $("paste").onclick(); await flush();
  assert.equal(writes.length,0);
  assert.equal($("confidence").dataset.level,"review");
  state.scan={tables:[wrappedTitle(),grid()]};
  $("paste").onclick(); await flush();
  assert.equal($("titleCheck").hidden,true);
  assert.equal(writes.length,0);
  state.scan={tables:[wrappedTitle()]};
  $("paste").onclick(); await flush();
  $("clear").onclick();
  assert.equal($("titleLines").children.length,0);
  assert.equal($("titleCheck").hidden,true);
});

test("the first questionable row blocks automatic writes with or without a close-up",async()=>{
  for (const [r,crop] of [[0,undefined],[1,"data:image/png;base64,AAAA"]]) {
    const {$,state,writes,toggle,flush}=await pane();
    const cells=grid().cells;
    state.scan={tables:[{cells,checks:cells,checkStatus:"complete",reviewRow:r,reviewRowCrop:crop}]};
    toggle("autoInsert");
    $("paste").onclick();
    await flush();
    assert.equal(writes.length,0);
    assert.match($("notice").textContent,/Auto-insert skipped.*layout/);
    assert.equal($("rowCheck").hidden,false);
    assert.equal($("rowCrop").src,crop);
    assert.equal($("rowCrop").hidden,!crop);
    assert.equal($("rowValues").textContent,cells[r].join("  ·  "));
    const row=$("grid").tBodies[0].rows[r];
    assert.ok(row.cells[0].classList.contains("checkRow"));
    let jumped=false;
    row.cells[1].firstChild.focus=()=>{jumped=true;};
    $("goToRow").onclick();
    assert.ok(jumped);
    $("insert").onclick(); await flush();
    assert.equal(writes.length,0);
    assert.equal($("insert").textContent,"Insert anyway");
    const input=row.cells[1].firstChild;
    input.value="Edited"; input.oninput(); await flush();
    assert.match($("rowValues").textContent,/Edited/);
    assert.equal($("insert").textContent,"Insert table");
    $("insert").onclick(); await flush();
    $("insert").onclick(); await flush();
    assert.equal(writes.length,1);
    $("clear").onclick();
    assert.equal($("rowCheck").hidden,true);
    assert.equal($("rowCrop").src,undefined);
    assert.equal($("rowValues").textContent,"");
  }
});

test("row review never exposes masked values, arbitrary URLs or another table’s crop",async()=>{
  const {$,state,flush}=await pane();
  const crop="data:image/png;base64,AAAA";
  state.scan={tables:[
    {...grid(),reviewRow:1,reviewRowCrop:crop},
    {...grid("MaskedValue"),reviewRow:1,reviewRowCrop:crop,redacted:["1:1"]},
    {...grid(),reviewRow:1,reviewRowCrop:"https://invalid.example/value"},
    {...grid(),reviewRow:25,reviewRowCrop:crop}
  ]};
  $("paste").onclick(); await flush();
  assert.equal($("rowCrop").src,crop);
  for (const index of [1,2,3]) {
    $("tablePicker").onchange({target:{value:index}}); await flush();
    assert.equal($("rowCrop").src,undefined);
    assert.doesNotMatch($("rowValues").textContent,/MaskedValue/);
    assert.equal($("rowCheck").hidden,index===3);
  }
});

test("one alignment check links to both endpoints without accepting sign, digit or scale warnings",async()=>{
  const {$,state,flush,writes,toggle}=await pane();
  const cells=[["Expense","North","South"],["Equipment","5,500","4,200"],
    ["Rent","845","960"],["Returns","(120)","(40)"]];
  const checks=structuredClone(cells);
  checks[1][2]="4,290";
  checks[3][1]="120";
  const crop="data:image/png;base64,";
  state.scan={preview:crop+"AAAA",tables:[{cells,checks,checkStatus:"complete",
    reviewRow:1,reviewRowCrop:crop+"BBBB",reviewLastRow:3,reviewLastRowCrop:crop+"CCCC"}]};
  state.reports=[{...clean,scaleRisk:[[1,1]]}];
  toggle("autoInsert");
  $("paste").onclick(); await flush();
  assert.equal(writes.length,0);
  assert.equal($("original").hidden,true);
  assert.equal($("rowCrop").src,crop+"BBBB");
  assert.equal($("lastRowCrop").src,crop+"CCCC");
  const rows=$("grid").tBodies[0].rows;
  for (const [r,jump,values] of [[1,"goToRow","rowValues"],[3,"goToLastRow","lastRowValues"]]) {
    assert.ok(rows[r].cells[0].classList.contains("checkRow"));
    assert.equal($(values).textContent,cells[r].join("  ·  "));
    assert.equal($(jump)["aria-label"],"Go to row "+(r+1)+" in the preview");
    let jumped=false;
    rows[r].cells[1].firstChild.focus=()=>{jumped=true;};
    $(jump).onclick();
    assert.ok(jumped);
  }
  assert.ok(rows[1].cells[2].classList.contains("numericWarning"));
  assert.ok(rows[1].cells[3].classList.contains("flag"));
  assert.ok(rows[3].cells[2].classList.contains("flag"));
  assert.match($("totals").textContent,/1,000×.*B2/);
  const last=rows[3].cells[2].firstChild;
  last.value="(130)"; last.oninput(); await flush();
  assert.match($("lastRowValues").textContent,/\(130\)/);
  assert.equal($("lastRowCrop").src,crop+"CCCC");
  assert.ok(rows[1].cells[3].classList.contains("flag"));
  assert.equal(writes.length,0);
  $("clear").onclick();
  assert.equal($("lastRowCrop").src,undefined);
  assert.equal($("lastRowValues").textContent,"");
  assert.equal($("goToLastRow").onclick,null);
});

test("last-row metadata fails closed and never leaks across stacked tables",async()=>{
  const {$,state,flush,writes,toggle}=await pane();
  const crop="data:image/png;base64,AAAA";
  const guarded={...grid(),reviewRow:0,reviewLastRow:1,reviewRowCrop:crop,reviewLastRowCrop:crop};
  state.scan={preview:crop,tables:[
    grid(),guarded,{...guarded,redacted:["1:1"]},{...guarded,reviewLastRow:0},
    {...guarded,reviewLastRow:9},{...guarded,reviewLastRowCrop:"https://invalid.example/image"},
    {...guarded,reviewLastRowCrop:crop+"x".repeat(200000)}
  ]};
  state.reports=state.scan.tables.map(()=>clean);
  toggle("autoInsert");
  $("paste").onclick(); await flush();
  assert.equal(writes.length,0);
  assert.equal($("rowCheck").hidden,true);
  $("stackWarnings").children[0].onclick();
  assert.equal($("lastRowCrop").src,crop);
  for (const index of [2,3,4,5,6,0]) {
    $("tablePicker").onchange({target:{value:index}}); await flush();
    assert.equal($("lastRowCrop").src,undefined);
    assert.equal($("lastRowPair").hidden,[0,3,4].includes(index));
    if (index===2) {
      assert.equal($("rowCrop").src,undefined);
      assert.match($("lastRowValues").textContent,/Masked/);
      assert.equal($("original").hidden,false);
    }
  }
  $("insert").onclick(); await flush();
  assert.equal(writes.length,0);
  assert.equal($("insert").textContent,"Insert anyway");
  state.scan={tables:[{...grid(),reviewLastRow:1}]};
  $("paste").onclick(); await flush();
  assert.equal(writes.length,0);
  assert.equal($("rowCheck").hidden,true);
  assert.equal($("confidence").dataset.level,"review");
});

test("a verified reconstruction still needs a manual insert, with no extra cell flags",async()=>{
  for (const estimated of [true,false]) {
    const {$,state,writes,toggle,flush}=await pane();
    const cells=grid().cells;
    state.scan={tables:[{cells,checks:cells,checkStatus:"complete",estimated,recovered:true,layoutWarning:false}]};
    toggle("autoInsert");
    $("paste").onclick();
    await flush();
    await flush();
    assert.equal(writes.length,0);
    assert.equal($("confidence").dataset.level,"review");
    assert.match($("notice").textContent,/reconstructed/i);
    assert.equal($("grid").tBodies[0].rows[1].cells[2].classList.contains("flag"),false);
    $("insert").onclick();
    await flush();
    assert.equal(writes.length,1);
  }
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

test("busy helper preserves the previous preview and never retries a clipboard read",async()=>{
  const {$,state,flush,calls,writes,toggle}=await pane();
  $("paste").onclick(); await flush();
  toggle("autoInsert");
  state.busyRoute="/api/clipboard";
  $("paste").onclick(); await flush(); await flush();
  assert.match($("notice").textContent,/LocalTable is busy.*try again.*previous picture/);
  assert.equal($("grid").tBodies[0].rows[1].cells[2].firstChild.value,"100");
  assert.deepEqual(calls.map(c=>c.route),["/api/clipboard","/api/convert","/api/clipboard"]);
  assert.equal(writes.length,0);
});

test("preparation explains the current fallback without polling, rereading, or writing",async()=>{
  const {$,state,writes,calls,toggle,flush}=await pane();
  const cells=grid().cells;
  state.scan={tables:[{cells,checks:cells,checkStatus:"complete",fallback:true,visionPreparing:true}]};
  toggle("autoInsert");
  $("paste").onclick();
  await flush(); await flush();
  assert.match($("checked").textContent,/Vision was still preparing.*Tesseract.*try again/);
  assert.deepEqual(calls.map(c=>c.route),["/api/clipboard","/api/convert"]);
  assert.equal(writes.length,0);
  state.scan={tables:[grid()]};
  toggle("autoInsert",false);
  $("paste").onclick(); await flush();
  assert.doesNotMatch($("checked").textContent,/preparing/);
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

test("page ranges are bounded, de-duplicated and always processed in document order",async()=>{
  const {selectedPages}=await moduleFor("document.js");
  assert.deepEqual(selectedPages("42, 3-4, 4–6",120),[3,4,5,6,42]);
  assert.deepEqual(selectedPages("1,1000000",1000000),[1,1000000]);
  for (const bad of ["0","21-23","3-1","3,","1 2","", "1-999999999"]) assert.throws(()=>selectedPages(bad,20));
  assert.throws(()=>selectedPages("1-1000000",1000000),/20 pages/);
});

test("PDF joins preserve the second page's flags, masked cells, source, styles and cautions",async()=>{
  const {collectPages}=await moduleFor("document.js");
  const make=(page,label)=>({page,tables:[{source:"pdf-ocr",
    cells:[["Item","Year"],[label,"10"],["Adjustment",""]],
    checks:[["Item","Year"],[label,"1"],["Adjustment",""]],
    snippets:{"1:1":"image"},decisions:{"1:1":{uncertain:true}},
    styles:[{r:1,c:1,bold:true}],redacted:["2:1"],arithmetic:{caution:[[1,1]]}
  }]});
  const {tables}=collectPages([make(2,"Income"),make(3,"Expenses")],true);
  assert.equal(tables.length,1);
  const [combined]=tables;
  assert.deepEqual(combined.cells.map(r=>r[0]),["Item","Income","Adjustment","Expenses","Adjustment"]);
  assert.equal(combined.checks[3][1],"1");
  assert.deepEqual(combined.rowsByPage,[{page:2,start:0},{page:3,start:3}]);
  assert.equal(combined.snippets["3:1"],"image");
  assert.deepEqual(combined.redacted,["2:1","4:1"]);
  assert.equal(combined.decisions["3:1"].uncertain,true);
  assert.deepEqual(combined.arithmetic.caution,[[1,1],[3,1]]);
  assert.equal(combined.styles[1].r,3);
  for (const alter of [r=>r.page++,r=>r.tables[0].cells[0][0]="Price",
    r=>r.tables[0].redacted=["0:0"],r=>r.tables[0].checks[0][1]="Yes",
    r=>r.tables[0].layoutWarning=true,r=>r.tables[0].reviewRow=0,
    r=>r.tables[0].reviewLastRow=1,r=>r.tables[0].source="pdf"]) {
    const b=make(3,"Expenses");alter(b);
    assert.equal(collectPages([make(2,"Income"),b],true).tables.length,2);
  }
  for (const head of [["Income","500"],["Item",""],["Price","$10"],["Sales","2023"],["Opening balance","2024","2023"],["Sales","USD 200"],["Total","CHF 21.50"]]) {
    for (const source of ["pdf","pdf-ocr"]) {
      const cells=[head,["Profit",...head.slice(1).map(()=>"100")]];
      const docs=[1,2].map(page=>({page,tables:[{source,cells,checks:cells}]}));
      assert.equal(collectPages(docs,true).tables.length,2);
    }
  }
});

test("a later scanned PDF page keeps single readings marked after joining",async()=>{
  const {$,state,writes,paste,flush}=await pane();
  state.pageCount=2;
  const header=["Item","Amount"];
  state.pages={
    1:{page:1,pageCount:2,tables:[{source:"pdf-ocr",cells:[header,["Rent","500"]],
      checks:[header,["Rent","500"]],checkStatus:"complete"}]},
    2:{page:2,pageCount:2,tables:[{source:"pdf-ocr",cells:[header,["Fees","25"]],
      checks:[header,["Fees",null]],checkStatus:"partial"}]}
  };
  const {collectPages}=await moduleFor("document.js");
  assert.equal(collectPages(structuredClone(Object.values(state.pages)),true).tables[0].checkStatus,"partial");
  paste([{type:"application/pdf"}]); await flush();
  $("joinPages").checked=true;
  $("readPages").onclick(); await flush(); await flush();
  assert.deepEqual(state.request.cells,[header,["Rent","500"],["Fees","25"]]);
  assert.match($("checked").textContent,/1 cell lacks a second reading.*orange/);
  assert.ok($("grid").tBodies[0].rows[2].cells[2].classList.contains("flag"));
  $("insert").onclick(); await flush();
  assert.equal(writes.length,0);
  assert.equal($("insert").textContent,"Insert anyway");
  $("insert").onclick(); await flush();
  assert.deepEqual(structuredClone(writes[0].highlights),[{r:2,c:1}]);
});

test("PDF row close-ups count towards the shared preview limit",async()=>{
  const {readPages}=await moduleFor("document.js");
  const plan={count:2,numbers:[1,2]};
  const read=async({page})=>({page,pageCount:2,tables:[{...grid(),reviewRow:0,reviewLastRow:1,
    reviewRowCrop:{length:12_000_000},reviewLastRowCrop:{length:12_000_001}}]});
  await assert.rejects(readPages(plan,{},read,()=>{}),/preview limits/);
});

test("opening a long PDF waits for page selection, previews joined sources and warns on skipped pages",async()=>{
  const {$,toggle,state,paste,calls,writes,flush}=await pane();
  toggle("autoInsert");
  const preview="data:image/png;base64,";
  state.pageCount=130;
  state.pages={};
  for (const page of [50,51,52])
    state.pages[page]={page,pageCount:130,preview:preview+page,
      tables:page===52 ? [] : [{...grid(String(page)),page,source:"pdf"}],
      skippedPages:page===52 ? [52] : []};
  paste([{type:"application/pdf"}]);await flush();
  assert.equal($("pages").hidden,false);
  assert.equal($("insert").disabled,true);
  assert.equal($("pageRange").value,"1-20");
  $("pageRange").value="50-80";
  $("readPages").onclick();
  assert.match($("notice").textContent,/20 pages/);
  assert.equal(calls.length,1);
  $("pageRange").value="50-52";
  $("joinPages").checked=true;
  $("readPages").onclick();await flush();await flush();
  assert.deepEqual(calls.map(c=>c.route),["/api/pdf","/api/page","/api/page","/api/page","/api/convert"]);
  assert.deepEqual(state.request.cells,[["Item","Amount"],["Sales","50"],["Sales","51"]]);
  assert.match($("confidence").textContent,/Skipped PDF pages 52/);
  assert.equal($("picture").src,preview+"50");
  $("pagePicker").value="51";$("pagePicker").onchange();
  assert.equal($("picture").src,preview+"51");
  assert.equal(writes.length,0);
  $("insert").onclick();await flush();
  assert.equal(writes.length,0);
  assert.equal($("insert").textContent,"Insert anyway");
});

test("all skipped PDF pages retain the preparation reason without retrying",async()=>{
  const {$,state,paste,writes,flush,calls}=await pane();
  const reason="Apple Vision was still preparing. Try again in a few minutes.";
  state.pageCount=2;
  state.pages={
    1:{page:1,pageCount:2,tables:[],skippedPages:[1],skipReason:"Blank page."},
    2:{page:2,pageCount:2,tables:[],skippedPages:[2],skipReason:reason,visionPreparing:true}
  };
  paste([{type:"application/pdf"}]); await flush();
  $("readPages").onclick(); await flush();
  assert.equal($("notice").textContent,reason);
  assert.deepEqual(calls.map(c=>c.route),["/api/pdf","/api/page","/api/page"]);
  assert.equal(writes.length,0);
});

test("cancel stops page requests and a late PDF page cannot replace another import",async()=>{
  const {$,state,paste,writes,flush,calls}=await pane();
  const delay=deferred();
  state.pageCount=3;state.holdPage=1;state.pageWait=delay.promise;
  paste([{type:"application/pdf"}]);await flush();
  $("readPages").onclick();await settle();
  assert.match($("loadingText").textContent,/Page 1/);
  $("cancel").onclick();
  $("cancelPages").onclick();$("paste").onclick();
  delay.resolve();await flush();await flush();
  assert.equal(calls.filter(c=>c.route==="/api/page").length,1);
  assert.equal(state.request.cells[1][1],"100");
  assert.equal(writes.length,0);
});

test("review separates figures from labels without clearing unreviewed number conflicts",async()=>{
  const {$,state,flush}=await pane();
  state.scan={tables:[{cells:[["Fund","Balance"],["Alpha","150"],["Beta","234"]],
    checks:[["Fund","Balance"],["Alpine","15"],["Beta","(234)"]],
    decisions:{"1:0":{value:"Alpha",uncertain:true,reason:"Label.",passes:2}}}]};
  $("paste").onclick();await flush();
  $("reviewChoices").onclick();
  assert.equal($("reviewFilters").hidden,false);
  $("filterFigures").onclick();
  assert.match($("difference").textContent,/B2 .*1 of 2/);
  assert.match($("cellContext").textContent,/Alpha .*Balance/);
  assert.equal($("keepRemaining").hidden,true);
  $("filterLabels").onclick();
  assert.match($("difference").textContent,/A2 .*1 of 1/);
  $("acceptChoice").onclick();
  assert.match($("summary").textContent,/2 uncertain/);
  assert.equal($("reviewFilters").hidden,true);
  assert.match($("difference").textContent,/B2 .*1 of 2/);
});

test("review similar signs in context, keeping one reading per K, then resume every other issue",async()=>{
  const {$,state,flush,toggle,writes}=await pane();
  const cells=[["Operating results","",""],["","2025","2024"],["Profit","(510)","389"],
    ["Costs","44","(22)"],["Masked","(12)","19"]];
  const checks=[cells[0],cells[1],["Profit","510","380"],["Cost","44","22"],["Masked","12","19"]];
  const decision=value=>({value,uncertain:true,passes:2,reason:"Check the sign."});
  const snippets={"2:1":"data:image/png;base64,AAAA","3:2":"data:image/png;base64,BBBB"};
  state.scan={tables:[{cells,checks,snippets,redacted:["4:1"],checkStatus:"complete",
    decisions:{"2:1":decision("(510)"),"3:2":decision("22")}}]};
  toggle("autoInsert");
  $("paste").onclick();await flush();
  const panel=$("compare"), group=$("reviewPattern");
  let pressed=0;
  const key=options=>panel.onkeydown({target:panel,key:"k",preventDefault(){pressed++;},...options});
  $("reviewChoices").onclick();
  assert.equal(group.hidden,false);
  assert.equal(group.textContent,"Review 2 sign differences");
  group.onclick();
  assert.match($("difference").textContent,/B3 .*1 of 2/);
  assert.match($("cellContext").textContent,/Profit .*B2 2025/);
  assert.equal($("snippet").src,snippets["2:1"]);
  assert.equal($("keepRemaining").hidden,true);
  for (const skip of ["repeat","isComposing","defaultPrevented","metaKey","ctrlKey","altKey","shiftKey"])
    key({[skip]:true});
  key({target:{tagName:"INPUT"}});
  key({key:"Enter"});
  assert.equal(pressed,0);
  key();
  key({repeat:true});
  assert.equal(pressed,1);
  assert.match($("difference").textContent,/C4 .*1 of 1/);
  assert.match($("cellContext").textContent,/Costs .*C2 2024/);
  assert.equal($("snippet").src,snippets["3:2"]);
  assert.equal($("keepText").textContent,"Keep 22");
  assert.match(group.textContent,/Show all \(3\)/);
  key();
  assert.equal(pressed,2);
  assert.equal(group.hidden,true);
  assert.match($("difference").textContent,/C3 .*1 of 2/);
  assert.equal($("summary").textContent,"2 uncertain");
  assert.equal($("grid").tBodies[0].rows[4].cells[2].firstChild.value,"");
  $("filterLabels").onclick();
  assert.match($("difference").textContent,/A4/);
  await flush();
  assert.equal(writes.length,0);
});

test("shortcuts never keep a choice before validation or while the warning is out of view",async()=>{
  const {$,state,flush,writes}=await pane();
  state.scan={tables:[{cells:[["Line","Amount"],["Income","490"]],checks:[["Line","Amount"],["Income","400"]],
    decisions:{"1:1":{value:"490",uncertain:true,passes:2,reason:"Verify digits."}}}]};
  $("paste").onclick();await flush();
  $("reviewChoices").onclick();
  let scrolled=false,blocked=false;
  const key=options=>$("compare").onkeydown({target:$("compare"),key:"k",preventDefault(){blocked=true;},...options});
  $("format").onchange();
  assert.equal($("acceptChoice").hidden,true);
  key();await flush();
  assert.equal(blocked,false);
  assert.equal($("acceptChoice").hidden,false);
  key({key:"Enter",repeat:true,target:{tagName:"BUTTON"}});
  assert.equal(blocked,true);
  $("compare").scrollIntoView=()=>{ scrolled=true; };
  $("decisionReason").getBoundingClientRect=()=>({...bounds(),bottom:200});
  key();
  assert.equal(scrolled,true);
  assert.equal($("summary").textContent,"1 uncertain");
  $("decisionReason").getBoundingClientRect=bounds;
  scrolled=false;
  $("difference").getBoundingClientRect=()=>({...bounds(),top:-20});
  key();
  assert.equal(scrolled,true);
  assert.equal($("summary").textContent,"1 uncertain");
  $("difference").getBoundingClientRect=bounds;
  $("crop").hidden=false;
  $("snippet").complete=false;
  key();
  assert.equal($("summary").textContent,"1 uncertain");
  $("snippet").complete=true;
  $("snippet").naturalWidth=100;
  key();
  assert.equal($("compare").hidden,true);
  assert.equal(writes.length,0);
});

test("keeping a reading cannot overwrite a learned spelling",async()=>{
  const {$,state,flush,writes,toggle}=await pane();
  const cells=[["Account","Amount"],["Sules","58"],["Cost","25"]];
  toggle("learn");
  state.scan={tables:[{cells,checks:cells,checkStatus:"complete"}]};
  $("paste").onclick();await flush();
  const field=$("grid").tBodies[0].rows[1].cells[1].firstChild;
  field.value="Sales";
  field.oninput();
  await flush();
  $("insert").onclick();await flush();
  assert.equal(writes.length,1);
  state.scan={tables:[{cells,checks:[cells[0],["Salcs","58"],cells[2]],checkStatus:"complete",decisions:{
    "1:0":{uncertain:true,value:"Sules",reason:"Check label.",passes:2}}}]};
  $("paste").onclick();await flush();
  $("reviewChoices").onclick();
  assert.equal($("compare").hidden,false);
  assert.equal($("acceptChoice").hidden,true);
  $("compare").onkeydown({target:$("compare"),key:"k",preventDefault:assert.fail});
  assert.equal($("grid").tBodies[0].rows[1].cells[1].firstChild.value,"Sales");
  assert.equal(writes.length,1);
});

test("a conflicting close-up needs an explicit choice even with a proposed reading",async()=>{
  const {$,state,flush,writes}=await pane();
  const cells=[["Line","Amount"],["Sales","58"],["Cost","25"]];
  const checks=[cells[0],["Sales","53"],cells[2]];
  state.scan={tables:[{cells,checks,checkStatus:"complete",decisions:{
    "1:1":{uncertain:true,value:"58",reason:"Check crop.",passes:2,reviewConflict:true}}}]};
  $("paste").onclick();await flush();
  $("reviewChoices").onclick();
  assert.equal($("compare").hidden,false);
  assert.equal($("acceptChoice").hidden,true);
  $("compare").onkeydown({target:$("compare"),key:"k",preventDefault:assert.fail});
  $("acceptChoice").onclick();
  assert.equal($("summary").textContent,"1 uncertain");
  assert.equal(writes.length,0);
});

test("pattern review keeps scale and contested warnings, page provenance and selection on exit",async()=>{
  const {$,state,flush,writes}=await pane();
  const cells=[["Line","Amount"],["Sales","5,500"],["Cost","2,000"],["Cash","100"]];
  const checks=[cells[0],["Sales","5.500"],["Cost","2.000"],["Cash","120"]];
  const decision={uncertain:true,reason:"Verify separators.",passes:2};
  const pagePreviews={2:"data:image/png;base64,AAAA",3:"data:image/png;base64,BBBB"};
  state.scan={pagePreviews,tables:[{cells,checks,checkStatus:"complete",source:"pdf-ocr",
    page:2,rowsByPage:[{page:2,start:0},{page:3,start:2}],decisions:{
      "1:1":{...decision,value:"5,500"},"2:1":{...decision,value:"2,000",contested:true}}}]};
  state.reports=[{...clean,scaleRisk:[[1,1]]}];
  $("paste").onclick();await flush();
  $("reviewChoices").onclick();
  assert.equal($("reviewPattern").textContent,"Review 2 separator differences");
  $("reviewPattern").onclick();
  assert.match($("decisionReason").textContent,/number warning/);
  for (const page of [2,3]) {
    assert.ok($("cellContext").textContent.startsWith("Page "+page));
    assert.equal($("picture").src,pagePreviews[page]);
    assert.equal($("acceptChoice").hidden,true);
    $("compare").onkeydown({target:$("compare"),key:"k",preventDefault:assert.fail});
    $("acceptChoice").onclick();
    $("keepRemaining").onclick();
    assert.equal($("summary").textContent,"3 uncertain");
    if (page===2) $("next").onclick();
  }
  $("reviewPattern").onclick();
  assert.match($("difference").textContent,/B3 .*2 of 3/);
  assert.equal(writes.length,0);
});

function focusCell($,r,c) {
  const input=$("grid").tBodies[0].rows[r].cells[c+1].firstChild;
  input.select=()=>{};
  input.onfocus?.();
  return input;
}

for (const row of [1,2,3,0]) test("heading preview "+(row ? "adds literal text in A"+row : "removes only a blank")+
    " while retaining typed rows, flags, and source anchors",async()=>{
  const add=!!row;
  const cells=[["Year","2025","2024"],["","",""],["Sales","$50","$20"],["Growth","3.2%","4%"]];
  const checks=structuredClone(cells);
  checks[2][1]="$55";
  const {$,state,flush,writes,toggle}=await pane(()=>({
    values:[cells[0],cells[1],["Sales",50,20],["Growth",0.032,0.04]],
    percent:[...cells.slice(0,3).map(row=>row.map(()=>false)),[false,true,true]],
    percentDigits:[...cells.slice(0,3).map(row=>row.map(()=>0)),[0,1,0]],
    reports:[{...clean,scaleRisk:[[3,2]]}]
  }));
  const crop="data:image/png;base64,AAAA";
  state.scan={tables:[{cells,checks,checkStatus:"complete",layoutWarning:true,reviewRow:2,
    reviewRowCrop:crop,reviewLastRow:3,styles:[{r:0,c:0,bold:true},{r:2,c:1,bold:true}]}]};
  toggle("formatting");toggle("autoInsert");
  $("paste").onclick();await flush();
  assert.equal($("fixHeadings").hidden,false);
  $("fixHeadings").onclick();
  assert.equal($("headingPanel").hidden,false);
  assert.equal($("insert").disabled,true);
  assert.equal($("headingAnchors").children[1].src,crop);
  assert.match($("removeHeadingRow").textContent,/row 2/);
  const title="=SUM(1,2)";
  if (add) {
    assert.equal($("headingRow").value,"1");
    assert.equal($("headingRow").max,"3");
    $("headingRow").value=String(row);
    $("headingRow").oninput();
    assert.ok($("headingLabel").textContent.includes("A"+row));
    $("headingText").value=title;
    $("headingText").oninput();
    $("addHeadingRow").onclick();
    assert.ok($("headingPreview").textContent.includes("A"+row));
    assert.ok($("headingPreview").textContent.includes(title));
  } else $("removeHeadingRow").onclick();
  const offset=add ? 1 : -1;
  assert.match($("headingAnchors").children[0].textContent,new RegExp("Row 3 → "+(3+offset)));
  assert.ok($("headingAnchors").children.at(-1).textContent.includes("Row 4 → "+(4+offset)));
  assert.equal($("restoreGrid").hidden,false);
  assert.equal($("insert").disabled,false);
  $("reviewChoices").onclick();
  assert.match($("difference").textContent,/B3/);
  $("insert").onclick();await flush();
  assert.equal(writes.length,0);
  assert.equal($("insert").textContent,"Insert anyway");
  let blocked=false;
  $("insert").onkeydown({key:"Enter",repeat:true,preventDefault(){blocked=true;}});
  assert.equal(blocked,true);
  $("insert").onclick();await flush();
  assert.equal(writes.length,1);
  assert.deepEqual(state.request.cells,cells);
  const data=structuredClone(writes[0]);
  assert.equal(data.values.length,cells.length+offset);
  const headers=cells.slice(0,add ? 2 : 1);
  if (add) headers.splice(row-1,0,[title,"",""]);
  assert.deepEqual(data.values.slice(0,2+offset),headers);
  assert.ok(data.styles.some(s=>s.r===(row===1 ? 1 : 0) && s.c===0 && s.bold));
  assert.deepEqual(data.values[2+offset],["Sales",50,20]);
  assert.deepEqual(data.values[3+offset],["Growth",0.032,0.04]);
  assert.deepEqual(data.percent[3+offset],[false,true,true]);
  assert.deepEqual(data.percentDigits[3+offset],[0,1,0]);
  assert.ok(data.styles.some(s=>s.r===2+offset && s.c===1 && s.bold && s.numFormat.includes("$")));
  assert.deepEqual(data.highlights,[{r:2+offset,c:1},{r:3+offset,c:2}]);
});

test("heading position rejects invalid rows and resets after restoring the grid",async()=>{
  const {$,state,flush,writes}=await pane();
  const cells=[["Year","2024"],["Rent","500"]];
  state.scan={tables:[{cells,checks:cells,checkStatus:"complete"}]};
  $("paste").onclick();await flush();
  $("fixHeadings").onclick();
  $("headingText").value="Costs 2024";
  for (const n of ["","0","-1","1.5","3","1e0"]) {
    $("headingRow").value=n;
    $("headingRow").oninput();
    assert.equal($("addHeadingRow").disabled,true);
    $("addHeadingRow").onclick();
    assert.equal($("restoreGrid").hidden,true);
  }
  $("headingRow").value="2";
  $("headingRow").oninput();
  $("addHeadingRow").onclick();
  assert.match($("headingPreview").textContent,/A2/);
  $("restoreGrid").onclick();
  assert.doesNotMatch($("checked").textContent,/orange|second reading/);
  assert.ok(!$("grid").tBodies[0].rows[0].cells[2].classList.contains("flag"));
  $("fixHeadings").onclick();
  assert.equal($("headingRow").value,"1");
  assert.equal($("headingText").value,"");
  assert.equal(writes.length,0);
});

test("removing a blank first row omits only its generated bold formatting",async()=>{
  const {$,state,flush,writes,toggle}=await pane();
  const cells=[["",""],["Rent","500"]];
  state.scan={tables:[{cells,checks:cells,checkStatus:"complete",styles:[{r:1,c:0,bold:true}]}]};
  toggle("formatting");
  $("paste").onclick();await flush();
  $("fixHeadings").onclick();
  $("removeHeadingRow").onclick();
  $("insert").onclick();await flush();
  $("insert").onclick();await flush();
  assert.equal(writes.length,1);
  assert.deepEqual(structuredClone(writes[0].values),[cells[1]]);
  assert.deepEqual(structuredClone(writes[0].styles),[{r:0,c:0,bold:true}]);
});

test("heading actions block invalid text, competing shifts, and unsafe or occupied rows",async()=>{
  const {$,state,flush,writes}=await pane();
  const cells=[["Year","2024"],["",""],["Rent","500"]];
  for (const extra of [{redacted:["1:0"]},{source:"pdf-ocr",page:1},{source:"html"},
      {titleOption:{count:1,lines:["A","B"]}}]) {
    state.scan={tables:[{cells,checks:cells,...extra}]};
    $("paste").onclick();await flush();
    assert.equal($("fixHeadings").hidden,true);
  }
  for (const extra of [{styles:[{r:1,c:1,bold:true}]},{checks:[cells[0],["","2"],cells[2]]},
      {cells:[cells[0],["USD",""],cells[2]]}]) {
    state.scan={tables:[{cells,checks:cells,...extra}]};
    $("paste").onclick();await flush();
    $("fixHeadings").onclick();
    assert.equal($("removeHeadingRow").hidden,true);
    $("removeHeadingRow").onclick();
    assert.equal($("restoreGrid").hidden,true);
  }
  for (const text of ["","   ","\tSales","Sales\n","x".repeat(201),"Title\u202eX","\u200b","\u2800","\u3164","\ufe0f"]) {
    $("headingText").value=text;
    $("headingText").oninput();
    assert.equal($("addHeadingRow").disabled,true);
    $("addHeadingRow").onclick();
    assert.equal($("restoreGrid").hidden,true);
  }
  $("fixHeadings").onclick();
  state.scan={tables:[{cells,checks:cells,checkStatus:"complete"}]};
  $("paste").onclick();await flush();
  focusCell($,1,1);
  $("shiftUp").onclick();
  $("fixHeadings").onclick();
  assert.equal($("headingPanel").hidden,true);
  $("restoreGrid").onclick();
  $("fixHeadings").onclick();
  $("removeHeadingRow").onclick();
  $("insert").onclick();await flush();
  assert.equal($("insert").textContent,"Insert anyway");
  $("restoreGrid").onclick();
  assert.equal($("headingPanel").hidden,true);
  assert.equal($("insert").textContent,"Insert table");
  assert.equal(writes.length,0);
});

test("manual row repair previews all moves and preserves checks, units and styles through confirmation",async()=>{
  const cells=[["Line","Cost","Rate","Note",""],["Income","","$25","12.5%","=2+2"]];
  const checks=structuredClone(cells);
  checks[1][3]="72.5%";
  const {$,state,flush,writes,toggle}=await pane(()=>({
    values:[cells[0],["Income","",25,0.125,"=2+2"]],
    percent:[cells[0].map(()=>false),[false,false,false,true,false]],
    percentDigits:[cells[0].map(()=>0),[0,0,0,1,0]],
    reports:[{...clean,scaleRisk:[[1,2]]}]
  }));
  state.scan={tables:[{cells,checks,checkStatus:"complete",layoutWarning:true,reviewRow:1,
    styles:[{r:1,c:2,bold:true}],snippets:{"1:3":"data:image/png;base64,AAAA"}}]};
  toggle("autoInsert");
  toggle("formatting");
  $("paste").onclick();await flush();
  focusCell($,1,1);
  assert.equal($("shiftLeft").hidden,false);
  assert.equal($("shiftUp").hidden,true);
  $("shiftLeft").onclick();
  assert.equal($("shiftPreview").hidden,false);
  const lines=$("shiftPreview").children.map(line=>line.children.map(n=>n.textContent).join(" "));
  assert.deepEqual(lines,["C2 → B2 Check · $25","D2 → C2 Check · 12.5%","E2 → D2 =2+2 · Text","B2 → E2 Blank"]);
  $("reviewChoices").onclick();
  assert.match($("difference").textContent,/D2/);
  assert.equal($("snippet").src,"data:image/png;base64,AAAA");
  assert.match($("totals").textContent,/C2/);
  assert.equal(writes.length,0);
  $("insert").onclick();await flush();
  assert.equal(writes.length,0);
  assert.match($("notice").textContent,/shift preview/);
  $("insert").onclick({detail:2});await flush();
  assert.equal(writes.length,0);
  $("insert").onclick();await flush();
  assert.deepEqual(state.request.cells,cells);
  assert.equal(writes.length,1);
  const result=structuredClone(writes[0]);
  assert.deepEqual(result.values,[cells[0],["Income",25,0.125,"=2+2",""]]);
  assert.deepEqual(result.percent[1],[false,false,true,false,false]);
  assert.deepEqual(result.percentDigits[1],[0,0,1,0,0]);
  assert.deepEqual(result.highlights,[{r:1,c:1},{r:1,c:2}]);
  assert.ok(result.styles.some(s=>s.r===1 && s.c===1 && s.bold && s.numFormat.includes("$")));
});

test("column repair retains interior blanks and restoring cancels an outstanding confirmation",async()=>{
  const cells=[["Name","Units"],["A",""],["B","4"],["C",""],["D","5"]];
  const {$,state,flush,writes}=await pane();
  state.scan={tables:[{cells,checks:cells,checkStatus:"complete"}]};
  $("paste").onclick();await flush();
  const gap=focusCell($,1,1);
  assert.equal($("shiftLeft").hidden,true);
  let reached=false;
  $("shiftUp").focus=()=>{reached=true;};
  gap.onkeydown({key:"Tab",shiftKey:true,preventDefault(){}});
  assert.ok(reached);
  $("shiftUp").onclick();
  assert.equal($("confidence").dataset.level,"review");
  assert.equal($("shiftPreview").children.length,4);
  $("insert").onclick();await flush();
  assert.equal($("insert").textContent,"Insert anyway");
  $("restoreGrid").onclick();
  assert.equal($("shiftPreview").hidden,true);
  assert.equal($("insert").textContent,"Insert table");
  assert.equal($("confidence").dataset.level,"ready");
  assert.equal(focusCell($,2,1).value,"4");
  focusCell($,1,1);
  $("shiftUp").onclick();
  $("insert").onclick();await flush();
  assert.equal(writes.length,0);
  $("insert").onclick();await flush();
  assert.deepEqual(structuredClone(writes[0].values),[cells[0],["A","4"],["B",""],["C","5"],["D",""]]);
});

test("repairs reject masks, stacks, copied tables, disputed blanks and pre-existing edits",async()=>{
  const cells=[["Name","Qty",""],["A","","3"]];
  const {$,state,flush,writes}=await pane();
  for (const tables of [[{cells,redacted:["0:2"]}],[{cells},{cells}],[{cells,source:"tsv"}],
       [{cells,checks:[cells[0],["A","8","3"]]}]]) {
    state.scan={tables};
    $("paste").onclick();await flush();
    focusCell($,1,1);
    $("shiftLeft").onclick();
    assert.equal($("shiftPreview").hidden,true);
  }
  state.scan={tables:[{cells,checks:cells,checkStatus:"complete"}]};
  $("paste").onclick();await flush();
  focusCell($,1,1);
  $("shiftLeft").onclick();
  assert.equal($("shiftPreview").hidden,false);
  const edit=focusCell($,1,2);
  edit.value="8";edit.oninput();await flush();
  assert.equal($("shiftPreview").hidden,true);
  assert.match($("notice").textContent,/Shift canceled/);
  focusCell($,1,1);
  $("shiftLeft").onclick();
  assert.equal($("repair").hidden,true);
  assert.equal(state.request.cells[1][2],"8");
  assert.equal(writes.length,0);
});

test("choosing a reading or changing the number format cancels the shift and its confirmation",async()=>{
  const cells=[["Line","Amount",""],["Rent","","500"]];
  const {$,state,flush,writes}=await pane();
  state.scan={tables:[{cells,checks:[cells[0],["Rent","","300"]],checkStatus:"complete"}]};
  $("paste").onclick();await flush();
  focusCell($,1,1);
  $("shiftLeft").onclick();
  $("insert").onclick();await flush();
  assert.equal($("insert").textContent,"Insert anyway");
  $("format").onchange();await flush();
  assert.equal($("insert").textContent,"Insert table");
  assert.equal($("shiftPreview").hidden,true);
  focusCell($,1,1);
  $("shiftLeft").onclick();
  assert.equal($("shiftPreview").hidden,false);
  $("reviewChoices").onclick();
  $("useVision").onclick();
  assert.equal($("repair").hidden,true);
  assert.match($("notice").textContent,/Shift canceled/);
  focusCell($,1,1);
  $("shiftLeft").onclick();
  assert.equal($("shiftPreview").hidden,true);
  assert.equal(writes.length,0);
});

test("a shift canceled during conversion cannot silently insert the original grid",async()=>{
  const {$,state,flush,writes}=await pane(), hold=deferred();
  const cells=[["Line","Amount",""],["Rent","","500"]];
  state.scan={tables:[{cells,checks:cells,checkStatus:"complete"}]};
  $("paste").onclick();await flush();
  focusCell($,1,1);
  $("shiftLeft").onclick();
  state.holdConvert=hold.promise;
  $("insert").onclick();await flush();
  $("format").onchange();
  state.holdConvert=null;
  hold.resolve();await flush();
  assert.equal(writes.length,0);
  assert.match($("notice").textContent,/Shift changed/);
});

for (const moved of [true,false]) {
test("changed conversion invalidates a shift in "+(moved ? "the shifted row" : "another row"),async()=>{
  const cells=[["Item","Cost",""],["A","","5,500"],["B","5,500",""]];
  let value=5500;
  const {$,state,writes,flush}=await pane(()=>({values:[cells[0],["A","",moved?value:5500],["B",moved?5500:value,""]],
    percent:cells.map(row=>row.map(()=>false)),reports:[clean]}));
  state.scan={tables:[{cells,checks:cells,checkStatus:"complete"}]};
  $("paste").onclick();await flush();
  focusCell($,1,1);
  $("shiftLeft").onclick();
  assert.equal($("shiftPreview").children[0].children[1].textContent,"5,500 = 5500");
  $("insert").onclick();await flush();
  value=5.5;
  $("insert").onclick();await flush();
  assert.equal(writes.length,0);
  assert.match($("notice").textContent,/preview changed/);
});
}

test("items-only image paste uses the event snapshot and rejects unavailable HTML text",async()=>{
  const {$,document,calls,flush}=await pane();
  const image={type:"image/png"};
  let reads=0;
  const file={kind:"file",type:image.type,getAsFile(){reads++;return image;}};
  const html={kind:"string",type:"text/html"};
  // If a table selection was unavailable, only the image may be used.
  const unavailable = {items:[html,file],getData:type=>type==="text/plain" ? "East\t25" : ""};
  document.onpaste({target:{},preventDefault(){},clipboardData:unavailable});
  assert.equal(reads,1);
  assert.deepEqual(calls[0],{route:"/api/read",body:image});
  await flush();
  const count=calls.length;
  document.onpaste({target:{},preventDefault(){},clipboardData:{...unavailable,items:[html]}});
  assert.match($("notice").textContent,/selection is unavailable/);
  document.onpaste({target:{},preventDefault(){},clipboardData:{items:[file,file]}});
  assert.match($("notice").textContent,/one table/);
  assert.equal(calls.length,count);
  assert.equal(reads,1);
  document.onpaste({target:{},preventDefault(){},clipboardData:{items:[file],files:[image]}});
  assert.equal(reads,1);
  assert.deepEqual(calls.at(-1),{route:"/api/read",body:image});
  await flush();
  assert.equal(calls.some(c=>c.route==="/api/clipboard"),false);
});

test("opening, editing and clearing never request a new clipboard snapshot",async()=>{
  const {document,calls,flush,$}=await pane();
  for (const target of [{isContentEditable:true},{closest:()=>true},{closest:s=>s.includes("input[type=number]")}])
    document.onpaste({target,preventDefault(){assert.fail("An editor must keep the paste event");}});
  const busy=deferred();
  const waiting=await pane(null,{ready:()=>busy.promise,watch:async()=>{}});
  assert.equal(waiting.$("paste").disabled,true);
  busy.resolve(true);
  await waiting.flush();
  assert.equal(waiting.$("paste").disabled,false);
  assert.equal(waiting.calls.length,0);
  assert.equal(calls.length,0);
  $("paste").onclick();await flush();
  $("clear").onclick();
  assert.deepEqual(calls.map(c=>c.route),["/api/clipboard","/api/convert"]);
});

test("Enter and Shift-Enter skip masked cells, Escape returns to From Clipboard without reading",async()=>{
  const {$,state,calls,flush}=await pane();
  state.scan={tables:[{...grid(),cells:[["Value"],[""],["25"]],redacted:["1:0"]}]};
  $("paste").onclick();await flush();
  const inputs=Array.from($("grid").tBodies[0].rows,r=>r.cells[1].firstChild);
  const moves=[];
  inputs.forEach((node,i)=>node.focus=()=>moves.push(i));
  $("paste").focus=()=>moves.push("paste");
  const enter={key:"Enter",preventDefault(){}};
  inputs[0].onkeydown({...enter,isComposing:true});
  inputs[0].onkeydown(enter);
  inputs[2].onkeydown({...enter,shiftKey:true});
  inputs[0].onkeydown({...enter,key:"Escape"});
  assert.deepEqual(moves,[2,0,"paste"]);
  assert.equal(inputs[1].readOnly,true);
  assert.equal(calls.length,2);
});

test("dropping multiple tables lets you revisit the same disputed cell without writing",async()=>{
  const {$,state,document,writes,calls,flush}=await pane();
  const cells=[["Month","Revenue"],["April","101"],["May","202"]];
  state.scan={tables:[grid(),{cells,checks:[cells[0],["April","109"],["May","203"]]}]};
  const image={type:"image/png"};
  document.ondrop({dataTransfer:{files:[image]},preventDefault(){}});
  await flush();
  const pick=i=>$("tablePicker").onchange({target:{value:String(i)}});
  pick(1);await flush();
  $("reviewChoices").onclick();
  assert.match($("difference").textContent,/B2 .*1 of 2/);
  $("next").onclick();
  assert.match($("cellContext").textContent,/May .*Revenue/);
  pick(0);await flush();
  assert.equal($("compare").hidden,true);
  pick(1);await flush();
  assert.match($("difference").textContent,/B3 .*2 of 2/);
  $("previous").onclick();
  assert.match($("difference").textContent,/B2 .*1 of 2/);
  assert.equal(writes.length,0);
  assert.deepEqual(calls.filter(c=>c.route!=="/api/convert"),[{route:"/api/read",body:image}]);
});

test("column cues identify conflicting header years without flagging adjacent amounts",async()=>{
  const {$,state,flush,toggle,writes}=await pane();
  const cells=[["Year","2025","2024"],["Income","118","115"],["Costs","92","90"]];
  const checks=structuredClone(cells);
  checks[0][2]="2021";
  state.scan={tables:[{cells,checks,checkStatus:"complete"}]};
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  const headings=$("grid").tHead.rows[0].cells;
  assert.ok(headings[3].classList.contains("checkColumn"));
  assert.ok(!headings[2].classList.contains("checkColumn"));
  assert.equal(writes.length,0);
});

test("conflicting figures come first and both kinds of warning stay reachable",async()=>{
  const {$,state,writes,flush,toggle}=await pane();
  const cells=[["Product","Amount"],["Tools","350"]];
  state.scan={tables:[{cells,checks:[["Product","Amount"],["Toois","850"]],
    checkStatus:"complete",decisions:{
      "1:0":{value:"Tools",uncertain:true,reason:"Readings differ.",passes:2},
      "1:1":{value:"350",uncertain:true,reason:"Different digits.",passes:2}
    }}]};
  toggle("autoInsert");
  $("paste").onclick();
  await flush();await flush();
  const [,label,figure]=$("grid").tBodies[0].rows[1].cells;
  assert.equal(writes.length,0);
  assert.ok(label.classList.contains("flag") && !label.classList.contains("critical"));
  assert.ok(figure.classList.contains("flag") && figure.classList.contains("critical"));
  assert.match($("hint").textContent,/red figures first.*Orange/);
  $("reviewChoices").onclick();
  assert.match($("difference").textContent,/B2 .*1 of 2/);
  assert.match($("decisionReason").textContent,/Check first/);
  $("next").onclick();
  assert.match($("difference").textContent,/A2 .*2 of 2/);
  assert.equal($("difference").classList.contains("critical"),false);
  $("previous").onclick();
  $("useVision").onclick();
  await flush();
  assert.ok(!figure.classList.contains("critical") && !figure.classList.contains("flag"));
  assert.match($("difference").textContent,/A2 .*1 of 1/);
  assert.equal(writes.length,0);
});

test("a missing second pass keeps figures marked through a confirmed insert", async()=>{
  for (const status of ["unavailable","estimated"]) {
    const {$,state,writes,toggle,flush}=await pane();
    state.scan={tables:[{cells:[["Item","Due"],["Cash","(17)"],["Land","100"]],
      checkStatus:status,redacted:["2:1"]}]};
    toggle("autoInsert");
    $("paste").onclick();
    await flush(); await flush();
    assert.equal(writes.length,0);
    const rows=$("grid").tBodies[0].rows;
    assert.ok(rows[1].cells[2].classList.contains("flag"));
    assert.ok(!rows[1].cells[1].classList.contains("flag"));
    assert.ok(!rows[2].cells[2].classList.contains("flag"));
    assert.match($("checked").textContent,/Second reading unavailable/);
    assert.ok($("choicesBar").hidden);
    $("insert").onclick(); await flush();
    assert.equal(writes.length,0);
    assert.equal($("insert").textContent,"Insert anyway");
    $("insert").onclick(); await flush();
    assert.deepEqual(Array.from(writes[0].highlights,h=>[h.r,h.c]),[[1,1]]);
  }
});

test("partial OCR marks only unchecked numbers and asks before a manual write",async()=>{
  const {$,state,writes,toggle,flush}=await pane();
  const cells=[["Item","Due"],["Rent","500"],["Cash","(17)"],["Fee","0"],["Land","42"]];
  state.scan={tables:[{cells,checkStatus:"partial",redacted:["4:1"],
    checks:[cells[0],cells[1],[null,null],["Fee",null],["Land",""]]}]};
  toggle("autoInsert");
  $("paste").onclick(); await flush(); await flush();
  const rows=$("grid").tBodies[0].rows;
  assert.equal(writes.length,0);
  assert.match($("checked").textContent,/3 cells lack a second reading.*orange.*Dotted/);
  assert.ok($("choicesBar").hidden);
  assert.ok(rows[2].cells[1].classList.contains("unchecked"));
  for (const [i,row] of rows.entries()) assert.equal(row.cells[2].classList.contains("flag"),i===2 || i===3);
  $("insert").onclick(); await flush();
  assert.equal(writes.length,0);
  assert.match($("notice").textContent,/only one reading.*Insert anyway/);
  $("insert").onclick(); await flush();
  assert.deepEqual(structuredClone(writes[0].highlights),[{r:2,c:1},{r:3,c:1}]);
  assert.equal(writes[0].values[4][1],"");
});

test("a numbered caption stays dotted without clearing unchecked figures or layout review",async()=>{
  const {$,state,flush,writes,toggle}=await pane();
  const cells=[["Schedule 4. Annual costs",""],["2023",""],["USD 45",""],["Total as printed $85",""],
    ["Item","Amount"],["Rental cost 2","15"],["Line item 3",""]];
  state.scan={tables:[{cells,recovered:true,layoutWarning:true,reviewRow:5,checkStatus:"partial",
    checks:cells.map((row,r)=>r===4 ? row : [null,null])}]};
  toggle("autoInsert");
  $("paste").onclick(); await flush(); await flush();
  const rows=$("grid").tBodies[0].rows;
  assert.ok(rows[0].cells[1].classList.contains("unchecked"));
  assert.ok(!rows[0].cells[1].classList.contains("flag"));
  for (const i of [1,2,3,5,6]) assert.ok(rows[i].cells[1].classList.contains("flag"));
  assert.ok(rows[5].cells[2].classList.contains("flag"));
  assert.equal($("confidence").dataset.level,"review");
  $("insert").onclick(); await flush();
  assert.equal(writes.length,0);
  assert.equal($("insert").textContent,"Insert anyway");
});

test("direct cells need no OCR check or highlight",async()=>{
  for (const source of ["tsv","html","pdf"]) {
    const {$,state,writes,flush}=await pane();
    state.scan={tables:[{...grid(),source,checkStatus:"direct"}]};
    $("paste").onclick(); await flush();
    assert.ok(!$("grid").tBodies[0].rows[1].cells[2].classList.contains("flag"));
    $("insert").onclick(); await flush();
    assert.equal(writes.length,1);
    assert.ok(!writes[0].highlights?.length);
  }
});

for (const checkStatus of ["unavailable","partial"]) {
test("editing an unverified figure clears only its own flag when checks are "+checkStatus, async()=>{
  const {$,state,flush,writes}=await pane();
  const cells=[["Item","Due"],["Cash","200"],["Land","100"]];
  const checks=checkStatus==="partial" ? [cells[0],["Cash",null],["Land",null]] : undefined;
  state.scan={tables:[{cells,checkStatus,checks}]};
  $("paste").onclick();
  await flush(); await flush();
  const rows=$("grid").tBodies[0].rows;
  const cell=rows[1].cells[2];
  cell.firstChild.value="220";
  cell.firstChild.oninput();
  await flush();
  assert.ok(!cell.classList.contains("flag"));
  assert.equal(cell.classList.contains("unchecked"),checkStatus==="partial");
  assert.ok(rows[2].cells[2].classList.contains("flag"));
  $("insert").onclick(); await flush();
  assert.equal(writes.length,0);
  $("insert").onclick(); await flush();
  assert.deepEqual(structuredClone(writes[0].highlights),[{r:2,c:1}]);
});
}

test("column review narrows the queue without accepting other figures or labels",async()=>{
  const {$,state,flush,toggle,writes}=await pane();
  const cells=[["Year","2025","2024"],["Sales","40","30"],["Costs","25","21"],["Net","15","9"]];
  const checks=structuredClone(cells);
  const decisions={};
  for (const [r,c,v] of [[1,0,"Sale"],[1,2,"80"],[2,2,"24"],[3,2,"8"],[2,1,"23"]]) {
    checks[r][c]=v;
    decisions[r+":"+c]={value:cells[r][c],uncertain:true,reason:"Check reading.",passes:2};
  }
  state.scan={tables:[{cells,checks,checkStatus:"complete",decisions}]};
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  const jump=$("reviewColumn");
  assert.equal(jump.textContent,"Review column C (3)");
  assert.ok($("grid").tHead.rows[0].cells[3].classList.contains("checkColumn"));
  jump.onclick();
  assert.match($("difference").textContent,/C2 .*1 of 3/);
  assert.ok($("keepRemaining").hidden);
  assert.equal(jump.textContent,"Show all choices");
  jump.onclick();
  assert.match($("difference").textContent,/1 of 5/);
  jump.onclick();
  for (const row of [2,3,4]) {
    assert.ok($("difference").textContent.startsWith("C"+row));
    $("useVision").onclick();
    await flush();
  }
  assert.equal(jump.hidden,true);
  assert.match($("difference").textContent,/B3 .*1 of 2/);
  assert.equal(writes.length,0);
});

test("repeated measured borders can resolve exact amounts but never authorize insertion",async()=>{
  async function check(change,resolve) {
    const cells=[["Item","Amount"],["Sales","45"],["Costs","(34)"]];
    const checks=[cells[0],["Sales","| 45"],["Costs","| (34)"]];
    const decisions={};
    for (const r of [1,2]) decisions[r+":1"]={
      value:cells[r][1], uncertain:true, passes:2, reason:"Readings differ.", detachedRule:checks[r][1]
    };
    const values=[cells[0],["Sales",45],["Costs",-34]];
    const report={...clean};
    const table={cells,checks,decisions,checkStatus:"complete"};
    change(decisions["1:1"],decisions["2:1"],table,values,report);
    const {$,state,writes,toggle,flush}=await pane(()=>({
      values,percent:values.map(row=>row.map(()=>false)),reports:[report]
    }));
    state.scan={tables:[table]};
    toggle("autoInsert");
    $("paste").onclick();
    await flush();await flush();
    assert.equal(writes.length,0);
    const rows=$("grid").tBodies[0].rows;
    for (const r of [1,2])
      assert.equal(rows[r].cells[2].classList.contains("flag"),!resolve,String(change));
    if (resolve) {
      assert.match($("confidence").textContent,/alignment/);
      $("resolvedChoices").onclick();
      assert.equal($("tessText").textContent,checks[1][1]);
    }
  }
  await check(()=>{},true);
  for (const change of [
    a=>{delete a.detachedRule;}, a=>{a.detachedRule="| 46";}, a=>{a.reviewConflict=true;},
    a=>{a.targetedRetry=true;}, a=>{a.previousCheck="145";}, a=>{a.crossCheck="145";},
    a=>{a.contested=true;}, a=>{a.reviewRepeat="145";}, (a,b,t)=>{t.layoutWarning=true;},
    (a,b,t)=>{b.detachedRule=t.checks[2][1]="(34) |";},
    (a,b,t)=>{b.detachedRule=t.checks[2][1]="| 34";},
    (a,b,t)=>{b.detachedRule=t.checks[2][1]="|(34)";},
    (a,b,t,v)=>{v[2][1]=34;}, (a,b,t,v,q)=>{q.scaleRisk=[[2,1]];}
  ]) await check(change,false);
});

test("a detached border needs an exact repeat and unambiguous precision or grouping",async()=>{
  for (const [amount,value,resolve,change] of [
    ["14,889,039",14889039,true],["4.9118",4.9118,true],["12.345678",12.345678,true],
    ["14,889",14889,false],["14.889",14.889,false],["1,23,456",123456,false],
    ["4.9118",49118,false],["4.9118",-4.9118,false],["4.9118","4.9118",false],
    ["4.9118",4.9118,false,d=>{delete d.cropRepeat;}],
    ["4.9118",4.9118,false,d=>{d.crossCheck="4.9119";}],
    ["4.9118",4.9118,false,d=>{d.contested=true;}],
    ["4.9118",4.9118,false,d=>{d.reviewConflict=true;}],
    ["4.9118",4.9118,false,d=>{d.previousCheck="14.9118";}],
    ["4.9118",4.9118,false,(_,t)=>{t.checks[1][1]="|4.9118";}],
    ["4.9118",4.9118,false,(_,t)=>{t.checks[1][1]="| 4.9119";}],
    ["4.9118",4.9118,false,(_,t)=>{t.layoutWarning=true;}],
    ["4.9118",4.9118,false,(_,t)=>{t.checkStatus="partial";}],
    ["4.9118",4.9118,false,(_,t,p)=>{p.percent[1][1]=true;}],
    ["4.9118",4.9118,false,(_,t,p)=>{p.reports[0].scaleRisk=[[1,1]];}]
  ]) {
    const cells=[["Item","Amount"],["Sales",amount]];
    const decision={value:amount,cropRepeat:amount,passes:3,uncertain:true,reason:"Crop differs."};
    const table={cells,checks:[cells[0],["Sales","| "+amount]],checkStatus:"complete",decisions:{"1:1":decision}};
    const payload={values:[cells[0],["Sales",value]],percent:cells.map(row=>row.map(()=>false)),reports:[{...clean}]};
    change?.(decision,table,payload);
    const {$,state,writes,toggle,flush}=await pane(()=>structuredClone(payload));
    state.scan={tables:[table]};
    toggle("autoInsert");
    $("paste").onclick();
    await flush();await flush();
    assert.equal(writes.length,0);
    assert.equal($("grid").tBodies[0].rows[1].cells[2].classList.contains("flag"),!resolve,amount+" "+change);
    if (resolve) {
      assert.match($("confidence").textContent,/alignment/);
      $("resolvedChoices").onclick();
      assert.equal($("tessText").textContent,table.checks[1][1]);
    }
  }
});

test("comparing separator scales previews both locales without selecting a format or inserting",async()=>{
  const {$,state,writes,calls,toggle,flush}=await pane(body=>{
    const {cells,numbers}=JSON.parse(body);
    if (numbers==="automatic") return {values:cells,reports:[{...clean,ambiguous:[[1,1],[2,1]],groupingReview:[[1,1]]}]};
    assert.deepEqual(cells,[["(6,325)"],["1.234%"]]);
    return {values:numbers==="us" ? [[-6325],[.01234]] : [[-6.325],[12.34]],percent:[[false],[true]]};
  });
  state.scan={tables:[{source:"tsv",cells:[["Line","Amount"],["Cost","(6,325)"],["Rate","1.234%"]]}]};
  toggle("autoInsert");
  $("paste").onclick(); await flush();
  assert.equal(calls.length,2);
  assert.equal($("compareFormats").hidden,false);
  await $("compareFormats").onclick();
  assert.deepEqual(calls.slice(2).map(c=>JSON.parse(c.body).numbers),["us","italian"]);
  const rows=$("formatRows").rows;
  assert.deepEqual(rows[0].cells.map(cell=>cell.textContent),["B2 · (6,325)","-6325","-6.325"]);
  assert.deepEqual(rows[1].cells.map(cell=>cell.textContent),["B3 · 1.234%","1.234%","1234%"]);
  assert.ok($("applyColumn").hidden);
  assert.equal($("format").value,"automatic");
  assert.equal($("grid").tBodies[0].rows[1].cells[2].firstChild.value,"(6,325)");
  assert.equal($("confidence").dataset.level,"review");
  assert.equal(writes.length,0);
  $("clear").onclick();
  assert.equal($("formatRows").rows.length,0);
  assert.equal($("formatExamples").hidden,true);
});

test("a late comparison cannot reappear after changing formats",async()=>{
  const {$,state,flush,writes}=await pane();
  state.scan={tables:[grid("1,234")]};
  state.reports=[{...clean,ambiguous:[[1,1]]}];
  $("paste").onclick(); await flush();
  const hold=deferred();
  state.holdConvert=hold.promise;
  const preview=$("compareFormats").onclick();
  const signal=state.signals.at(-1);
  state.holdConvert=null;
  state.reports=[clean];
  $("format").value="us"; $("format").onchange(); await flush();
  assert.ok(signal.aborted);
  hold.resolve(); await preview;
  assert.equal($("formatExamples").hidden,true);
  assert.equal($("compareFormats").hidden,true);
  assert.equal($("formatRows").rows.length,0);
  assert.equal(writes.length,0);
});

test("separator previews reflect converted percentages and leave raw text editable",async()=>{
  const {$,state,writes,toggle,flush}=await pane(()=>({
    values:[["Item","Amount"],["Sales",.073]],percent:[[false,false],[false,true]],
    reports:[{...clean,groupingReview:[[1,1]]}]
  }));
  state.scan={tables:[grid("7. 3%")]};
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  assert.match($("totals").textContent,/7\. 3% → 7\.3%/);
  assert.equal($("grid").tBodies[0].rows[1].cells[2].firstChild.value,"7. 3%");
  assert.equal(writes.length,0);
});

// The real converter is exercised separately. Here simulate only the two
// interpretations of a simple comma + three digits, and record the request.
async function columnPane(cells,report) {
  const ui=await pane(body=>{
    const {cells,numbers,confirmedFormats=[],blockHeights}=JSON.parse(body);
    const values=structuredClone(cells);
    const number=(s,mode)=>Number(s.replace(",",mode==="us" ? "" : "."));
    if (numbers!=="automatic") {
      for (const row of values) row[0]=number(row[0],numbers);
    } else if (!ui.state.ignoreChoices) {
      for (const [r,c,mode] of confirmedFormats) values[r][c]=number(cells[r][c],mode);
    }
    const reports=blockHeights ? [clean,report] : [report];
    return {values,percent:cells.map(row=>row.map(()=>false)),reports};
  });
  ui.state.scan={tables:[{cells,checks:structuredClone(cells),checkStatus:"complete"}]};
  return ui;
}
function chooseFormat($,mode) {
  $("columnMode").value=mode;
  $("columnMode").onchange();
  assert.equal($("applyColumn").disabled,false);
  assert.equal($("insert").disabled,true);
  $("applyColumn").onclick();
}

test("column format previews every affected cell, resets, and never writes on Apply",async()=>{
  const cells=[["Line","Amount","Other"],...Array.from({length:7},(_,i)=>["Row "+i,(i+1)+",234","3,824"])];
  const ui=await columnPane(cells,{...clean,ambiguous:[...cells.slice(1).map((_,i)=>[i+1,1]),[1,2]]});
  const {$,state,flush,writes,toggle}=ui;
  toggle("autoInsert");
  $("paste").onclick(); await flush();
  await $("compareFormats").onclick();
  assert.equal($("formatRows").rows.length,7);
  assert.match($("formatStatus").textContent,/1,000×/);
  assert.deepEqual($("formatRows").rows[6].cells.map(c=>c.textContent),["B8 · 7,234","7234","7.234"]);
  assert.equal($("applyColumn").disabled,true);
  $("formatColumn").value="2"; await $("formatColumn").onchange();
  assert.equal($("formatRows").rows.length,1);
  chooseFormat($,"italian"); await flush();
  assert.deepEqual(state.request.confirmedFormats,[[1,2,"italian"]]);
  assert.match($("columnSummary").textContent,/C · European/);
  assert.equal(state.payload.values[1][2],3.824);
  assert.equal(state.payload.values[1][1],"1,234");
  assert.equal(state.request.numbers,"automatic");
  assert.equal(writes.length,0);
  $("resetColumns").onclick(); await flush();
  assert.ok($("columnChoices").hidden);
  assert.equal(state.request.confirmedFormats,undefined);
  await $("compareFormats").onclick();
  chooseFormat($,"us"); await flush();
  assert.equal(state.request.confirmedFormats.length,7);
  assert.deepEqual(state.request.cells,cells);
  assert.equal(writes.length,0);
  $("insert").onclick(); await flush();
  assert.equal(writes.length,1);
  assert.deepEqual(writes[0].values[7],["Row 6",7234,"3,824"]);
  assert.equal($("grid").tBodies[0].rows[7].cells[2].firstChild.value,"7,234");
});

test("column choices preserve stacked spacers, masks, disputed digits and other warnings",async()=>{
  const cells=[["Item","Amount"],["A","5,634"],["B","3,789"],["C","4,820"],["D","5,890"]];
  const {$,state,writes,flush,toggle}=await columnPane(cells,{...clean,groupingReview:[[1,1],[2,1],[3,1],[4,1]],scaleRisk:[[4,1]]});
  const table=state.scan.tables[0];
  table.redacted=["2:1"];
  table.checks[3][1]="4,920";
  state.scan.tables.unshift(grid("2,676"));
  $("paste").onclick(); await flush();
  toggle("stack"); await flush();
  $("tablePicker").onchange({target:{value:"1"}});
  await $("compareFormats").onclick();
  assert.equal($("formatRows").rows.length,1);
  chooseFormat($,"us"); await flush();
  assert.deepEqual(state.request.confirmedFormats,[[4,1,"us"]]);
  assert.deepEqual(state.request.blockHeights,[2,5]);
  assert.deepEqual(state.request.redacted,[[],["2:1"]]);
  assert.deepEqual(state.payload.values.slice(1),[["Sales","2,676"],["",""],["Item","Amount"],
    ["A",5634],["B",""],["C","4,820"],["D","5,890"]]);
  assert.match($("totals").textContent,/Check separators.*1,000×/);
  assert.ok($("grid").tBodies[0].rows[3].cells[2].classList.contains("flag"));
  $("insert").onclick(); await flush();
  assert.equal(writes.length,0);
  assert.equal($("insert").textContent,"Insert anyway");
  $("resetColumns").onclick(); await flush();
  assert.notEqual($("insert").textContent,"Insert anyway");
  assert.equal(state.request.confirmedFormats,undefined);
});

test("column choices reject stale previews and silently ignored overrides",async()=>{
  const {$,state,writes,flush}=await columnPane([["Item","Amount"],["A","5,634"],["B","5,119"]],
    {...clean,ambiguous:[[1,1],[2,1]]});
  $("paste").onclick(); await flush();
  await $("compareFormats").onclick();
  const stale=$("applyColumn").onclick;
  const input=$("grid").tBodies[0].rows[1].cells[2].firstChild;
  input.value="9,999"; input.oninput(); await flush();
  $("columnMode").value="us"; stale(); await flush();
  assert.equal(state.request.confirmedFormats,undefined);
  await $("compareFormats").onclick();
  assert.equal($("formatRows").rows.length,1);
  state.ignoreChoices=true;
  chooseFormat($,"us"); await flush();
  assert.match($("confidence").textContent,/Reset column formats/);
  $("insert").onclick(); await flush();
  assert.equal(writes.length,0);
  assert.match($("notice").textContent,/Reset column formats/);
  $("format").value="text"; $("format").onchange(); await flush();
  assert.equal(state.request.confirmedFormats,undefined);
  assert.equal($("columnChoices").hidden,true);
});

test("editing a neighbor resets stale choices before the converter infers a new locale",async()=>{
  const {$,state,flush,writes}=await columnPane([["Item","Amount"],["A","5,634"],["B","6,482"]],
    {...clean,ambiguous:[[1,1],[2,1]]});
  $("paste").onclick(); await flush();
  await $("compareFormats").onclick();
  chooseFormat($,"us"); await flush();
  assert.equal(state.request.confirmedFormats.length,2);
  const input=$("grid").tBodies[0].rows[2].cells[2].firstChild;
  input.value="123,123.45"; input.oninput(); await flush();
  assert.equal(state.request.confirmedFormats,undefined);
  assert.match($("notice").textContent,/Column formats reset/);
  assert.equal($("columnChoices").hidden,true);
  assert.equal(writes.length,0);
});

test("warnings outside the column action still have a read-only comparison",async()=>{
  const {$,state,flush,writes}=await columnPane([["Item","Amount"],["A","5,634"],["B","3,824"]],
    {...clean,ambiguous:[[1,1],[2,1]]});
  state.scan.tables[0].checks[2][1]="3,821";
  $("paste").onclick(); await flush();
  await $("compareFormats").onclick();
  assert.equal($("formatRows").rows.length,1);
  assert.equal($("applyColumn").hidden,false);
  $("formatColumn").value="others"; await $("formatColumn").onchange();
  assert.equal($("formatRows").rows[0].cells[0].textContent,"B3 · 3,824");
  assert.equal($("applyColumn").hidden,true);
  assert.equal($("columnMode").disabled,true);
  assert.equal($("applyColumn").onclick,null);
  assert.equal(writes.length,0);
});
