// Exercise the live-test guardrails without opening Excel or a workbook.
const {test} = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const source = readFileSync(join(__dirname,"excel.js"),"utf8");
const marker = "a".repeat(32);
const path = "/repo/dist/excel-smoke-abc123/LocalTable-" + marker + ".xlsx";

function fixture({books = 1, windows = 1, owners = [7], fullName = path, sentinel = marker} = {}) {
  const app = {
    running:() => true,
    windows:{length:windows},
    workbooks:{length:books, byName() {
      return {
        fullName:() => fullName,
        worksheets:{byName:() => ({ranges:{byName(name) {
          assert.equal(name,"A1");
          return {value2:() => sentinel};
        }}})},
        close() { assert.fail("Must never close another workbook"); }
      };
    }},
    open() { assert.fail("Must never open when busy"); }
  };
  const api = {
    ObjC:{import() {},castRefToObject:x => x,deepUnwrap:x => x},
    $:{
      NSRunningApplication:{runningApplicationsWithBundleIdentifier:() =>
        ({count:1,firstObject:{processIdentifier:7}})},
      CGWindowListCopyWindowInfo:() => ({valueForKey:() => owners})
    },
    Application:() => app,
    Path:x => x
  };
  vm.runInNewContext(source,api);
  return command => api.run([path,marker,command,"{}"]);
}

test("busy Excel skips launching the fixture", () => {
  assert.equal(fixture({owners:[]})("open"), "false");
  assert.equal(fixture({books:0,windows:0})("open"), "false");
});

test("reject reads, edits, and close if workbook count, path or ownership changes", () => {
  for (const command of ["prepare","sync","edit","close"]) {
    assert.throws(() => fixture({books:2})(command), /busy/);
    assert.throws(() => fixture({owners:[7,7]})(command), /busy/);
    assert.throws(() => fixture({fullName:"/other"})(command), /Unexpected workbook/);
    assert.throws(() => fixture({sentinel:"wrong"})(command), /Wrong workbook marker/);
  }
});
