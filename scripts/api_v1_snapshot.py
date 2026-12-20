"""Write the v1 contract snapshot, refusing a breaking change (design
add-public-api-v1 D6).

Run from the backend directory after changing anything v1 publishes:

    cd backend && uv run python ../scripts/api_v1_snapshot.py

It renders the v1 OpenAPI document and compares it with the committed
`backend/tests/api_v1/openapi.snapshot.json`. A change a client could notice
is refused, named, and the file left as it was: such a change is `/api/v2`,
not an edit of v1. Anything else is written, and shows in review as a diff of
the contract file.

`--force` writes a breaking change anyway. It exists for one moment, before v1
is first deployed, when nothing yet depends on the contract.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))  # run from backend/ so `app` imports


def main() -> int:
    from app.api_v1 import contract
    from app.main import app

    document = contract.render(contract.mounted_v1(app))
    if contract.SNAPSHOT.exists():
        breaks = contract.breaking_changes(contract.load_snapshot(), document)
        if breaks and "--force" not in sys.argv[1:]:
            print("Refused: this changes the v1 contract in a way clients would notice:")  # noqa: T201
            for item in breaks:
                print(f"  - {item}")  # noqa: T201
            print(  # noqa: T201
                "Make the change additive (a new optional field, a new operation), or make it "
                "in /api/v2 and keep v1 served for six months with Sunset headers."
            )
            return 1
    missing = contract.undescribed(document)
    if missing:
        print("Refused: every v1 field and enum value needs a description:")  # noqa: T201
        for item in missing:
            print(f"  - {item}")  # noqa: T201
        return 1
    contract.SNAPSHOT.write_text(contract.dumps(document), encoding="utf-8")
    print(f"Wrote {contract.SNAPSHOT}")  # noqa: T201
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
