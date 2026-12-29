"""Machine-readable inventory of every field the application accepts or stores, read from the running code.

    python -m scripts.field_inventory > fields.json

Three kinds: "request" (API body fields), "query" (URL parameters) and "column" (database). Request fields carry
the number of refused and accepted cases that backend/tests/fields holds for them.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_scratch = tempfile.mkdtemp(prefix="vb-inventory-")
os.environ.update(ENVIRONMENT="test", DATABASE_URL=f"sqlite:///{_scratch}/inventory.db".replace("\\", "/"),
                  SMTP_HOST="")
os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:27018")  # settings require it; the inventory never connects

from app.database.session import Base  # noqa: E402
from app.main import app  # noqa: E402

LIMITS = ("minLength", "maxLength", "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "pattern", "maxItems",
          "minItems", "enum", "const", "format")


def shape(schema: dict) -> tuple[str, str]:
    options = schema.get("anyOf", [schema])
    types, limits = [], {}
    for option in options:
        types.append(option.get("type") or option.get("$ref", "").split("/")[-1] or "any")
        limits.update({k: option[k] for k in LIMITS if k in option})
    return "|".join(types), "; ".join(f"{k}={v}" for k, v in limits.items())


def main() -> None:
    from tests.fields.field_rules import FIELDS
    from tests.fields.test_admin_field_rules import ADMIN_FIELDS

    spec = app.openapi()
    owners: dict[str, list[str]] = {}
    out = []
    for path, operations in spec["paths"].items():
        for method, op in operations.items():
            where = f"{method.upper()} {path}"
            for content in op.get("requestBody", {}).get("content", {}).values():
                ref = content.get("schema", {}).get("$ref")
                if ref:
                    owners.setdefault(ref.split("/")[-1], []).append(where)
            for p in op.get("parameters", []):
                if p["in"] == "query":
                    kind, limits = shape(p.get("schema", {}))
                    out.append({"kind": "query", "id": f"Q {where} {p['name']}", "schema": where, "field": p["name"],
                                "type": kind, "constraints": limits, "required": p.get("required", False),
                                "used_by": where, "bad_cases": 0, "ok_cases": 0})
    components = spec["components"]["schemas"]
    if "Envelope" in components:
        owners.setdefault("Envelope", owners.get("MessageIn", []))
    for name, operations in sorted(owners.items()):
        schema = components[name]
        for field, definition in schema.get("properties", {}).items():
            kind, limits = shape(definition)
            table = FIELDS.get(name) or ADMIN_FIELDS.get(name) or (FIELDS["FinancialCreateIn"] if name == "FinancialIn" else {})
            rule = table.get(field, {"bad": [], "ok": []})
            out.append({"kind": "request", "id": f"F-{name}.{field}", "schema": name, "field": field, "type": kind,
                        "constraints": limits, "required": field in schema.get("required", []),
                        "used_by": " ; ".join(operations), "bad_cases": len(rule["bad"]), "ok_cases": len(rule["ok"])})
    for table in Base.metadata.sorted_tables:
        for column in table.columns:
            out.append({"kind": "column", "id": f"DB-{table.name}.{column.name}", "schema": table.name,
                        "field": column.name, "type": str(column.type), "constraints": "; ".join(
                            filter(None, ["unique" if column.unique else "", "primary key" if column.primary_key else "",
                                          "foreign key" if column.foreign_keys else ""])),
                        "required": not column.nullable, "used_by": "", "bad_cases": 0, "ok_cases": 0})
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
