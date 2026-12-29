import { useTranslation } from "react-i18next";

import type { Criterion, SheetRow } from "../api";
import EditableCell from "../EditableCell";
import { type ExportColumn, ROSTER_COLUMNS, rankOf, ratingOf } from "./columns";
import ExportGrid from "./ExportGrid";
import { rosterOrder } from "./ordering";
import QualificationMark from "./QualificationMark";
import { validateRating } from "./rating";

/** Whether HEMA Ratings states a rating and no rank for this row in the
 *  discipline — a fencer inactive for 24 months (spec export-tables, An
 *  inactive fencer's rank reads as inactive). Read off the fetched figures the
 *  server marked, never off a typed rating. */
export function isInactive(row: SheetRow, slug: string): boolean {
  return rankOf(row, slug) === null && (row.inactive ?? []).includes(slug);
}

/** One discipline's seeding roster: the fencers entered in it, the line where
 *  its capacity falls, and the rating each is seeded by.
 *
 *  The rating cell is the organizer's to correct — HEMA Ratings is not always
 *  right, and the corrected figure is what the order, the line and the
 *  spreadsheet all read.
 *
 *  Where the discipline states HEMA Ratings conditions, a figure that fails
 *  them reads in the alert ink with the control that accepts the row beside it
 *  (spec qualification-check). The marking is drawn here and nowhere else: the
 *  columns' values, which the copy reads, carry none of it.
 */
export default function RosterTable({
  rows,
  slug,
  capacity,
  lineKind,
  seeded,
  free,
  edited,
  onRate,
  conditions = [],
  onAccept,
}: {
  rows: SheetRow[];
  slug: string;
  capacity: number | null;
  lineKind: "queue" | "capacity";
  /** Whether the organizer asked for the seeding order by rating, rather than
   *  the list of who is entered in registration order. Independent of the
   *  active-only switch. */
  seeded: boolean;
  /** A free discipline's table has no paid column. */
  free?: boolean;
  /** Whether this row's rating carries an organizer's correction, marked the
   *  way every other manual edit is. */
  edited: (row: SheetRow) => boolean;
  onRate: (row: SheetRow, raw: string) => void;
  /** The discipline's qualification conditions in force, which a row's
   *  judgement names by position. */
  conditions?: readonly Criterion[];
  /** Accepts a row that fails the conditions. */
  onAccept?: (row: SheetRow) => void;
}) {
  const { t } = useTranslation();
  const columns = ROSTER_COLUMNS(t, slug, free);
  const { rows: ordered, line } = rosterOrder(rows, slug, capacity, lineKind, seeded);

  function cell(row: SheetRow, column: ExportColumn, index: number) {
    if (column.id === "rank") {
      const inactive = isInactive(row, slug);
      // the copy reads `column.value`, which stays empty for an inactive
      // fencer; only the screen says why
      const value = inactive ? (
        <span title={t("export.inactiveHint")}>{t("export.inactive")}</span>
      ) : (
        column.value(row, index)
      );
      return (
        <QualificationMark row={row} conditions={conditions} metric="hr_rank" onAccept={onAccept}>
          {(marked) => marked(value)}
        </QualificationMark>
      );
    }
    if (!column.editable) return null;
    const display = column.value(row, index);
    return (
      <QualificationMark row={row} conditions={conditions} metric="hr_rating" onAccept={onAccept}>
        {(marked) => (
          <EditableCell
            label={t("export.column.rating")}
            display={marked(
              edited(row) ? <span className="cell-edited">{display}</span> : display || "—",
            )}
            value={ratingOf(row, slug)}
            onSave={(raw) => onRate(row, raw)}
            validate={validateRating}
          />
        )}
      </QualificationMark>
    );
  }

  return <ExportGrid columns={columns} rows={ordered} line={line} cell={cell} />;
}
