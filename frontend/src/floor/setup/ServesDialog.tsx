import { useTranslation } from "react-i18next";

import Modal from "../../Modal";
import type { FloorDiscipline, Serves } from "../floorApi";

type Role = "no" | "side" | "main" | "finals";

const ROLES = ["no", "side", "main", "finals"] as const;

/** What an official is in each discipline: a role, "ne", "vedlejší",
 *  "hlavní" or "finálový", and beside it a "rezerva" tick, offered with
 *  vedlejší or hlavní only (spec floor-setup, Officials and their
 *  availability). Main is per discipline; finálový is hlavní and taken first
 *  on the finals. The choice is its tab's draft: closing saves nothing. */
export function ServesDialog({
  title,
  note,
  serves,
  disciplines,
  onChange,
  onClose,
}: {
  title: string;
  /** what the roles and a reserve mean */
  note: string;
  serves: Serves[];
  disciplines: FloorDiscipline[];
  onChange: (serves: Serves[]) => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();

  function find(discipline: number): Serves | undefined {
    return serves.find((s) => s.discipline_id === discipline);
  }

  function replace(discipline: number, next: Serves | null) {
    const rest = serves.filter((s) => s.discipline_id !== discipline);
    const all = next === null ? rest : [...rest, next];
    // kept in discipline order, as the server lists them
    const order = disciplines.map((d) => d.id);
    onChange(all.sort((a, b) => order.indexOf(a.discipline_id) - order.indexOf(b.discipline_id)));
  }

  function choose(discipline: number, role: Role) {
    const reserve = role !== "finals" && (find(discipline)?.reserve ?? false);
    replace(
      discipline,
      role === "no"
        ? null
        : {
            discipline_id: discipline,
            reserve,
            main: role !== "side",
            finals: role === "finals",
          },
    );
  }

  function reserve(discipline: number, on: boolean) {
    const found = find(discipline);
    if (found === undefined) return;
    replace(discipline, { ...found, reserve: on });
  }

  return (
    <Modal onClose={onClose}>
      <div className="modal floor-serves-dialog">
        <h2>{title}</h2>
        <table className="sheet-table">
          <thead>
            <tr>
              <th scope="col">{t("floor.setup.serves.discipline")}</th>
              {ROLES.map((role) => (
                <th key={role} scope="col">
                  {t(`floor.setup.serves.${role}`)}
                </th>
              ))}
              <th scope="col" className="floor-serves-reserve">
                {t("floor.setup.serves.reserve")}
              </th>
            </tr>
          </thead>
          <tbody>
            {disciplines.map((discipline) => {
              const role = roleOf(find(discipline.id));
              return (
                <tr key={discipline.id}>
                  <th scope="row">{discipline.name}</th>
                  {ROLES.map((each) => (
                    <td key={each}>
                      <input
                        type="radio"
                        name={`serves-${discipline.id}`}
                        aria-label={`${discipline.name}: ${t(`floor.setup.serves.${each}`)}`}
                        checked={role === each}
                        onChange={() => choose(discipline.id, each)}
                      />
                    </td>
                  ))}
                  <td className="floor-serves-reserve">
                    <input
                      type="checkbox"
                      aria-label={t("floor.setup.serves.reserveOf", { name: discipline.name })}
                      disabled={role !== "side" && role !== "main"}
                      checked={find(discipline.id)?.reserve ?? false}
                      onChange={(event) => reserve(discipline.id, event.target.checked)}
                    />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        <p className="muted floor-serves-note">{note}</p>
        <div className="modal-actions floor-day-actions">
          <button type="button" className="btn-primary" onClick={onClose}>
            {t("floor.setup.done")}
          </button>
        </div>
      </div>
    </Modal>
  );
}

function roleOf(served: Serves | undefined): Role {
  if (served === undefined) return "no";
  if (served.finals) return "finals";
  return served.main ? "main" : "side";
}

/** The words a serves list is told in. */
export interface ServesWords {
  side: string;
  main: string;
  finals: string;
  reserve: string;
  none: string;
}

/** What a serves list reads as on its row:
 *  "Longsword (finálový), Sabre (vedlejší, rezerva)". */
export function servesText(
  serves: Serves[],
  disciplines: FloorDiscipline[],
  words: ServesWords,
): string {
  const named = serves
    .map((s) => {
      const discipline = disciplines.find((d) => d.id === s.discipline_id);
      if (discipline === undefined) return null;
      const role = roleOf(s);
      const told = role === "no" ? [] : [words[role]];
      if (s.reserve) told.push(words.reserve);
      return `${discipline.name} (${told.join(", ")})`;
    })
    .filter((name): name is string => name !== null);
  return named.join(", ") || words.none;
}
