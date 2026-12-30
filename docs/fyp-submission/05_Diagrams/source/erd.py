"""ERD from the live SQLAlchemy models. Run from backend/: python <this file> (writes erd*.dot here)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from app.main import app  # noqa: F401,E402 - registers every model
from app.database.session import Base  # noqa: E402

HERE = Path(__file__).parent
CORE = ["users", "business_profiles", "investor_profiles", "investor_sectors", "financial_records", "verification_documents",
        "verification_results", "trust_score_records", "tier_records", "recommendations", "predictions", "conversations",
        "conversation_participants", "messages", "ratings", "reviews", "audit_logs"]


def table(t, keys_only=False):
    rows = []
    for c in t.columns:
        mark = "PK" if c.primary_key else "FK" if c.foreign_keys else ""
        if keys_only and not mark:
            continue
        rows.append(f'<TR><TD ALIGN="LEFT">{mark + " " if mark else ""}{c.name}</TD></TR>')
    if not keys_only and len(rows) > 9:
        rows = rows[:9] + [f'<TR><TD ALIGN="LEFT">... {len(rows) - 9} more</TD></TR>']
    return (f' {t.name} [shape=plain, label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" COLOR="#1f4e79">'
            f'<TR><TD BGCOLOR="#1f4e79"><FONT COLOR="white"><B>{t.name}</B></FONT></TD></TR>{"".join(rows)}</TABLE>>];\n')


def grid(names, cols=5):
    s = 'digraph E {\n graph [nodesep=0.15, ranksep=0.15, bgcolor=white];\n node [fontname="Helvetica", fontsize=10];\n'
    tables = [t for t in Base.metadata.sorted_tables if t.name in names]
    s += "".join(table(t, True) for t in tables)
    for c in range(cols):
        col = [t.name for t in tables[c::cols]]
        s += "".join(f" {a} -> {b} [style=invis];\n" for a, b in zip(col, col[1:]))
    return s + "}\n"


def graph(names, keys_only):
    s = 'digraph E {\n graph [rankdir=TB, nodesep=0.2, ranksep=0.6, bgcolor=white];\n node [fontname="Helvetica", fontsize=10];\n edge [color="#666666", arrowhead=crow, arrowtail=none];\n'
    tables = [t for t in Base.metadata.sorted_tables if t.name in names]
    s += "".join(table(t, keys_only) for t in tables)
    seen = set()
    for t in tables:
        for fk in t.foreign_keys:
            ref = fk.column.table.name
            if ref in names and (ref, t.name) not in seen:
                seen.add((ref, t.name))
                s += f" {ref} -> {t.name};\n"
    return s + "}\n"


(HERE / "erd.dot").write_text(graph(CORE, False), encoding="utf-8")
others = [t.name for t in Base.metadata.sorted_tables if t.name not in CORE]
(HERE / "erd_supporting.dot").write_text(grid(others), encoding="utf-8")
print(len(CORE), "core,", len(others), "supporting")
