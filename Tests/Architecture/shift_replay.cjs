// Exercise the real preview and confirmation handlers against saved OCR output.
// This script never reads references. Excel and the local converter are mocks.
const {readFileSync,readdirSync}=require("node:fs");
const {join,resolve}=require("node:path");
const assert=require("node:assert/strict");
const {pane}=require("../../Pane/test_pane.js");

function verify(raw, output, r, c, up) {
  // Independently model removal of one blank, followed by appending it.
  for (const field of ["values","percent","percentDigits"]) {
    if (!raw[field]) continue;
    const expected=structuredClone(raw[field]);
    if (up) {
      const col=expected.map(row=>row[c]);
      col.push(...col.splice(r,1));
      expected.forEach((row,i)=>row[c]=col[i]);
    } else expected[r].push(...expected[r].splice(c,1));
    assert.deepEqual(structuredClone(output[field]),expected);
  }
  for (const field of ["styles","generalFormats","highlights"]) {
    const expected=structuredClone(raw[field]||[]);
    for (const item of expected) {
      if (up && item.c===c && item.r>=r) item.r=item.r===r ? raw.values.length-1 : item.r-1;
      if (!up && item.r===r && item.c>=c) item.c=item.c===c ? raw.values[r].length-1 : item.c-1;
    }
    assert.deepEqual(structuredClone(output[field]||[]),expected);
  }
}

async function inspect(record) {
  if (!record.automatic || record.result.tables.length!==1) return [];
  const {state,writes,flush,toggle,$}=await pane(()=>structuredClone(record.automatic.payload));
  toggle("formatting");
  state.scan=record.result;
  $("paste").onclick();
  await flush(); await flush();
  if ($("repair").hidden) return [];
  const cells=record.automatic.request.cells;
  assert.deepEqual(state.request.cells,cells);
  const options=[];
  for (let r=0;r<cells.length;r++) for (let c=0;c<cells[r].length;c++) {
    if (cells[r][c]!=="") continue;
    const input=$("grid").tBodies[0].rows[r].cells[c+1].firstChild;
    input.select=()=>{};
    input.onfocus();
    for (const up of [false,true]) {
      const button=$(up?"shiftUp":"shiftLeft");
      if ($("shiftActions").hidden || button.hidden) continue;
      button.onclick();
      assert.equal($("shiftPreview").hidden,false);
      $("insert").onclick(); await flush();
      assert.equal(writes.length,0);
      assert.equal($("insert").textContent,"Insert anyway");
      $("insert").onclick(); await flush();
      assert.equal(writes.length,1,$("notice").textContent);
      verify(state.payload,writes.pop(),r,c,up);
      options.push([r,c,Number(up)]);
      $("restoreGrid").onclick();
      assert.equal($("shiftPreview").hidden,true);
      assert.deepEqual(state.request.cells,cells);
    }
  }
  return options;
}

async function main(root) {
  for (const group of readdirSync(root).filter(s=>s.endsWith("-test")).sort()) {
    const folder=join(root,group,"outputs");
    for (const name of readdirSync(folder).filter(s=>s.endsWith(".json")).sort()) {
      const record=JSON.parse(readFileSync(join(folder,name),"utf8"));
      const options=await inspect(record);
      console.log(JSON.stringify({group,key:name.slice(0,-5),options}));
    }
  }
}
main(resolve(process.argv[2])).catch(e=>{console.error(e);process.exitCode=1;});
