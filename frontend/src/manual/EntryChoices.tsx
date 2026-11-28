import { useTranslation } from "react-i18next";

import type { Discipline, ExtraItem } from "../api";

function toggled(list: string[], value: string): string[] {
  return list.includes(value) ? list.filter((item) => item !== value) : [...list, value];
}

/** What the hand entry enters the person into, from the tournament's own
 *  structure: its individual disciplines, the participation condition where it
 *  can govern anything, the items it lends, and the afterparty where it holds
 *  one. A choice the tournament does not offer is never presented (spec
 *  etl-console, Manual entry fields follow the tournament's structure). */
export default function EntryChoices({
  offered,
  disciplines,
  onDisciplines,
  offersCondition,
  together,
  onTogether,
  lent,
  rentals,
  onRentals,
  holdsAfterparty,
  afterparty,
  onAfterparty,
}: {
  /** The tournament's individual disciplines; teams are entered apart. */
  offered: Discipline[];
  disciplines: string[];
  onDisciplines: (next: string[]) => void;
  offersCondition: boolean;
  together: boolean;
  onTogether: (next: boolean) => void;
  lent: ExtraItem[];
  rentals: string[];
  onRentals: (next: string[]) => void;
  holdsAfterparty: boolean;
  afterparty: boolean;
  onAfterparty: (next: boolean) => void;
}) {
  const { t } = useTranslation();

  return (
    <>
      {offered.length > 0 && (
        <fieldset className="form-field">
          <legend>{t("column.disciplines")}</legend>
          {offered.map((discipline) => (
            <label key={discipline.slug} className="checkbox-chip">
              <input
                type="checkbox"
                checked={disciplines.includes(discipline.slug)}
                onChange={() => onDisciplines(toggled(disciplines, discipline.slug))}
              />
              <span>{discipline.name}</span>
            </label>
          ))}
        </fieldset>
      )}
      {offersCondition && (
        <label className="checkbox-chip">
          <input
            type="checkbox"
            checked={together}
            onChange={(event) => onTogether(event.target.checked)}
          />
          <span>{t("form.condition.label")}</span>
        </label>
      )}

      {lent.length > 0 && (
        <fieldset className="form-field">
          <legend>{t("column.weapon_rentals")}</legend>
          {lent.map((item) => (
            <label key={item.id} className="checkbox-chip">
              <input
                type="checkbox"
                checked={rentals.includes(item.name)}
                onChange={() => onRentals(toggled(rentals, item.name))}
              />
              <span>{item.name}</span>
            </label>
          ))}
        </fieldset>
      )}

      {holdsAfterparty && (
        <label className="checkbox-chip">
          <input
            type="checkbox"
            checked={afterparty}
            onChange={(event) => onAfterparty(event.target.checked)}
          />
          <span>{t("column.afterparty")}</span>
        </label>
      )}
    </>
  );
}
