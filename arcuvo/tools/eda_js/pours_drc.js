// Open the (only) PCB, rebuild all copper pours, run detailed DRC, return a compact summary.
let pcbs = [];
for (let i = 0; i < 60 && !(pcbs && pcbs.length); i++) {   // project tree loads asynchronously
  pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
  if (!(pcbs && pcbs.length)) await new Promise(r => setTimeout(r, 500));
}
if (!pcbs || !pcbs.length) throw new Error('no PCB in project');
const tab = await eda.dmt_EditorControl.openDocument(pcbs[0].uuid);
if (!tab) throw new Error('openDocument failed');
if (!(await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000))) throw new Error('PCB not ready');
const out = { pcb: pcbs[0].name };
if (__CLI__.args && __CLI__.args.rebuild) {
  const t0 = Date.now();
  const poured = await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
  out.pouredRegions = poured.length; out.rebuildMs = Date.now() - t0;
}
const t1 = Date.now();
let r;
try { r = await eda.pcb_Drc.checkDetailed({ includeGroups: true }); }
catch (e) { return Object.assign(out, { drcError: String(e && e.message || e) }); }
out.drcMs = Date.now() - t1;
out.state = r.state; out.total = r.totalCount; out.failedRules = r.failedItems; out.groups = r.groups;
const by = {};
for (const v of r.violations) {
  const k = v.ruleName + ' | ' + v.errorType + ' | ' + v.obj1Type + '/' + (v.obj2Type || '-');
  (by[k] = by[k] || { n: 0, samples: [] }).n++;
  if (by[k].samples.length < 4) by[k].samples.push({ x: Math.round(v.position.x), y: Math.round(v.position.y),
    layers: v.layerIds, min_mil: v.minDistance != null ? +(v.minDistance * 10).toFixed(2) : null,
    req_mil: v.clearance != null ? +(v.clearance * 10).toFixed(2) : null, why: v.explanation.slice(0, 120) });
}
out.byKind = by;
return out;
