import { useTranslation } from "react-i18next";

import type { Criterion, SheetRow } from "../api";
import ExportGrid from "../export/ExportGrid";
import { rosterOrder } from "../export/ordering";
import QualificationMark from "../export/QualificationMark";
import ArrowCell from "./ArrowCell";
import { queueColumns } from "./queueColumns";

/** One discipline's roster as the Queue phase draws it: the same rows, in the
 *  same order and with the same line as the Export roster in its own order —
 *  by construction, since both are `rosterOrder` over the discipline's export
 *  table (spec seating-queue, Queue view for the organizer). No seeding order
 *  and no active-only switch: the unpaid are what this phase is about.
 *
 *  It marks the rows the Export roster marks (spec qualification-check, A
 *  failed condition is marked where its figure is shown): a failed rating
 *  condition on the rating cell, and — there being no rank column here — a
 *  failed rank condition on the name cell, each with the same accept control. */
export default function QueueRoster({
  rows,
  slug,
  capacity,
  freeBySlug,
  timezone,
  busy,
  onPromote,
  onReturn,
  conditions = [],
  onAccept,
}: {
  rows: SheetRow[];
  slug: string;
  capacity: number | null;
  freeBySlug: Record<string, number>;
  timezone: string | null;
  busy: boolean;
  onPromote: (registrationId: number) => void;
  onReturn: (registrationId: number) => void;
  /** The discipline's qualification conditions in force. */
  conditions?: readonly Criterion[];
  /** Accepts a row that fails them. */
  onAccept?: (row: SheetRow) => void;
}) {
  const { t } = useTranslation();
  const { rows: ordered, line } = rosterOrder(rows, slug, capacity, "queue", false);
  const seated = line.after ?? ordered.length;
  const columns = queueColumns(t, slug, seated, timezone);

  return (
    <ExportGrid
      columns={columns}
      rows={ordered}
      line={line}
      cell={(row, column, index) => {
        if (column.id === "action")
          return (
            <ArrowCell
              row={row}
              slug={slug}
              freeBySlug={freeBySlug}
              busy={busy}
              onPromote={onPromote}
              onReturn={onReturn}
            />
          );
        const metric =
          column.id === "rating" ? "hr_rating" : column.id === "name" ? "hr_rank" : null;
        if (metric === null) return null;
        return (
          <QualificationMark row={row} conditions={conditions} metric={metric} onAccept={onAccept}>
            {(marked) => marked(column.value(row, index))}
          </QualificationMark>
        );
      }}
    />
  );
}
