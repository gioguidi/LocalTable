// Deterministic, macro-free workbook except for an unguessable ownership check.
const {execFileSync} = require("node:child_process");
const {randomBytes} = require("node:crypto");
const {mkdirSync, mkdtempSync, writeFileSync} = require("node:fs");
const {join} = require("node:path");

function createWorkbook() {
  const dist = join(__dirname, "../../dist");
  mkdirSync(dist, {recursive:true});
  const dir = mkdtempSync(join(dist, "excel-smoke-"));
  const marker = randomBytes(16).toString("hex");
  const path = join(dir, `LocalTable-${marker}.xlsx`);
  const ns = "http://schemas.openxmlformats.org";
  const r = ns + "/officeDocument/2006/relationships";
  const sheet = ns + "/spreadsheetml/2006/main";
  const rel = (type, target) => `<Relationships xmlns="${ns}/package/2006/relationships">
    <Relationship Id="rId1" Type="${r}/${type}" Target="${target}"/>
  </Relationships>`;
  const content = "application/vnd.openxmlformats-officedocument.spreadsheetml.";
  const parts = {
    "[Content_Types].xml": `<Types xmlns="${ns}/package/2006/content-types">
      <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
      <Default Extension="xml" ContentType="application/xml"/>
      <Override PartName="/xl/workbook.xml" ContentType="${content}sheet.main+xml"/>
      <Override PartName="/xl/worksheets/sheet1.xml" ContentType="${content}worksheet+xml"/>
    </Types>`,
    "_rels/.rels": rel("officeDocument", "xl/workbook.xml"),
    "xl/workbook.xml": `<workbook xmlns="${sheet}" xmlns:r="${r}">
      <sheets><sheet name="Smoke" sheetId="1" r:id="rId1"/></sheets>
    </workbook>`,
    "xl/_rels/workbook.xml.rels": rel("worksheet", "worksheets/sheet1.xml"),
    "xl/worksheets/sheet1.xml": `<worksheet xmlns="${sheet}">
      <sheetViews><sheetView workbookViewId="0"><selection activeCell="C3" sqref="C3"/></sheetView></sheetViews>
      <cols><col min="3" max="6" width="20" customWidth="1"/></cols>
      <sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>${marker}</t></is></c></row></sheetData>
    </worksheet>`
  };
  for (const folder of ["_rels", "xl/_rels", "xl/worksheets"]) mkdirSync(join(dir, folder), {recursive:true});
  for (const [file, xml] of Object.entries(parts)) writeFileSync(join(dir, file), xml);
  execFileSync("/usr/bin/zip", ["-q", path, ...Object.keys(parts)], {cwd:dir});
  return {dir, path, marker};
}

module.exports = {createWorkbook};
