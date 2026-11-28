import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { api, type ItemAvailability, type TournamentDetail } from "../api";
import FieldError, { invalidProps } from "../FieldError";
import ItemSections, { extrasPayload, unansweredItem } from "../ItemSections";
import Modal from "../Modal";
import { nowInZone } from "../manual/nowInZone";
import { refusalText } from "../manual/refusalText";
import { type DraftRow, toRosterInput } from "../roster";
import { useFieldValidation } from "../useFieldValidation";
import { apiErrors, checkString } from "../validation";
import RosterRows from "./RosterRows";

/** A team entered by hand: what a team that registered on paper, by e-mail or
 *  at the door consists of — its discipline, its name, its members and the
 *  items it takes — and who registered it, as a contact (spec team-disciplines,
 *  A team entered by hand).
 *
 *  It is the console's hand entry underneath, so the team is created and
 *  placed exactly as a submitted one; the members are then saved as the
 *  organizer's own roster edit, through the route the roster editor uses, and
 *  logged as one (design add-hand-entered-teams D4, D8). */
export default function TeamEntryDialog({
  detail,
  slug,
  initialDiscipline,
  onEntered,
  onClose,
}: {
  detail: TournamentDetail;
  slug: string;
  /** The team discipline the Teams tab was showing. */
  initialDiscipline: string | undefined;
  onEntered: () => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const { errors, touch, clearIfValid, validateAll, applyApiErrors } = useFieldValidation();
  const teamDisciplines = detail.disciplines.filter((discipline) => discipline.kind === "team");
  const [disciplineSlug, setDisciplineSlug] = useState(
    () => initialDiscipline ?? teamDisciplines[0]?.slug ?? "",
  );
  const [teamName, setTeamName] = useState("");
  const [members, setMembers] = useState<DraftRow[]>([]);
  const [itemQty, setItemQty] = useState<Record<number, number>>({});
  const [itemOption, setItemOption] = useState<Record<number, string>>({});
  const [places, setPlaces] = useState<ItemAvailability[]>([]);
  const [registrant, setRegistrant] = useState("");
  const [email, setEmail] = useState("");
  const [registeredAt, setRegisteredAt] = useState(() => nowInZone(detail.timezone));
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [refusal, setRefusal] = useState<string | null>(null);
  // the team stands, its roster did not save: only closing is left to offer
  const [rosterFailed, setRosterFailed] = useState(false);

  const discipline = teamDisciplines.find((candidate) => candidate.slug === disciplineSlug);

  useEffect(() => {
    if (detail.extra_items.length === 0) return;
    api.itemAvailability(slug).then(setPlaces, () => setPlaces([]));
  }, [detail.extra_items.length, slug]);

  const checkTeamName = () =>
    checkString("team_name", "TeamEntryIn.name", teamName, { required: true });
  // who registered the team is optional: a registration must be held under a
  // name, and without one it is held under the team's own
  const checkRegistrant = () =>
    registrant.trim() === "" ? null : checkString("name", "ManualEntryIn.name", registrant);
  const checkNotes = () => checkString("notes", "ManualEntryIn.notes", notes, { multiline: true });

  async function submit() {
    setRefusal(null);
    if (validateAll([checkTeamName, checkRegistrant, checkNotes]) > 0) return;
    if (members.some((member) => member.name.trim() === "")) {
      setRefusal(t("teamEntry.memberNameRequired"));
      return;
    }
    const unanswered = unansweredItem(detail.extra_items, itemQty, itemOption);
    if (unanswered) {
      setRefusal(
        t("form.optionRequired", { label: unanswered.option_label, item: unanswered.name }),
      );
      return;
    }
    setBusy(true);
    try {
      const created = await api.createManualRow(slug, {
        name: registrant.trim() || teamName.trim(),
        email: email.trim() || null,
        registered_at: registeredAt || null,
        disciplines: [],
        teams: [{ slug: disciplineSlug, name: teamName.trim() }],
        extras: extrasPayload(itemQty, itemOption),
        weapon_rentals: [],
        afterparty: false,
        notes: notes.trim() || null,
      });
      const teamId = created.team_ids[0];
      if (members.length > 0 && teamId !== undefined) {
        try {
          await api.consoleUpdateRoster(slug, teamId, members.map(toRosterInput));
        } catch {
          // the team is entered; what failed is its roster, which the team's
          // row fills as well as this dialog would
          onEntered();
          setRosterFailed(true);
          return;
        }
      }
      onEntered();
      onClose();
    } catch (error) {
      const fields = apiErrors(error);
      if (fields.length > 0) applyApiErrors(fields);
      else setRefusal(refusalText(t, error));
    } finally {
      setBusy(false);
    }
  }

  if (rosterFailed) {
    return (
      <Modal onClose={onClose}>
        <div className="modal">
          <h2>{t("teamEntry.title")}</h2>
          <p className="login-error">{t("teamEntry.rosterNotSaved")}</p>
          <div className="modal-actions">
            <button type="button" className="secondary" onClick={onClose}>
              {t("common.close")}
            </button>
          </div>
        </div>
      </Modal>
    );
  }

  return (
    <Modal onClose={onClose}>
      <div className="modal modal-wide">
        <h2>{t("teamEntry.title")}</h2>
        <p className="rail-hint">{t("teamEntry.registersHint")}</p>
        <div className="form-fields">
          {/* one team discipline is the common case, and asks nothing */}
          {teamDisciplines.length > 1 && (
            <label className="form-field">
              <span>{t("teamEntry.discipline")}</span>
              <select
                value={disciplineSlug}
                onChange={(event) => setDisciplineSlug(event.target.value)}
              >
                {teamDisciplines.map((candidate) => (
                  <option key={candidate.slug} value={candidate.slug}>
                    {candidate.name}
                  </option>
                ))}
              </select>
            </label>
          )}

          <label className="form-field">
            <span>{t("teamEntry.name")}</span>
            <input
              value={teamName}
              onChange={(event) => {
                setTeamName(event.target.value);
                clearIfValid("team_name", checkTeamName);
              }}
              onBlur={() => touch("team_name", checkTeamName)}
              {...invalidProps("team_name", errors.team_name)}
            />
            <FieldError field="team_name" error={errors.team_name} />
          </label>

          <h3 className="register-section">{t("teamEntry.members")}</h3>
          {discipline && (
            <p className="rail-hint">
              {t("form.teams.rosterBounds", { min: discipline.team_min, max: discipline.team_max })}
            </p>
          )}
          {/* a block of its own, so the add-member action keeps its place at
              the start of the line rather than stretching across the form */}
          <div>
            <RosterRows
              members={members}
              onChange={setMembers}
              max={discipline?.team_max ?? Number.POSITIVE_INFINITY}
            />
          </div>

          <ItemSections
            items={detail.extra_items}
            places={places}
            qty={itemQty}
            option={itemOption}
            onQty={(id, qty) => setItemQty((prev) => ({ ...prev, [id]: qty }))}
            onOption={(id, value) => setItemOption((prev) => ({ ...prev, [id]: value }))}
            money={detail}
            overrun
          />

          {/* a contact, not a fencer of the team: no nationality, club or
              HEMA Ratings identity is asked, and nothing puts them on the
              roster (spec team-disciplines, A team entered by hand) */}
          <h3 className="register-section">{t("teamEntry.registrant")}</h3>
          <p className="rail-hint">{t("teamEntry.registrantHint")}</p>
          <label className="form-field">
            <span>{t("column.name")}</span>
            <input
              value={registrant}
              onChange={(event) => {
                setRegistrant(event.target.value);
                clearIfValid("name", checkRegistrant);
              }}
              onBlur={() => touch("name", checkRegistrant)}
              {...invalidProps("name", errors.name)}
            />
            <FieldError field="name" error={errors.name} />
          </label>
          <label className="form-field">
            <span>{t("manualEntry.email")}</span>
            <input
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              {...invalidProps("email", errors.email)}
            />
            <FieldError field="email" error={errors.email} />
          </label>
          <label className="form-field">
            <span>{t("column.registered_at")}</span>
            <input
              type="datetime-local"
              value={registeredAt}
              onChange={(event) => setRegisteredAt(event.target.value)}
              {...invalidProps("registered_at", errors.registered_at)}
            />
            <FieldError field="registered_at" error={errors.registered_at} />
          </label>
          <label className="form-field">
            <span>{t("column.notes")}</span>
            <textarea
              value={notes}
              rows={2}
              onChange={(event) => {
                setNotes(event.target.value);
                clearIfValid("notes", checkNotes);
              }}
              onBlur={() => touch("notes", checkNotes)}
              {...invalidProps("notes", errors.notes)}
            />
            <FieldError field="notes" error={errors.notes} />
          </label>
        </div>

        {refusal && <p className="login-error">{refusal}</p>}

        <div className="modal-actions">
          <button type="button" className="secondary" onClick={onClose}>
            {t("common.cancel")}
          </button>
          <button type="button" className="btn-primary" disabled={busy} onClick={submit}>
            {busy ? t("common.loading") : t("teamEntry.submit")}
          </button>
        </div>
      </div>
    </Modal>
  );
}
