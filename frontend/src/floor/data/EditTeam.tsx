import { IconX } from "@tabler/icons-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import Modal from "../../Modal";
import RosterMemberDialog from "../../RosterMemberDialog";
import type { DataSheet, NewSheetPerson, SheetMember, SheetTeam } from "../floorApi";
import RowAction from "../RowAction";

/** One fencer of the draft: someone on the floor, by key, or a newcomer the
 *  server will bind by HR ID or create when the window is saved. */
interface Line {
  id: string;
  name: string;
  club: string | null;
  hrId: number | null;
  sent: SheetMember;
}

/** "Upravit": a team's name and who fences for it today (spec floor-data, The
 *  sheet is the floor's to correct). A fencer already on the floor is taken
 *  out or put in but not renamed here: a name is the person's, in every
 *  discipline, and is corrected in its cell. The draft may pass outside the
 *  team's bounds, so one fencer can be swapped for another; only saving is
 *  held to them. */
export default function EditTeam({
  sheet,
  team,
  onSave,
  onClose,
}: {
  sheet: DataSheet;
  team: SheetTeam;
  /** Resolves false where the server refused, so the window stays open. */
  onSave: (name: string, members: SheetMember[]) => Promise<boolean>;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const [name, setName] = useState(team.name);
  const [lines, setLines] = useState<Line[]>(() =>
    team.members.map((member) => ({
      id: member.person,
      name: member.name,
      club: member.club,
      hrId: member.hr_id,
      sent: { person_key: member.person },
    })),
  );
  const [fresh, setFresh] = useState(0);
  const [naming, setNaming] = useState(false);
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);

  const min = sheet.discipline.team_min ?? 1;
  const max = sheet.discipline.team_max ?? null;
  // a person fences for one team in a discipline
  const taken = new Set([
    ...sheet.teams
      .filter((other) => other.key !== team.key)
      .flatMap((other) => other.members.map((member) => member.person)),
    ...lines.map((line) => line.id),
  ]);
  const free = sheet.persons.filter((person) => !taken.has(person.key));
  const unchanged =
    lines.length === team.members.length &&
    lines.every((line, index) => line.id === team.members[index]?.person);
  const within = lines.length >= min && (max === null || lines.length <= max);

  function pick(key: string) {
    const person = free.find((candidate) => candidate.key === key);
    if (person === undefined) return;
    // someone taken out in this draft comes back with what the sheet states
    const before = team.members.find((member) => member.person === key);
    setLines([
      ...lines,
      {
        id: key,
        name: person.name,
        club: person.club,
        hrId: before?.hr_id ?? null,
        sent: { person_key: key },
      },
    ]);
  }

  function addNew(person: NewSheetPerson) {
    setNaming(false);
    setFresh(fresh + 1);
    setLines([
      ...lines,
      {
        id: `new:${fresh}`,
        name: person.name,
        club: person.club ?? null,
        hrId: person.hr_id ?? null,
        sent: { person },
      },
    ]);
  }

  async function submit() {
    setSaving(true);
    setFailed(false);
    const saved = await onSave(
      name.trim(),
      lines.map((line) => line.sent),
    );
    setSaving(false);
    if (saved) onClose();
    else setFailed(true);
  }

  return (
    <>
      <Modal onClose={onClose}>
        <div className="modal modal-wide">
          <h2>{t("floor.data.editTeam", { team: team.name })}</h2>
          <div className="form-fields">
            <label className="form-field">
              <span>{t("floor.data.teamName")}</span>
              <input
                value={name}
                maxLength={200}
                onChange={(event) => setName(event.target.value)}
              />
            </label>
          </div>
          <ul className="detail-list team-edit-members">
            {lines.map((line) => (
              <li key={line.id}>
                <span>{line.name}</span>
                <span className="muted">{line.hrId !== null ? `HR ${line.hrId}` : ""}</span>
                <span className="muted">{line.club ?? ""}</span>
                <RowAction
                  icon={IconX}
                  label={t("floor.data.takeOut", { name: line.name })}
                  onClick={() => setLines(lines.filter((other) => other.id !== line.id))}
                />
              </li>
            ))}
          </ul>
          <p className={within || unchanged ? "rail-hint" : "field-error"} role="status">
            {t("floor.data.lineupCount", {
              count: lines.length,
              range: max === null ? `${min}+` : min === max ? String(min) : `${min}–${max}`,
            })}
          </p>
          <div className="form-fields">
            {free.length > 0 && (
              <label className="form-field">
                <span>{t("floor.data.onTheFloor")}</span>
                <select value="" onChange={(event) => pick(event.target.value)}>
                  <option value="">{t("floor.data.pickPerson")}</option>
                  {free.map((person) => (
                    <option key={person.key} value={person.key}>
                      {person.club ? `${person.name} (${person.club})` : person.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <button type="button" className="secondary" onClick={() => setNaming(true)}>
              {t("roster.add")}
            </button>
          </div>
          {failed && (
            <p className="save-bar-error" role="alert">
              {t("floor.data.editRefused")}
            </p>
          )}
          <div className="modal-actions">
            <button type="button" className="secondary" onClick={onClose}>
              {t("common.cancel")}
            </button>
            <button
              type="button"
              className="btn-primary"
              disabled={saving || name.trim() === "" || !(within || unchanged)}
              onClick={() => void submit()}
            >
              {t("floor.data.saveTeam")}
            </button>
          </div>
        </div>
      </Modal>
      {naming && (
        <RosterMemberDialog initial={null} onConfirm={addNew} onClose={() => setNaming(false)} />
      )}
    </>
  );
}
