import { IconCheck } from "@tabler/icons-react";
import type { TFunction } from "i18next";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";

import type { Criterion, CriterionKind, SheetRow } from "../api";
import { conditionText } from "../qualification";

/** Which of a row's failed conditions a cell answers for: the rating cell the
 *  rating conditions, the rank cell — or, where a view has no rank column, the
 *  name cell — the rank ones (spec qualification-check, A failed condition is
 *  marked where its figure is shown). */
export type MarkedMetric = Extract<CriterionKind, "hr_rating" | "hr_rank">;

/** The conditions of `metric` this row fails, as the discipline's sentence
 *  words them. Empty where the row meets them, waits, or carries no
 *  judgement. */
export function failedConditions(
  row: SheetRow,
  conditions: readonly Criterion[],
  metric: MarkedMetric,
  t: TFunction,
): string[] {
  const judgement = row.qualification;
  if (judgement === undefined || judgement.state !== "fails") return [];
  return judgement.failed
    .map((position) => conditions[position])
    .filter((criterion): criterion is Criterion => criterion?.kind === metric)
    .map((criterion) => conditionText(criterion, t));
}

/** A cell's value as the qualification check marks it.
 *
 *  Failing and not accepted: the value in the alert ink — the stamp colour on
 *  the text, never a fill — with a hint naming the conditions failed, and the
 *  control that accepts the row beside it. Accepted: faded ink with the
 *  manual-edit mark, the hint saying the failure was accepted. Anything else
 *  is the value untouched (design check-qualification-criteria D5).
 *
 *  `value` is drawn inside `children`'s place, and the accept control stands
 *  outside it, so a cell that opens for editing on a click — the rating — is
 *  never opened by accepting. */
export default function QualificationMark({
  row,
  conditions,
  metric,
  onAccept,
  children,
}: {
  row: SheetRow;
  conditions: readonly Criterion[];
  metric: MarkedMetric;
  /** Accepts the row in the tab's discipline; absent where the view offers no
   *  acceptance. */
  onAccept?: (row: SheetRow) => void;
  /** Receives the value wrapped in its marking, so a caller can put it inside
   *  its own control and the accept button beside that. */
  children: (marked: (value: ReactNode) => ReactNode) => ReactNode;
}) {
  const { t, i18n } = useTranslation();
  const failed = failedConditions(row, conditions, metric, t);
  if (failed.length === 0) return <>{children((value) => value)}</>;
  const listed = new Intl.ListFormat(i18n.language, { type: "conjunction" }).format(failed);
  const accepted = row.qualification?.accepted === true;
  // an amateur's missing figure fails as surely as a stated one, and an empty
  // cell would carry its ink and its hint invisibly
  const shown = (value: ReactNode) => (value === "" || value === null ? "—" : value);
  const marked = (value: ReactNode) =>
    accepted ? (
      <span
        className="cell-edited cell-accepted"
        title={t("export.qualification.accepted", { conditions: listed })}
      >
        {shown(value)}
      </span>
    ) : (
      <span className="cell-alert" title={listed}>
        {shown(value)}
      </span>
    );
  return (
    <span className="cell-marked">
      {children(marked)}
      {!accepted && onAccept && (
        <button
          type="button"
          className="row-action cell-accept"
          title={t("export.qualification.accept")}
          aria-label={t("export.qualification.accept")}
          onClick={(event) => {
            event.stopPropagation();
            onAccept(row);
          }}
        >
          <IconCheck size={14} stroke={1.5} />
        </button>
      )}
    </span>
  );
}
