import type { TFunction } from "i18next";

import type { TournamentDetail, TournamentFlags } from "../api";
import { conditionText } from "../qualification";
import { LEGACY_WEAPONS, UNRATED_WEAPONS } from "../TournamentFace";
import type { FieldError as FieldErrorValue } from "../validation";
import { type DisciplineRow, originalOf } from "./disciplineRows";
import type { RatingsOffer } from "./QualificationDialog";
import { saveFailureMessage } from "./shared";

/** Whether the qualification dialog offers HEMA Ratings conditions on this
 *  row. A saved identity is answered by the category the server resolved; one
 *  edited in the draft or not yet saved by the taxonomy — steel weapons HEMA
 *  Ratings rates officially — and the server names the category on save. */
export function ratingsOffer(row: DisciplineRow, detail: TournamentDetail): RatingsOffer {
  if (row.kind === "team") return { accepted: false, reason: "team" };
  const original = row.isNew ? undefined : originalOf(row, detail);
  const identitySaved =
    original !== undefined &&
    original.kind === row.kind &&
    original.weapon === row.weapon &&
    original.gender === row.gender &&
    original.material === row.material;
  if (identitySaved) {
    return original.hr_category
      ? { accepted: true, category: original.hr_category }
      : { accepted: false, reason: "unrated" };
  }
  const rated =
    LEGACY_WEAPONS[row.weapon] !== undefined &&
    !UNRATED_WEAPONS.has(row.weapon) &&
    row.material === "";
  return rated ? { accepted: true, category: null } : { accepted: false, reason: "unrated" };
}

/** A refused row save, stated on the row. A refused qualification condition is
 *  named by its place and its words, so the organizer can find the one to
 *  remove (spec qualification-criteria: the refusal names the condition). */
export function disciplineSaveFailure(
  err: unknown,
  fieldErrors: FieldErrorValue[],
  row: DisciplineRow,
  mode: TournamentFlags | null,
  t: TFunction,
): string {
  const isQualification = (error: FieldErrorValue) =>
    error.field === "qualification" || error.field.startsWith("qualification.");
  const conditions = fieldErrors.filter(isQualification);
  if (conditions.length === 0) return saveFailureMessage(err, fieldErrors, mode, t);
  const rest = fieldErrors.filter((error) => !isQualification(error));
  const named = conditions.map((error) => {
    const message = t(`validation.${error.code}`, error.params);
    const index = /^qualification\.(\d+)/.exec(error.field)?.[1];
    if (index === undefined) return message;
    const n = Number(index) + 1;
    const criterion = row.qualification[Number(index)];
    return criterion === undefined
      ? t("setup.disciplines.qualificationRefused", { n, message })
      : t("setup.disciplines.qualificationRefusedNamed", {
          n,
          condition: conditionText(criterion, t),
          message,
        });
  });
  return [...(rest.length > 0 ? [saveFailureMessage(err, rest, mode, t)] : []), ...named].join(" ");
}
