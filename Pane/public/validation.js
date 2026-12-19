// Reconcile the exact worksheet payload, keeping pixel evidence independent.
import {numericWarnings} from "/policy.js";
export {numericWarnings};

function coordinate([r,c]) { return r+":"+c; }
const evidenceFields = ["groupedUS","balanced"];
const reportFields = [...numericWarnings,...evidenceFields];

// Bind any manual confirmation to the exact findings, including their positions.
export function warningKey(report) {
  return JSON.stringify([report?.different || 0,...numericWarnings.map(key=>report?.[key] || [])]);
}
function validReport(report, table) {
  if (!report || !["exact","rounded","different"].every(k=>Number.isInteger(report[k]) && report[k]>=0) ||
      !Array.isArray(report.issues)) return false;
  return reportFields.every(key => {
    const pairs=report[key];
    if (pairs===undefined) return true;
    if (!Array.isArray(pairs) || !pairs.every(pair => Array.isArray(pair) && pair.length===2 &&
        pair.every(n=>Number.isInteger(n) && n>=0) && (!table.cells || pair[1]<table.cells[pair[0]]?.length)))
      return false;
    // A coordinate repeated three times is not three terms of an
    // equation. Positive evidence must describe distinct, visible cells.
    if (!evidenceFields.includes(key)) return true;
    const cells=new Set(pairs.map(coordinate));
    return cells.size===pairs.length && pairs.every(p=>!table.masks?.has(coordinate(p))) &&
      (key!=="balanced" || !cells.size || (report.exact>0 && cells.size>=3));
  });
}

export function applyReports(sources, data) {
  const reports = data.reports;
  if (!Array.isArray(reports) || reports.length !== sources.length ||
      reports.some((r,i)=>!validReport(r,sources[i])))
    throw new Error("Couldn’t verify these numbers. Update the sidebar and try again.");
  let newWarning = false;
  sources.forEach((table,i)=>{
    const before = table.arithmetic;
    const scan = table.scanReport;
    const result = {...reports[i]};
    // Changing locales cannot remove independent evidence that a crop disagreed.
    result.caution = (scan?.caution || []).filter(pair=>!table.edited.has(coordinate(pair)));
    // A reused label can make a previously recognized equation disappear.
    // Keep its failure until an explicit correction by the user.
    if (scan?.different && table.reused?.size && !table.edited.size) {
      result.different = Math.max(scan.different, result.different);
      result.issues = [...new Map([...scan.issues,...result.issues].map(p=>[coordinate(p),p])).values()];
    }
    if ((result.different || numericWarnings.some(key=>result[key]?.length)) &&
        warningKey(before)!==warningKey(result)) newWarning = true;
    table.arithmetic = result;
    table.checking = false;
    table.validationError = "";
  });
  return newWarning;
}

export function validationWarning(t) {
  if (t.validationError) return t.validationError;
  if (t.checking) return "Checking the selected number format…";
  if (t.arithmetic?.scaleRisk?.length)
    return "An amount could be off by 1,000×. Check " +
      (t.arithmetic?.mixedCurrency?.length ? "separators, digits, and currency units" : "separators and digits") +
      " against the source.";
  if (t.arithmetic?.groupingReview?.length)
    return "Check that commas separate thousands. Choose European under Numbers for decimal commas.";
  if (t.arithmetic?.mixedCurrency?.length)
    return "Mixed currencies. Check each amount’s currency before adding these values.";
  if (t.arithmetic?.mixedPercent?.length)
    return "This column mixes percentages and plain numbers. Check the units before inserting.";
  if (t.arithmetic?.unconverted?.length)
    return "Some figures would be inserted as text. Check the number format.";
  if (t.arithmetic?.ambiguous?.length)
    return "Ambiguous separators. Choose US or European under Numbers to match the source, or keep these cells as text.";
  return "";
}
