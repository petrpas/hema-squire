import { useTranslation } from "react-i18next";

/** How an entry's state is drawn: upright, in italics or struck through. */
export function stateClass(entry: { withdrawn: boolean; enters: boolean }): string | undefined {
  if (entry.withdrawn) return "row-deleted";
  return entry.enters ? undefined : "desk-out";
}

/** The same state in words, for whoever does not see the drawing (spec
 *  floor-checkin, A discipline's tab shows who enters it). */
export function EntrantState({ entry }: { entry: { withdrawn: boolean; enters: boolean } }) {
  const { t } = useTranslation();
  const word = entry.withdrawn ? "withdrawn" : entry.enters ? "enters" : "staysOut";
  return <span className="visually-hidden">, {t(`floor.checkin.${word}`)}</span>;
}
