// Export Gerber / BOM / PickAndPlace / STEP of the active PCB into args.dir (must exist, ends with '/').
const a = __CLI__.args, m = eda.pcb_ManufactureData, fs = eda.sys_FileSystem;
let pcbs = [];
for (let i = 0; i < 60 && !(pcbs && pcbs.length); i++) { pcbs = await eda.dmt_Pcb.getAllPcbsInfo(); if (!(pcbs && pcbs.length)) await new Promise(r => setTimeout(r, 500)); }
const tab = await eda.dmt_EditorControl.openDocument(pcbs[0].uuid);
if (!(await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000))) throw new Error('PCB not ready');
const jobs = [
  ['Gerber_' + a.tag, () => m.getGerberFile('Gerber_' + a.tag)],
  ['BOM_' + a.tag, () => m.getBomFile('BOM_' + a.tag, 'xlsx')],
  ['PickAndPlace_' + a.tag, () => m.getPickAndPlaceFile('PickAndPlace_' + a.tag, 'csv', 'mm')],
  ['3D_' + a.tag, () => m.get3DFile('3D_' + a.tag, 'step', ['Via', 'Component Model', 'Silkscreen'], 'Outfit', true)],
];
const out = {};
for (const [name, fn] of jobs) {
  try {
    const f = await fn();
    if (!f) { out[name] = 'undefined'; continue; }
    const ok = await fs.saveFileToFileSystem(a.dir, f, f.name || name);
    out[name] = { file: f.name, size: f.size, type: f.type, saved: ok };
  } catch (e) { out[name] = 'ERR ' + (e && e.message || e); }
}
return out;
