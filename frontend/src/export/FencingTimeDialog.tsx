import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { ApiError, api, type FencingTimeEvent, type FencingTimeWeapon } from "../api";
import Modal from "../Modal";
import { saveBlob } from "./roster";

/** Fencing Time's weapons under its own names, which it shows in no other
 *  language. */
const WEAPONS: FencingTimeWeapon[] = ["Epee", "Foil", "Saber"];

/** Which of Fencing Time's three weapons each discipline runs under. The
 *  server offers one for each; the choice belongs to this download and is not
 *  stored. */
export default function FencingTimeDialog({
  slug,
  active,
  onClose,
}: {
  slug: string;
  /** The tabs' active-only switch, which the file follows. */
  active: boolean;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const [events, setEvents] = useState<FencingTimeEvent[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.fencingTimeEvents(slug).then(setEvents, () => setError(t("export.failed")));
  }, [slug, t]);

  function choose(discipline: string, weapon: FencingTimeWeapon) {
    setEvents(
      (current) =>
        current?.map((event) => (event.slug === discipline ? { ...event, weapon } : event)) ?? null,
    );
  }

  async function download(chosen: FencingTimeEvent[]) {
    setBusy(true);
    setError(null);
    try {
      const weapons = Object.fromEntries(chosen.map((event) => [event.slug, event.weapon]));
      saveBlob(await api.exportFencingTime(slug, { active, weapons }), `${slug}.ftx4`);
      onClose();
    } catch (failure) {
      const nobody = failure instanceof ApiError && failure.detail === "nobody_to_export";
      setError(t(nobody ? "export.fencingTimeNobody" : "export.failed"));
      setBusy(false);
    }
  }

  return (
    <Modal onClose={onClose}>
      <div className="modal">
        <h2>{t("export.fencingTimeDialog.title")}</h2>
        <p>{t("export.fencingTimeDialog.weapons")}</p>
        {events?.map((event) => (
          <label key={event.slug} className="form-field">
            <span>{event.name}</span>
            <select
              value={event.weapon}
              onChange={(change) => {
                const weapon = WEAPONS.find((known) => known === change.target.value);
                if (weapon !== undefined) choose(event.slug, weapon);
              }}
            >
              {WEAPONS.map((weapon) => (
                <option key={weapon} value={weapon}>
                  {weapon}
                </option>
              ))}
            </select>
          </label>
        ))}
        <p className="rail-hint">{t("export.fencingTimeDialog.scope")}</p>
        {error && <p className="login-error">{error}</p>}
        <div className="modal-actions">
          <button type="button" className="secondary" onClick={onClose}>
            {t("common.cancel")}
          </button>
          <button
            type="button"
            className="btn-primary"
            disabled={busy || events === null}
            onClick={() => events !== null && void download(events)}
          >
            {t("export.fencingTimeDialog.download")}
          </button>
        </div>
      </div>
    </Modal>
  );
}
