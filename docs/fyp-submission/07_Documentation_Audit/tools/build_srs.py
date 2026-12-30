"""Build the updated SRS/SDS from the untouched original.  Usage: python build_srs.py .
(run from this folder, which holds dx.py, schema.json (database columns) and api.json (route table))."""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_ROOT = HERE.parents[1]
helpers = Path(sys.argv[1])
sys.path[:0] = [str(HERE), str(helpers)]

import dx  # noqa: E402  (kept beside this script)
import edit_part1  # noqa: E402
import edit_part2  # noqa: E402
import edit_part3  # noqa: E402
import edit_part4  # noqa: E402
import evidence as ev  # noqa: E402

source = next(p for p in (OUT_ROOT / "01_Original_Backup").glob("*SRS*.docx") if not p.name.startswith("~$"))
for name in ("schema.json", "api.json"):
    if helpers.resolve() != HERE:
        shutil.copyfile(helpers / name, HERE / name)
graphs = OUT_ROOT / "04_Screenshots" / "Project_Results"
graphs.mkdir(parents=True, exist_ok=True)

d = dx.Doc(str(source))
ctx = {
    "schema": json.loads((HERE / "schema.json").read_text(encoding="utf-8")),
    "routes": json.loads((HERE / "api.json").read_text(encoding="utf-8")),
    "diagrams": OUT_ROOT / "05_Diagrams" / "images",
    "shots": OUT_ROOT / "04_Screenshots",
    "status": ev.status,
    "results": None,
    "graphs": graphs,
    "run": json.loads((ev.RUN / "run.json").read_text(encoding="utf-8")),
    "scroll": {"description": "The discovery feed did not restore its scroll position in one Chromium run",
               "status": "Intermittent", "resolution": "Passed 5 of 5 repeats; not changed"},
}
edit_part1.apply(d, ev.status)
edit_part2.apply(d, ctx)
edit_part3.apply(d, ctx)


def identifier_tables(doc):
    from docx.oxml.ns import qn
    found = []
    for tbl in doc.d.element.body.iterchildren(qn("w:tbl")):
        rows = tbl.findall(qn("w:tr"))
        if len(rows) < 3:
            continue
        cells = ["".join(t.text or "" for t in tc.iter(qn("w:t"))).strip() for tc in rows[1].findall(qn("w:tc"))]
        if len(cells) == 2 and cells[0] == "Identifier" and cells[1].startswith("FR-"):
            found.append(tbl)
    return found


ctx["fr_tables"] = identifier_tables(d)
if len(ctx["fr_tables"]) != 67:
    raise SystemExit(f"expected 67 requirement tables, found {len(ctx['fr_tables'])}")
edit_part4.apply(d, ctx)

out = OUT_ROOT / "02_Updated_Documents" / "VentureBridge_SRS_SDS_Updated.docx"
out.parent.mkdir(exist_ok=True)
d.save(str(out))
print("saved", out, out.stat().st_size)
