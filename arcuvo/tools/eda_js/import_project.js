// args: { file: absolute .epro2 path, folder: destination folder }
const a = __CLI__.args;
const f = await eda.sys_FileSystem.readFileFromFileSystem(a.file);
if (!f) throw new Error('readFileFromFileSystem returned undefined for ' + a.file);
const info = await eda.sys_FileManager.extractProjectInfo?.(f).catch(e => 'extract failed: ' + e);
const r = await eda.sys_FileManager.importProjectByProjectFile(f, 'EasyEDA Pro', undefined,
  { operation: 'Offline Client Local Path', folderPath: a.folder });
if (!r) throw new Error('import returned ' + r);
return { fileSize: f.size, info, result: r };
