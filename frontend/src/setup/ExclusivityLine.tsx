import { useTranslation } from "react-i18next";

import { pairKey } from "../exclusivity";
import type { DisciplineRow } from "./disciplineRows";
import type { ExclusionSet } from "./exclusionDraft";

/** The individual rows the exclusive pairs are among, in the table's order. */
export function individualRows(rows: readonly DisciplineRow[]): DisciplineRow[] {
  return rows.filter((row) => row.kind === "individual");
}

/** Whether the line is offered at all: only where it governs something, on a
 *  tournament whose registrations Squire keeps, holding at least two
 *  individual disciplines, unsaved rows counted (spec discipline-exclusivity,
 *  The organizer edits the pairs in a dialog). */
export function offersExclusivity(keptBy: string, rows: readonly DisciplineRow[]): boolean {
  return keptBy === "squire" && individualRows(rows).length >= 2;
}

/** The exclusive pairs, stated beneath the discipline table with the control
 *  that opens the dialog on them. */
export default function ExclusivityLine({
  rows,
  pairs,
  onEdit,
}: {
  rows: readonly DisciplineRow[];
  pairs: ExclusionSet;
  onEdit: () => void;
}) {
  const { t } = useTranslation();
  const individual = individualRows(rows);
  // in the table's order: by the earlier row, then by the later one
  const stated = individual.flatMap((a, i) =>
    individual
      .slice(i + 1)
      .filter((b) => pairs.has(pairKey(a.rowId, b.rowId)))
      .map((b) => t("setup.exclusivity.pair", { a: a.name, b: b.name })),
  );
  const edit = (
    <button type="button" className="link-button" onClick={onEdit}>
      {t("setup.exclusivity.edit")}
    </button>
  );
  if (stated.length === 0) {
    return (
      <p className="exclusivity-line">
        <span>{t("setup.exclusivity.none")}</span> {edit}
      </p>
    );
  }
  // one pair per bullet: a sentence of four pairs no longer reads as pairs
  return (
    <div className="exclusivity-line">
      <p>
        <span>{t("setup.exclusivity.pairsLead")}</span>
      </p>
      <ul className="exclusivity-pairs">
        {stated.map((pair) => (
          <li key={pair}>{pair}</li>
        ))}
      </ul>
      {/* on a line of its own after the list; beside the sentence otherwise */}
      <p>{edit}</p>
    </div>
  );
}
