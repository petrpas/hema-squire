import { IconArrowUp, IconSearch, IconX } from "@tabler/icons-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { RosterMemberFields } from "../api";
import RosterMemberDialog from "../RosterMemberDialog";
import { type DraftRow, draftRow } from "../roster";

/** A roster as the organizer edits it: one row per member in order, each with
 *  its name, the HEMA Ratings identity it is bound to, and the actions to move
 *  it up, bind it through the search, or remove it; and a member added through
 *  the same search, while the roster has room.
 *
 *  Shared by the roster editor of a team already entered and the entry of a
 *  new one, so a member is named the same way in both (design
 *  add-hand-entered-teams D4). The draft is the caller's, who saves it. */
export default function RosterRows({
  members,
  onChange,
  max,
}: {
  members: DraftRow[];
  onChange: (next: DraftRow[]) => void;
  /** The discipline's maximum roster size. */
  max: number;
}) {
  const { t } = useTranslation();
  const [dialog, setDialog] = useState<{ index: number | null } | null>(null);

  function moveUp(index: number) {
    if (index <= 0) return;
    const next = [...members];
    const above = next[index - 1];
    const member = next[index];
    if (above === undefined || member === undefined) return;
    next[index - 1] = member;
    next[index] = above;
    onChange(next);
  }

  function confirmDialog(member: RosterMemberFields) {
    const index = dialog?.index ?? null;
    onChange(
      index === null
        ? [...members, draftRow(member)]
        : // rebinding corrects the member in that row; it is not a different
          // person, so its identity stays
          members.map((m, i) => (i === index ? { ...member, id: m.id, rowId: m.rowId } : m)),
    );
    setDialog(null);
  }

  return (
    <>
      <ul className="detail-list">
        {members.map((member, index) => (
          <li key={member.rowId}>
            <div className="checklist-row team-row">
              <input
                className="cell-input"
                value={member.name}
                onChange={(event) =>
                  onChange(
                    members.map((m, i) => (i === index ? { ...m, name: event.target.value } : m)),
                  )
                }
              />
              <span className="muted roster-hrid">
                {member.hr_id !== null ? `HR ${member.hr_id}` : ""}
              </span>
              <span className="muted roster-club">{member.club ?? ""}</span>
              <span className="muted roster-nationality">{member.nationality ?? ""}</span>
              <button
                type="button"
                className="row-action"
                title={t("actions.moveUp")}
                disabled={index === 0}
                onClick={() => moveUp(index)}
              >
                <IconArrowUp size={16} stroke={1.5} />
              </button>
              <button
                type="button"
                className="row-action"
                title={t("roster.rebind")}
                onClick={() => setDialog({ index })}
              >
                <IconSearch size={16} stroke={1.5} />
              </button>
              <button
                type="button"
                className="row-action"
                title={t("actions.delete")}
                onClick={() => onChange(members.filter((_, i) => i !== index))}
              >
                <IconX size={16} stroke={1.5} />
              </button>
            </div>
          </li>
        ))}
      </ul>

      {members.length < max && (
        <button type="button" className="link-button" onClick={() => setDialog({ index: null })}>
          {t("roster.add")}
        </button>
      )}

      {dialog && (
        <RosterMemberDialog
          initial={dialog.index === null ? null : (members[dialog.index] ?? null)}
          onConfirm={confirmDialog}
          onClose={() => setDialog(null)}
        />
      )}
    </>
  );
}
