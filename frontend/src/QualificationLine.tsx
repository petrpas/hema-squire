import { useTranslation } from "react-i18next";

import type { Criterion } from "./api";
import { qualificationSentence } from "./qualification";

/** A discipline's qualification conditions as the one sentence everyone reads
 *  (design add-qualification-criteria D6): the same component on the Setup
 *  row, in the Setup preview, on the public detail and on the form, so the
 *  organizer and the fencer cannot be shown different words.
 *
 *  Plain text: free text is the organizer's, but it is not markdown (spec
 *  qualification-criteria). Nothing is rendered for a discipline without
 *  conditions in force, so it reads exactly as it did before they existed. */
export default function QualificationLine({
  criteria,
  className,
}: {
  criteria: readonly Criterion[];
  className?: string;
}) {
  const { t, i18n } = useTranslation();
  if (criteria.length === 0) return null;
  return (
    <span className={className ? `qualification-line ${className}` : "qualification-line"}>
      {qualificationSentence(criteria, t, i18n.language)}
    </span>
  );
}
