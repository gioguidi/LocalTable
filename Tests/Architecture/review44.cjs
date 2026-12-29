// Navigate an archived OCR preview without providing references, a clipboard or Excel.
const {readFileSync,readdirSync}=require("node:fs");
const {join,resolve}=require("node:path");
const assert=require("node:assert/strict");
const {pane}=require("../../Pane/test_pane.js");

async function inspect(record) {
  const count={tables:0,locations:0,filters:0,grouped:0,keep:0};
  if (!record.automatic) return count;
  const {state,writes,flush,toggle,$}=await pane(()=>structuredClone(record.automatic.payload));
  state.scan=record.result;
  $("paste").onclick();
  await flush(); await flush();
  if (record.result.tables.length>1) { toggle("stack"); await flush(); }
  assert.ok(state.payload);
  assert.deepEqual(JSON.parse(JSON.stringify(state.request.cells)),record.automatic.request.cells);
  for (const [index] of record.result.tables.entries()) {
    if (index) {
      $("tablePicker").onchange({target:{value:String(index)}});
      await flush();
    }
    const n=parseInt($("summary").textContent,10);
    if (!n) continue;
    count.tables++;
    $("reviewChoices").onclick();
    const seen=new Set(), groups=new Set();
    for (let i=0;i<n;i++) {
      const current=$("difference").textContent.split(" ")[0];
      assert.ok(current && !seen.has(current));
      seen.add(current);
      count.locations++;
      if (!$("acceptChoice").hidden) count.keep++;
      if (!$("reviewPattern").hidden) {
        count.grouped++;
        groups.add($("reviewPattern").value);
      }
      $("next").onclick();
    }
    count.filters+=groups.size;
    $("reviewChoices").onclick();
  }
  assert.equal(writes.length,0);
  return count;
}

async function main(root) {
  let total=0;
  console.log("group,case,tables,locations,filters,grouped,keep");
  for (const group of readdirSync(root).filter(s=>s.endsWith("-test")).sort()) {
    const folder=join(root,group,"outputs");
    for (const name of readdirSync(folder).filter(s=>s.endsWith(".json")).sort()) {
      const record=JSON.parse(readFileSync(join(folder,name),"utf8"));
      const counts=await inspect(record);
      const key=name.slice(0,-5);
      assert.match(key,/^[a-zA-Z0-9._-]+$/);
      console.log([group,key,...Object.values(counts)].join(","));
      total++;
    }
  }
  assert.ok(total);
}

main(resolve(process.argv[2])).catch(e=>{console.error(e);process.exitCode=1;});
