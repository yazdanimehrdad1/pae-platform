"""Check that every service serving an audit log uses the same response shape. Stdlib only.
Usage: python scripts/check_audit_shape.py

The web app merges the audit logs of several services into one page, so their `AuditEvent` and
`AuditEventsPage` schemas must match: the same fields, in the same order, with the same types and
the same required list. Descriptions, titles and examples may differ. It reads only the generated
contracts in contracts/openapi/ (exit 1 on a mismatch).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
# The contracts whose service serves GET .../audit-events. The first one is the reference.
AUDIT_SHAPE_CONTRACTS = (
    REPO_ROOT / "contracts" / "openapi" / "backend-ot.openapi.json",
    REPO_ROOT / "contracts" / "openapi" / "intelli-gateway.openapi.json",
)
# The schemas that make up the shared shape.
AUDIT_SHAPE_SCHEMAS = ("AuditEvent", "AuditEventsPage")
# Keys that document a schema without changing its shape.
AUDIT_SHAPE_IGNORED_KEYS = frozenset({"description", "title", "examples", "example"})

JsonValue = None | bool | int | float | str | list["JsonValue"] | dict[str, "JsonValue"]


def shape_of(schema: JsonValue) -> JsonValue:
    """The schema without its documentation keys (dict order is kept: field order matters)."""
    if isinstance(schema, dict):
        return {
            key: shape_of(value)
            for key, value in schema.items()
            if key not in AUDIT_SHAPE_IGNORED_KEYS
        }
    if isinstance(schema, list):
        return [shape_of(item) for item in schema]
    return schema


def audit_schemas(contract_path: Path) -> dict[str, JsonValue]:
    document = json.loads(contract_path.read_text(encoding="utf-8"))
    schemas = document.get("components", {}).get("schemas", {})
    return {name: schemas.get(name) for name in AUDIT_SHAPE_SCHEMAS}


def main() -> int:
    reference_path, *other_paths = AUDIT_SHAPE_CONTRACTS
    reference = audit_schemas(reference_path)
    problems: list[str] = []
    for name, schema in reference.items():
        if schema is None:
            problems.append(f"{reference_path.name}: no {name} schema")
    for other_path in other_paths:
        for name, schema in audit_schemas(other_path).items():
            if schema is None:
                problems.append(f"{other_path.name}: no {name} schema")
            elif reference[name] is not None and shape_of(schema) != shape_of(reference[name]):
                problems.append(
                    f"{other_path.name}: {name} differs from {reference_path.name}\n"
                    f"  {reference_path.name}: {json.dumps(shape_of(reference[name]))}\n"
                    f"  {other_path.name}: {json.dumps(shape_of(schema))}"
                )
    if problems:
        print("check-audit-shape: the audit log shapes differ:", file=sys.stderr)
        for problem in problems:
            print(f"- {problem}", file=sys.stderr)
        return 1
    print(f"check-audit-shape: {len(AUDIT_SHAPE_CONTRACTS)} contracts share {', '.join(AUDIT_SHAPE_SCHEMAS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
