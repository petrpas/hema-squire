import type { TFunction } from "i18next";

import type { SkeletonDay } from "../floorApi";
import { errorSentence, type FieldErrors } from "../setup/shared";

/** The one form a refused skeleton's field paths are kept in, `<day>.segments.…`:
 *  the request model names the day under `days.`, and asking puts `skeleton.`
 *  before that, while the server's own checks name the day alone (design
 *  fix-plan-leave-dialog D1). A pool count's `k.<discipline>` stays as it is. */
export function skeletonErrors(errors: FieldErrors): FieldErrors {
  return Object.fromEntries(
    Object.entries(errors).map(([path, error]) => [
      path.replace(/^skeleton\./, "").replace(/^days\./, ""),
      error,
    ]),
  );
}

/** The segment a path lies in, by day and place in the order; null where the
 *  refusal concerns none. */
function segmentAt(path: string): { day: number; segment: number } | null {
  const [day, kind, segment] = path.split(".");
  if (kind !== "segments" || segment === undefined) return null;
  return { day: Number(day), segment: Number(segment) };
}

/** A segment in words: its number and its name, its day where there are more. */
export function segmentWhere(
  t: TFunction,
  days: SkeletonDay[],
  day: number,
  segment: number,
): string {
  const name = days[day]?.segments[segment]?.name.trim() ?? "";
  const values = { day: day + 1, number: segment + 1, name };
  if (name === "") {
    return t(`floor.plan.check.${days.length > 1 ? "whereDayUnnamed" : "whereUnnamed"}`, values);
  }
  return t(`floor.plan.check.${days.length > 1 ? "whereDay" : "where"}`, values);
}

/** Each refusal of a skeleton save as a sentence, naming its segment where it
 *  concerns one: what the leave dialog and Kostra's context box both say. */
export function refusalTexts(t: TFunction, errors: FieldErrors, days: SkeletonDay[]): string[] {
  return Object.keys(errors).flatMap((path) => {
    const text = errorSentence(t, errors, path);
    if (text === null) return [];
    const at = segmentAt(path);
    return [at === null ? text : `${segmentWhere(t, days, at.day, at.segment)}: ${text}`];
  });
}

/** The first refused segment, by day and then by order. */
export function firstRefused(errors: FieldErrors): { day: number; segment: number } | null {
  const places = Object.keys(errors).flatMap((path) => segmentAt(path) ?? []);
  places.sort((a, b) => a.day - b.day || a.segment - b.segment);
  return places[0] ?? null;
}
