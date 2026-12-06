import { useTranslation } from "react-i18next";

import type { Criterion } from "../api";
import { qualificationSentence, RATINGS_KINDS } from "../qualification";

/** What a discipline tab reads of its qualification conditions with its rows:
 *  the conditions in force, in order, and how many rows fail them unaccepted
 *  and accepted, over the rows as listed and unfiltered. */
export interface TabQualification {
  conditions: Criterion[];
  failing: number;
  accepted: number;
}

export const NO_QUALIFICATION: TabQualification = { conditions: [], failing: 0, accepted: 0 };

/** Whether any condition is one the console measures — what makes a waiting
 *  fencer's missing rating a missing judgement too. */
export function holdsRatingsConditions(conditions: readonly Criterion[]): boolean {
  return conditions.some((criterion) => RATINGS_KINDS.includes(criterion.kind));
}

/** The rail card's qualification block (spec qualification-check, The rail
 *  card states the conditions and who misses them): the discipline's sentence,
 *  how many rows fail it and are not accepted and how many are accepted, where
 *  any are, and that free text is not checked, where the discipline states
 *  any. The waiting rows are the ratings statement's, above it. */
export default function QualificationBlock({ conditions, failing, accepted }: TabQualification) {
  const { t, i18n } = useTranslation();
  const counts = [
    failing > 0 ? t("export.qualification.failing", { count: failing }) : null,
    accepted > 0 ? t("export.qualification.acceptedCount", { count: accepted }) : null,
  ].filter((part): part is string => part !== null);
  return (
    <>
      <p className="rail-hint">{qualificationSentence(conditions, t, i18n.language)}</p>
      {counts.length > 0 && <p className="rail-hint">{counts.join(" · ")}</p>}
      {conditions.some((criterion) => criterion.kind === "text") && (
        <p className="rail-hint">{t("export.qualification.freeText")}</p>
      )}
    </>
  );
}
