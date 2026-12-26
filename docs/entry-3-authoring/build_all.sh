#!/bin/bash
# Rebuild the Entry 3 diary, slides and recording guide. Run from anywhere.
set -e
# The submitted .docx and .pptx were edited by hand after this build; do not overwrite them by accident.
[ "$FORCE" = 1 ] || { echo "Refusing to overwrite the hand-edited entry. Set FORCE=1 to rebuild the draft."; exit 1; }
cd "$(dirname "$0")/../../.."
R=~/.cache/codex-runtimes/codex-primary-runtime/dependencies; T=ARI3217-Task04
$T/.venv/bin/python $T/docs/entry-3-authoring/make_content.py >/dev/null
cp $T/docs/entry-3-authoring/build_slides.mjs $T/tmp/entry-3/
$R/python/bin/python3 $T/docs/entry-3-authoring/build_document.py & $R/node/bin/node $T/tmp/entry-3/build_slides.mjs 2>&1 | tail -1 & wait
$T/.venv/bin/python $T/docs/entry-3-authoring/set_table_font.py $T/output/entry-3/ARI3217-Entry-3-slides.pptx
cd $T/output/entry-3; rm -f *.inspect.ndjson
$R/bin/override/soffice --headless --convert-to pdf ARI3217-Entry-3.docx ARI3217-Entry-3-slides.pptx >/dev/null 2>&1
for f in *.pdf; do echo "$f" $($R/bin/override/pdfinfo "$f" | grep Pages); done; wc -w Recording-guide.txt
