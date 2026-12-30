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

async function headings({$,state,writes,flush},cells) {
  const options=[];
  if ($("fixHeadings").hidden) return options;
  const positions=[0,-1];
  for (const position of positions) {
    const add=position>=0;
    $("fixHeadings").onclick();
    assert.equal($("insert").disabled,true);
    if (add && !$("headingText").disabled) {
      if (process.argv.includes("--all-rows")) {
        const target=$("headingRow");
        if (!position) {
          const end=Number(target.max);
          assert.ok(end>=1 && end<=cells.length);
          for (let i=1;i<end;i++) positions.push(i);
        }
        target.value=String(position+1);
        target.oninput();
      }
      $("headingText").value="Sample heading";
      $("headingText").oninput();
      assert.equal($("addHeadingRow").disabled,false);
    }
    const button=$(add ? "addHeadingRow" : "removeHeadingRow");
    if (button.hidden || button.disabled) {
      $("fixHeadings").onclick();
      continue;
    }
    const row=add ? position : Number(button.textContent.match(/\d+$/)[0])-1;
    if (!add) assert.ok(cells[row].every(v=>v===""));
    button.onclick();
    assert.ok($("headingAnchors").children.length);
    $("insert").onclick(); await flush();
    assert.equal(writes.length,0);
    assert.equal($("insert").textContent,"Insert anyway");
    $("insert").onclick(); await flush();
    assert.equal(writes.length,1,$("notice").textContent);
    const output=structuredClone(writes.pop());
    for (const field of ["values","percent","percentDigits"]) {
      if (!state.payload[field]) continue;
      const expected=structuredClone(state.payload[field]);
      if (add) {
        const extra=Array(cells[0].length).fill(field==="values" ? "" : field==="percent" ? false : 0);
        if (field==="values") extra[0]="Sample heading";
        expected.splice(row,0,extra);
      } else expected.splice(row,1);
      assert.deepEqual(output[field],expected);
    }
    for (const field of ["highlights","styles","generalFormats"]) {
      const expected=structuredClone(state.payload[field]||[]).filter(s=>add || s.r!==row);
      for (const item of expected) if (item.r>=row) item.r+=add ? 1 : -1;
      assert.deepEqual(output[field]||[],expected);
    }
    options.push({add,row});
    $("restoreGrid").onclick();
    assert.equal($("headingPanel").hidden,true);
    assert.deepEqual(state.request.cells,cells);
  }
  return options;
}

async function inspect(record,checkHeadings) {
  if (!record.automatic || record.result.tables.length!==1) return [];
  const {state,writes,flush,toggle,$}=await pane(()=>structuredClone(record.automatic.payload));
  toggle("formatting");
  state.scan=record.result;
  $("paste").onclick();
  await flush(); await flush();
  const cells=record.automatic.request.cells;
  assert.deepEqual(state.request.cells,cells);
  if (checkHeadings) return headings({$,state,writes,flush},cells);
  if ($("repair").hidden) return [];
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
      const options=await inspect(record,process.argv.includes("--headings"));
      console.log(JSON.stringify({group,key:name.slice(0,-5),options}));
    }
  }
}
main(resolve(process.argv[2])).catch(e=>{console.error(e);process.exitCode=1;});
