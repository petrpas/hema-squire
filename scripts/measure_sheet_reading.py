"""How well photographed pool sheets are read (change read-sheet-photo, task 2.4).

Print the sheets from this checkout's console, fill them in by hand and put
the photos in one folder outside the repository. Then, from backend/:

    uv run python ../scripts/measure_sheet_reading.py read <folder>
    uv run python ../scripts/measure_sheet_reading.py score <folder>

`read` sends each photo to the configured model, which costs a few cents a
photo, and writes `truth.csv` beside the photos. Compare that file with the
paper and correct the columns `true_a` and `true_b`; leave a cell empty where
the paper has no score. `score` then counts what was read wrong and what of
it was not marked as doubtful.
"""

import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))  # run from backend/ so `app` imports

# US dollars per million tokens of claude-sonnet-5; correct them for another model
INPUT_PRICE, OUTPUT_PRICE = 2.0, 10.0
AT_ONCE = 4
PHOTOS = {".jpg", ".jpeg", ".png", ".webp"}


def _printed(path: Path):
    """The prepared photo and what its pool's sheet states."""
    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.db import engine
    from app.floor import people, photo, sheetkey, sheetreading
    from app.floor.datasheet import roster
    from app.floor.models import FloorFormat
    from app.models import Tournament

    image = photo.prepare(path.read_bytes())
    with Session(engine) as session:
        found = [f for f in (sheetkey.resolve(session, k) for k in photo.keys_in(image)) if f]
        if not found:
            raise LookupError("no code of a pool in this database")
        pool, draw = found[0]
        tournament = session.get_one(Tournament, draw.tournament_id)
        known = people.persons(session, tournament.id, roster(session, tournament))
        points = session.scalar(
            select(FloorFormat.points_pool).where(FloorFormat.discipline_id == draw.discipline_id)
        )
        names = {key: person.name for key, person in known.items()}
        return photo.jpeg(image), sheetreading.printed(session, pool, names, points), pool.number


def _read_one(path: Path) -> tuple[dict, list[dict]]:
    from app.floor import sheetreading
    from app.llm import get_model

    started = time.monotonic()
    summary: dict = {"photo": path.name}
    try:
        jpeg, sheet, number = _printed(path)
        started = time.monotonic()
        result = sheetreading.ask(get_model(), jpeg)
        summary |= {
            "input_tokens": result.usage.input_tokens,
            "output_tokens": result.usage.output_tokens,
        }
        bouts = sheetreading.judge(result.output, sheet)
    except Exception as error:  # a failed photo is a result of the measurement
        return summary | {"seconds": time.monotonic() - started, "failed": repr(error)}, []
    rows = [
        {
            "photo": path.name,
            "pool": number,
            "fencers": len(sheet.fencers),
            "bout": bout.number,
            "left": sheet.fencers[of.a - 1],
            "right": sheet.fencers[of.b - 1],
            "read_a": bout.score_a,
            "read_b": bout.score_b,
            "note": bout.note,
            "doubts": " ".join(doubt.code for doubt in bout.doubts),
            "true_a": bout.score_a,
            "true_b": bout.score_b,
        }
        for bout, of in zip(bouts, sheet.bouts, strict=True)
    ]
    return summary | {"seconds": time.monotonic() - started}, rows


def read(folder: Path) -> None:
    from app.llm import llm_configured

    truth = folder / "truth.csv"
    if not llm_configured():
        sys.exit("no model is configured: set HEMA_SQUIRE_ANTHROPIC_API_KEY")
    if truth.exists():
        sys.exit(f"{truth} exists and may hold corrections; move it away to read again")
    photos = sorted(p for p in folder.iterdir() if p.suffix.lower() in PHOTOS)
    if not photos:
        sys.exit(f"no photo in {folder}")
    with ThreadPoolExecutor(AT_ONCE) as pool:
        done = list(pool.map(_read_one, photos))
    rows = [row for _, found in done for row in found]
    (folder / "runs.json").write_text(json.dumps([run for run, _ in done], indent=2))
    for run, _ in done:
        print(f"{run['photo']}: {run.get('failed', 'read')} ({run['seconds']:.0f} s)")
    if rows:
        with truth.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"compare {truth} with the paper, correct true_a and true_b, then run score")


def score(folder: Path) -> None:
    runs = json.loads((folder / "runs.json").read_text())
    with (folder / "truth.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    # an empty score read as empty is right, whatever its mark
    wrong = [
        (row, side)
        for row in rows
        for side in "ab"
        if row[f"read_{side}"].strip() != row[f"true_{side}"].strip()
    ]
    unmarked = [(row, side) for row, side in wrong if not row["doubts"]]
    print(f"photos: {len(runs)}, of them not read: {sum('failed' in run for run in runs)}")
    print(f"scores: {2 * len(rows)}, wrong: {len(wrong)}, wrong and not marked: {len(unmarked)}")
    print(f"bouts: {len(rows)}, marked as doubtful: {sum(bool(row['doubts']) for row in rows)}")
    for row, side in wrong:
        mark = row["doubts"] or "NOT MARKED"
        print(
            f"  {row['photo']} bout {row['bout']} {side}: read {row[f'read_{side}'] or '-'},"
            f" is {row[f'true_{side}'] or '-'} ({mark})"
        )
    paid = [run for run in runs if "output_tokens" in run]
    if paid:
        costs = [
            (run["input_tokens"] * INPUT_PRICE + run["output_tokens"] * OUTPUT_PRICE) / 1e6
            for run in paid
        ]
        seconds = [run["seconds"] for run in paid]
        print(f"cost a photo: ${sum(costs) / len(costs):.3f}, at most ${max(costs):.3f}")
        print(f"time a photo: {sum(seconds) / len(seconds):.0f} s, at most {max(seconds):.0f} s")


def main() -> None:
    commands = {"read": read, "score": score}
    if len(sys.argv) != 3 or sys.argv[1] not in commands or not Path(sys.argv[2]).is_dir():
        sys.exit(__doc__)
    commands[sys.argv[1]](Path(sys.argv[2]))


if __name__ == "__main__":
    main()
