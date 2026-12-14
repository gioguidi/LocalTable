// Feed only the OCR result into the real pane handlers and typed converter.
// The host stub counts attempts to insert. It never opens a workbook.
const {readFileSync} = require("node:fs");
const {execFileSync} = require("node:child_process");
const {join} = require("node:path");
const {pane} = require("../../Pane/test_pane.js");
const [python, root] = process.argv.slice(2);

async function replay(scan, mode) {
  let failure;
  const {state, writes, toggle, flush, $} = await pane(body => {
    try {
      const args = ["-I", "-B", "-S", join(__dirname, "benchmark.py"), "--root", root, "--convert"];
      const data = JSON.parse(execFileSync(python, args, {input:body, maxBuffer:4*1024*1024}));
      if (data.error) throw Error(data.error);
      return data;
    } catch (error) {
      failure = error;
      throw error;
    }
  });
  $("format").value = mode;
  state.scan = scan;
  toggle("autoInsert");
  $("paste").onclick();
  await flush();
  await flush();
  if (failure) throw failure;
  if (!state.payload) throw Error("Missing conversion. " + $("notice").textContent);
  const result = {request:state.request, payload:state.payload, level:$("confidence").dataset.level,
                  notice:$("notice").textContent, writes:writes.length};
  // Count exactly what a user sees after validation. Capture the insertion
  // outcome before navigating through the stacked preview.
  result.orange = [];
  let offset = 0;
  for (const [index,table] of scan.tables.entries()) {
    if (index) $("tablePicker").onchange({target:{value:String(index)}});
    const rows = $("grid").tBodies[0].rows;
    for (const [r,row] of table.cells.entries())
      for (let c=0; c<row.length; c++)
        if (rows[r].cells[c+1].classList.contains("flag")) result.orange.push([offset+r,c]);
    offset += table.cells.length+1;
  }
  return result;
}

async function main() {
  const scan = JSON.parse(readFileSync(0, "utf8"));
  const result = {};
  for (const mode of ["automatic", "us"]) result[mode] = await replay(scan, mode);
  process.stdout.write(JSON.stringify(result));
}
main().catch(error => { console.error(error.message); process.exitCode = 1; });
