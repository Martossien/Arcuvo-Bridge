#!/bin/bash
# Full EasyEDA Pro pipeline for one variant: import .epro2 -> open (hidden) -> rebuild pours + DRC
# -> save -> export Gerber/BOM/PnP/STEP into OUTDIR. Requires a running EasyEDA Pro (offline mode)
# and any live session id (used only for the import call).
# Usage: eda_pipeline.sh IMPORT_SESSION FILE.epro2 PROJECTS_DIR OUTDIR TAG
set -o pipefail
SID=$1; FILE=$2; PROJ=$3; OUTDIR=$4; TAG=$5; D=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$PROJ" "$OUTDIR"
R=$("$D/eda_import.sh" "$SID" "$FILE" "$PROJ" | tail -1) || { echo "import failed: $R"; exit 1; }
NAME=$(echo "$R" | python3 -I -c "import sys,json;print(json.loads(sys.stdin.read())['value']['result']['friendlyName'])")
EPRJ="$PROJ/$NAME/$NAME.eprj3"; echo "imported: $EPRJ"
S2=$("$D/eda.sh" --wait 120 open --path "$EPRJ" --headless true | python3 -I -c "import sys,json;print(json.loads(sys.stdin.readline())['value']['sessionId'])") || exit 1
"$D/eda.sh" --wait 600 invoke --session "$S2" --code-file "$D/eda_js/pours_drc.js" --timeout 580000 --args '{"rebuild":true}' \
  | python3 -I -c "
import sys,json; d=json.loads(sys.stdin.readline()); v=d.get('value',d)
print('DRC:', {k: v.get(k) for k in ('pouredRegions','state','total','failedRules','drcError')})
for k,x in v.get('byKind',{}).items(): print('  ',x['n'],k,x['samples'][:2])
sys.exit(0 if v.get('state')=='passed' and v.get('total')==0 else 3)"; DRC=$?
"$D/eda.sh" invoke --session "$S2" --code 'return await eda.pcb_Document.save();' >/dev/null
"$D/eda.sh" --wait 600 invoke --session "$S2" --code-file "$D/eda_js/export_fab.js" --timeout 580000 \
  --args "{\"dir\":\"$OUTDIR/\",\"tag\":\"$TAG\"}" | python3 -I -c "
import sys,json; v=json.loads(sys.stdin.readline())['value']; [print('  export',k,x if isinstance(x,str) else (x['size'],x['saved'])) for k,x in v.items()]"
"$D/eda.sh" session close --session "$S2" --destroy true >/dev/null
cd "$OUTDIR" && for f in Gerber_$TAG PickAndPlace_$TAG 3D_$TAG; do [ -f "$f" ] || continue; case $f in
  Gerber_*) mv -f "$f" "$f.zip";; PickAndPlace_*) mv -f "$f" "$f.csv";; 3D_*) mv -f "$f" "$f.step";; esac; done
exit $DRC
