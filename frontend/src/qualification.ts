import type { TFunction } from "i18next";

import type { Criterion, CriterionBound, CriterionKind, DisciplineKind } from "./api";
import {
  FIELD_CONSTRAINTS,
  QUALIFICATION_MAX_CONDITIONS,
  QUALIFICATION_RANK_MAX,
  QUALIFICATION_RATING_MAX,
} from "./constraints";
import type { FieldError } from "./validation";

/** The two kinds HEMA Ratings measures; free text is the third. */
export const RATINGS_KINDS: readonly CriterionKind[] = ["hr_rating", "hr_rank"];

const THRESHOLD_MAX: Record<"hr_rating" | "hr_rank", number> = {
  hr_rating: QUALIFICATION_RATING_MAX,
  hr_rank: QUALIFICATION_RANK_MAX,
};
const THRESHOLD_MIN = FIELD_CONSTRAINTS["CriterionIn.threshold"]?.minimum ?? 1;
const TEXT_MAX = FIELD_CONSTRAINTS["CriterionIn.text"]?.maxLength ?? 200;

function isRatings(kind: CriterionKind): kind is "hr_rating" | "hr_rank" {
  return kind === "hr_rating" || kind === "hr_rank";
}

/** The locale a list of conditions is joined in. English as British English,
 *  because the sentence reads "A, B and C" without the serial comma that US
 *  English inserts (spec qualification-criteria). */
export function listLocale(lang: string): string {
  return lang === "en" || lang.startsWith("en-") ? "en-GB" : lang;
}

/** One condition as the sentence words it: a HEMA Ratings condition from the
 *  reader's catalogue with its threshold in plain digits, free text as typed.
 *  A threshold not yet entered reads as an ellipsis, for the dialog's preview. */
export function conditionText(criterion: Criterion, t: TFunction): string {
  if (criterion.kind === "text") return criterion.text?.trim() || "…";
  const threshold = criterion.threshold === null ? "…" : String(criterion.threshold);
  if (criterion.bound === null) return `${t(`setup.qualification.kind.${criterion.kind}`)} …`;
  return t(`qualification.condition.${criterion.kind}.${criterion.bound}`, { threshold });
}

/** The one sentence a discipline's conditions read as, identical for the
 *  organizer and the fencer (design add-qualification-criteria D6): the label,
 *  then the conditions in order, joined as a list in the reader's language. */
export function qualificationSentence(
  criteria: readonly Criterion[],
  t: TFunction,
  lang: string,
): string {
  const conditions = new Intl.ListFormat(listLocale(lang), { type: "conjunction" }).format(
    criteria.map((criterion) => conditionText(criterion, t)),
  );
  return t("qualification.sentence", { conditions });
}

/** Whether a discipline may carry HEMA Ratings conditions, as the server
 *  decides it (`qualification.accepts_ratings`): an individual discipline
 *  whose code resolves to a rating category. */
export function acceptsRatings(
  kind: DisciplineKind,
  hrCategory: string | null | undefined,
): boolean {
  return kind === "individual" && Boolean(hrCategory);
}

/** Every rule the server's `qualification.validate` would refuse the list
 *  for, keyed by the same `qualification.<index>[.<field>]` paths it answers
 *  with, so the dialog can state a refusal at its condition before confirming.
 *  The server stays the authority. */
export function qualificationProblems(
  criteria: readonly Criterion[],
  ratingsAccepted: boolean,
): FieldError[] {
  if (criteria.length > QUALIFICATION_MAX_CONDITIONS) {
    return [
      {
        field: "qualification",
        code: "qualification_too_many",
        params: { max: QUALIFICATION_MAX_CONDITIONS },
      },
    ];
  }
  const errors: FieldError[] = [];
  const at = (index: number, code: string, params: Record<string, unknown> = {}, field = "") => {
    errors.push({ field: `qualification.${index}${field ? `.${field}` : ""}`, code, params });
  };
  const held = new Map<string, number>();
  criteria.forEach((criterion, index) => {
    if (!isRatings(criterion.kind)) {
      const text = criterion.text?.trim() ?? "";
      if (text === "") at(index, "required", {}, "text");
      else if (text.length > TEXT_MAX) at(index, "too_long", { max: TEXT_MAX }, "text");
      return;
    }
    if (!ratingsAccepted) {
      at(index, "qualification_needs_rating_category");
      return;
    }
    const max = THRESHOLD_MAX[criterion.kind];
    if (criterion.threshold === null) {
      at(index, "required", {}, "threshold");
      return;
    }
    if (criterion.threshold < THRESHOLD_MIN || criterion.threshold > max) {
      at(index, "out_of_range", { min: THRESHOLD_MIN, max }, "threshold");
      return;
    }
    if (criterion.bound === null) {
      at(index, "required", {}, "bound");
      return;
    }
    const key = `${criterion.kind}:${criterion.bound}`;
    if (held.has(key)) {
      at(index, "qualification_repeated_bound");
      return;
    }
    held.set(key, index);
  });
  for (const metric of ["hr_rating", "hr_rank"] as const) {
    const reachesAt = held.get(`${metric}:reaches`);
    const shortOfAt = held.get(`${metric}:short_of`);
    if (reachesAt === undefined || shortOfAt === undefined) continue;
    const reaches = criteria[reachesAt]?.threshold;
    const shortOf = criteria[shortOfAt]?.threshold;
    if (reaches === null || reaches === undefined || shortOf === null || shortOf === undefined) {
      continue;
    }
    // higher is better for a rating, lower for a rank (design D2)
    const empty = metric === "hr_rating" ? reaches >= shortOf : shortOf >= reaches;
    if (empty) {
      for (const index of [reachesAt, shortOfAt].sort((a, b) => a - b)) {
        at(index, "qualification_empty_range");
      }
    }
  }
  return errors;
}

/** Whether two condition lists say the same thing in the same order — what
 *  decides that a Setup row has staged a change to send. */
export function sameCriteria(a: readonly Criterion[], b: readonly Criterion[]): boolean {
  return (
    a.length === b.length &&
    a.every((criterion, index) => {
      const other = b[index];
      return (
        other !== undefined &&
        criterion.kind === other.kind &&
        criterion.bound === other.bound &&
        criterion.threshold === other.threshold &&
        (criterion.text ?? null) === (other.text ?? null)
      );
    })
  );
}

/** The bounds a HEMA Ratings condition takes, in the order the dialog offers
 *  them. */
export const CRITERION_BOUNDS: readonly CriterionBound[] = ["reaches", "short_of"];
