#!/bin/bash
# Import a .epro2 into EasyEDA Pro as a local project.
# readFileFromFileSystem refuses arbitrary paths and invoke code is capped at 1 MiB,
# so the file is sent base64-encoded in chunks kept in a session global, then imported.
# Usage: eda_import.sh SESSION FILE.epro2 DEST_FOLDER
SID=$1; FILE=$2; DEST=$3; D=$(dirname "$0")
TMP=$(mktemp -d); base64 -w0 "$FILE" | split -b 700000 - "$TMP/part."
"$D/eda.sh" invoke --session "$SID" --code 'globalThis.__nvB64 = []; return 0;' >/dev/null || exit 1
for p in "$TMP"/part.*; do
  { printf 'globalThis.__nvB64.push("'; cat "$p"; printf '"); return globalThis.__nvB64.length;\n'; } > "$p.js"
  "$D/eda.sh" --wait 60 invoke --session "$SID" --code-file "$p.js" || { rm -rf "$TMP"; exit 1; }
  echo
done
cat > "$TMP/final.js" <<'JS'
const bin = atob(globalThis.__nvB64.join('')); delete globalThis.__nvB64;
const u8 = new Uint8Array(bin.length);
for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
const f = new File([u8], __CLI__.args.name, { type: 'application/zip' });
const r = await eda.sys_FileManager.importProjectByProjectFile(f, 'EasyEDA Pro', undefined,
  { operation: 'Offline Client Local Path', folderPath: __CLI__.args.folder });
if (!r) throw new Error('import returned ' + JSON.stringify(r));
return { size: f.size, result: r };
JS
"$D/eda.sh" --wait 200 invoke --session "$SID" --code-file "$TMP/final.js" --timeout 180000 \
  --args "{\"name\":\"$(basename "$FILE")\",\"folder\":\"$DEST\"}"
RC=$?; rm -rf "$TMP"; exit $RC
