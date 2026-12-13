// Reconcile the exact worksheet payload, keeping pixel evidence independent.
function coordinate([r,c]) { return r+":"+c; }
export function applyReports(sources, data) {
  const reports = data.reports;
  if (!Array.isArray(reports) || reports.length !== sources.length ||
      reports.some(r=>!r || !["exact","rounded","different"].every(k=>Number.isInteger(r[k]) && r[k]>=0) ||
        !Array.isArray(r.issues) || !Array.isArray(r.ambiguous || [])))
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
    if ((result.different && (!before?.different ||
          JSON.stringify(before.issues)!==JSON.stringify(result.issues))) ||
        (result.ambiguous?.length && !before?.ambiguous?.length)) newWarning = true;
    table.arithmetic = result;
    table.checking = false;
    table.validationError = "";
  });
  return newWarning;
}

export function validationWarning(t) {
  if (t.validationError) return t.validationError;
  if (t.checking) return "Checking the selected number format…";
  if (t.arithmetic?.ambiguous?.length)
    return "Ambiguous separators. Choose a number format or insert these cells as text.";
  return "";
}
