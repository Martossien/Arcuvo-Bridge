const fs = eda.sys_FileSystem;
const out = {};
for (const k of ['getEdaPath', 'getDocumentsPath', 'getLibrariesPaths', 'getProjectsPaths']) {
  try { out[k] = await fs[k](); } catch (e) { out[k] = 'ERR ' + e.message; }
}
try { out.list = await fs.listFilesOfFileSystem(__CLI__.args.dir); } catch (e) { out.list = 'ERR ' + e.message; }
try { const f = await fs.readFileFromFileSystem(__CLI__.args.file); out.read = f ? f.size : f; } catch (e) { out.read = 'ERR ' + e.message; }
return out;
