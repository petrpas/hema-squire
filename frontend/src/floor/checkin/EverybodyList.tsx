import { useId, useState } from "react";
import { useTranslation } from "react-i18next";

import type { DeskEntry, DeskPerson } from "../floorApi";
import { useNarrow } from "../useNarrow";
import { absentKeys, type Order, stillMissing, unpaidDisciplines } from "./deskModel";
import { NameHeading } from "./NameHeading";

/** "Všichni": who came. Every fencer once, with the only tick at the desk
 *  (spec floor-checkin, The desk ticks persons, once). Mounted afresh when the
 *  filter is switched, which is when it notes who was absent. */
export function EverybodyList({
  persons,
  matches,
  names,
  missing,
  order,
  onOrder,
  onArrive,
}: {
  /** Everybody, in the desk's order. */
  persons: DeskPerson[];
  matches: (person: DeskPerson) => boolean;
  /** The disciplines' names by id. */
  names: Map<number, string>;
  /** "Jen nepřítomní" is on. */
  missing: boolean;
  order: Order;
  onOrder: (next: Order) => void;
  onArrive: (person: DeskPerson, here: boolean) => void;
}) {
  const { t } = useTranslation();
  const narrow = useNarrow();
  const id = useId();
  const [absentBefore] = useState(() => absentKeys(persons));
  const shown = (missing ? stillMissing(persons, absentBefore) : persons).filter(matches);

  if (shown.length === 0) return <p className="muted">{t("floor.checkin.nobody")}</p>;

  function paid(person: DeskPerson): string {
    const unpaid = unpaidDisciplines(person);
    if (unpaid.length === 0) return t("export.yes");
    if (person.entries.every((entry) => !entry.paid)) return t("export.no");
    const which = unpaid.map((discipline) => names.get(discipline) ?? "").join(", ");
    return `${t("export.no")} (${which})`;
  }

  function entered(person: DeskPerson) {
    return person.entries.map((entry, index) => (
      <span key={`${entry.entry_key}-${entry.discipline_id}`}>
        {index > 0 && ", "}
        <EnteredDiscipline
          entry={entry}
          name={names.get(entry.discipline_id) ?? ""}
          arrived={person.arrived}
        />
      </span>
    ));
  }

  return (
    <table className="sheet-table floor-desk">
      <thead>
        <tr>
          <th scope="col" className="desk-tick">
            {t("floor.checkin.arrived")}
          </th>
          <NameHeading order={order} onOrder={onOrder} />
          {!narrow && <th scope="col">{t("floor.data.club")}</th>}
          {!narrow && <th scope="col">{t("floor.checkin.entries")}</th>}
          <th scope="col" className="desk-paid">
            {t("floor.checkin.paid")}
          </th>
        </tr>
      </thead>
      <tbody>
        {shown.map((person) => (
          <tr key={person.key}>
            <td className="desk-tick">
              <label htmlFor={`${id}-${person.key}`}>
                <input
                  id={`${id}-${person.key}`}
                  type="checkbox"
                  aria-label={t("floor.checkin.tick", { name: person.name })}
                  checked={person.arrived}
                  onChange={(event) => onArrive(person, event.target.checked)}
                />
              </label>
            </td>
            <th scope="row" className="desk-tick-name">
              <label htmlFor={`${id}-${person.key}`}>
                <span className="desk-name">{person.name}</span>
                {narrow && person.club && <span className="desk-club">{person.club}</span>}
              </label>
              {narrow && <span className="desk-entered">{entered(person)}</span>}
            </th>
            {!narrow && <td>{person.club}</td>}
            {!narrow && <td>{entered(person)}</td>}
            <td>{paid(person)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** One discipline in a person's row: struck through once withdrawn from, in
 *  italics where they do not enter it for another reason. */
function EnteredDiscipline({
  entry,
  name,
  arrived,
}: {
  entry: DeskEntry;
  name: string;
  arrived: boolean;
}) {
  const { t } = useTranslation();
  const inside = [entry.team, entry.fielded ? null : t("floor.checkin.outsideLineup")].filter(
    (part) => part !== null,
  );
  const text = inside.length > 0 ? `${name} (${inside.join(", ")})` : name;
  if (entry.withdrawn) {
    return (
      <>
        <s>{text}</s>
        <span className="visually-hidden"> {t("floor.checkin.withdrawn")}</span>
      </>
    );
  }
  if (entry.enters) return <>{text}</>;
  return (
    <>
      <span className="desk-out">{text}</span>
      {/* the tick already says who has not come */}
      {arrived && <span className="visually-hidden"> {t("floor.checkin.staysOut")}</span>}
    </>
  );
}
