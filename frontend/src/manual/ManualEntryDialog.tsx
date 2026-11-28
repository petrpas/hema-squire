import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { api, type ItemAvailability, type ManualEntryIn, type TournamentDetail } from "../api";
import FieldError, { invalidProps } from "../FieldError";
import ItemSections, { extrasPayload, unansweredItem } from "../ItemSections";
import Modal from "../Modal";
import { parseInteger } from "../numeric";
import { useFieldValidation } from "../useFieldValidation";
import { apiErrors, checkString } from "../validation";
import EntryChoices from "./EntryChoices";
import IdentityFields from "./IdentityFields";
import { type Identity, identityChecks } from "./identity";
import { nowInZone } from "./nowInZone";
import { refusalText } from "./refusalText";

/** A fencer entered by hand, from the tournament's own structure: its offered
 *  individual disciplines and its items. A choice the tournament does not
 *  offer is never presented (spec etl-console, Manual entry fields follow the
 *  tournament's structure). A team is entered from the Teams tab, in a dialog
 *  of its own (design add-hand-entered-teams D4).
 *
 *  The items follow what the entry becomes: on an automatic tournament a
 *  registration, taking them as the registration form offers them, by
 *  quantity and option; on a manual one a source row, stating rentals by name
 *  and the afterparty as a yes (design add-hand-entered-teams D7).
 *
 *  Acceptance is the server's to decide: the checks here only spare a round
 *  trip for what the client can see, and a refusal the client could not
 *  predict is rendered against the field the server names (design D5).
 */
export default function ManualEntryDialog({
  detail,
  slug,
  onEntered,
  onClose,
}: {
  detail: TournamentDetail;
  slug: string;
  onEntered: () => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const { errors, touch, clearIfValid, validateAll, applyApiErrors } = useFieldValidation();
  const [identity, setIdentity] = useState<Identity>(() => ({
    name: "",
    nationality: "",
    club: "",
    hrId: "",
    email: "",
    registeredAt: nowInZone(detail.timezone),
  }));
  const [disciplines, setDisciplines] = useState<string[]>([]);
  // the participation condition, offered as the registration form offers it:
  // only where an entry is placed, which is an automatic tournament
  const [together, setTogether] = useState(false);
  const [itemQty, setItemQty] = useState<Record<number, number>>({});
  const [itemOption, setItemOption] = useState<Record<number, string>>({});
  const [places, setPlaces] = useState<ItemAvailability[]>([]);
  const [rentals, setRentals] = useState<string[]>([]);
  const [afterparty, setAfterparty] = useState(false);
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [refusal, setRefusal] = useState<string | null>(null);

  const automatic = detail.registrations_kept_by === "squire";
  // a team discipline is entered as a team, from the Teams tab
  const offered = detail.disciplines.filter((discipline) => discipline.kind === "individual");
  const offersCondition = automatic && disciplines.length >= 2;
  // a source row states only what it borrows by name and whether it comes to
  // the afterparty; a registration takes every item, as the form does
  const lent = automatic ? [] : detail.extra_items.filter((item) => item.category === "rental");
  const holdsAfterparty =
    !automatic && detail.extra_items.some((item) => item.category === "afterparty");

  useEffect(() => {
    if (!automatic || detail.extra_items.length === 0) return;
    api.itemAvailability(slug).then(setPlaces, () => setPlaces([]));
  }, [automatic, detail.extra_items.length, slug]);

  const checkNotes = () => checkString("notes", "ManualEntryIn.notes", notes, { multiline: true });

  async function submit() {
    setRefusal(null);
    const invalid = validateAll([...Object.values(identityChecks(identity)), checkNotes]);
    if (invalid > 0) return;
    if (disciplines.length === 0) {
      setRefusal(t("manualEntry.refusal.no_disciplines"));
      return;
    }
    const unanswered = automatic
      ? unansweredItem(detail.extra_items, itemQty, itemOption)
      : undefined;
    if (unanswered) {
      setRefusal(
        t("form.optionRequired", { label: unanswered.option_label, item: unanswered.name }),
      );
      return;
    }
    const parsedHrId = identity.hrId.trim() === "" ? null : parseInteger(identity.hrId);
    const entry: ManualEntryIn = {
      name: identity.name.trim(),
      nationality: identity.nationality.trim() || null,
      club: identity.club.trim() || null,
      hr_id: parsedHrId?.ok ? parsedHrId.value : null,
      email: identity.email.trim() || null,
      registered_at: identity.registeredAt || null,
      disciplines,
      condition: offersCondition && together ? disciplines : [],
      extras: automatic ? extrasPayload(itemQty, itemOption) : [],
      weapon_rentals: rentals,
      afterparty,
      notes: notes.trim() || null,
    };
    setBusy(true);
    try {
      await api.createManualRow(slug, entry);
      onEntered();
      onClose();
    } catch (error) {
      // the server names the field where it can, and the reason where the
      // refusal belongs to no single field
      const fields = apiErrors(error);
      if (fields.length > 0) applyApiErrors(fields);
      else setRefusal(refusalText(t, error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal onClose={onClose}>
      <div className="modal">
        <h2>{t("manualEntry.title")}</h2>
        {automatic && <p className="rail-hint">{t("manualEntry.registersHint")}</p>}
        <div className="form-fields">
          <IdentityFields
            identity={identity}
            onChange={(patch) => setIdentity((prev) => ({ ...prev, ...patch }))}
            errors={errors}
            touch={touch}
            clearIfValid={clearIfValid}
          />

          <EntryChoices
            offered={offered}
            disciplines={disciplines}
            onDisciplines={setDisciplines}
            offersCondition={offersCondition}
            together={together}
            onTogether={setTogether}
            lent={lent}
            rentals={rentals}
            onRentals={setRentals}
            holdsAfterparty={holdsAfterparty}
            afterparty={afterparty}
            onAfterparty={setAfterparty}
          />

          {automatic && (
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
          )}

          <label className="form-field">
            <span>{t("column.notes")}</span>
            <textarea
              value={notes}
              rows={3}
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
            {busy ? t("common.loading") : t("manualEntry.submit")}
          </button>
        </div>
      </div>
    </Modal>
  );
}
