// Developer diagnostic. Simulate explicit choices on a saved result.
// No references, clipboard, or Excel instance are available to this code.
const assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const {execFileSync}=require("node:child_process");
const {join}=require("node:path");
const {pane}=require("../../Pane/test_pane.js");
const [python,root]=process.argv.slice(2);

function convert(body) {
  const cmd=["-IBS",join(__dirname,"../PublicFilings/benchmark.py"),"--root",root,"--convert"];
  const data=JSON.parse(execFileSync(python,cmd,{input:body,maxBuffer:4*1024*1024}));
  if (data.error) throw Error(data.error);
  return data;
}

async function preview(scan,mode) {
  const {$,state,flush,toggle,writes}=await pane(convert);
  state.scan=scan;
  $("paste").onclick();
  await flush();
  if (scan.tables.length>1) {
    toggle("stack");
    await flush();
  }
  assert.ok(state.payload);
  if (mode==="join") {
    if ($("continuousOption").hidden) return;
    toggle("continuous");
    $("insert").onclick(); await flush();
    assert.equal(writes.length,0);
    assert.equal($("insert").textContent,"Insert anyway");
    $("insert").onclick(); await flush();
    assert.equal(writes.length,1);
    return {actions:1,payload:writes[0]};
  }
  let actions=0, last;
  for (let i=0;i<scan.tables.length;i++) {
    if (i) {
      $("tablePicker").onchange({target:{value:String(i)}});
      await flush();
    }
    const tried=new Set();
    while (!$("compareFormats").hidden) {
      await $("compareFormats").onclick();
      let applied=false;
      if (!$("columnOptions").hidden) {
        const select=$("formatColumn");
        for (const {value} of select.children) {
          if (value==="others" || tried.has(value)) continue;
          tried.add(value);
          if (select.value!==value) {
            select.value=value;
            await select.onchange();
          }
          if ($("applyColumn").hidden) continue;
          $("columnMode").value=mode;
          $("columnMode").onchange();
          assert.equal($("applyColumn").disabled,false);
          $("applyColumn").onclick();
          await flush();
          assert.equal(writes.length,0);
          assert.ok(state.request.confirmedFormats?.length);
          assert.doesNotMatch($("confidence").textContent,/Reset column formats/);
          actions++;
          // A later read-only comparison also calls the converter. Keep
          // the full-table result from the last successful Apply.
          last={actions,cells:state.request.confirmedFormats,payload:state.payload};
          applied=true;
          break;
        }
      }
      if (!applied) {
        await $("compareFormats").onclick();
        break;
      }
    }
  }
  return last;
}

async function main() {
  const scan=JSON.parse(readFileSync(0,"utf8"));
  const out={};
  for (const key of ["us","italian","join"]) out[key]=await preview(scan,key);
  process.stdout.write(JSON.stringify(out));
}

main().catch(error=>{console.error(error.message);process.exitCode=1;});
