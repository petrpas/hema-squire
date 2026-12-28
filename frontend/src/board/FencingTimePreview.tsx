import { useState } from "react";
import { useTranslation } from "react-i18next";

import Modal from "../Modal";
import type { FencingTimeEvent, Replacing } from "./boardApi";
import ReplaceWarning from "./ReplaceWarning";
import { momentText } from "./refusal";

/** A Fencing Time file's events, before one becomes the discipline's source.
 *  The organizer says which it is, since the file knows no HEMA discipline;
 *  the only one that can be loaded comes chosen. An event that cannot be is
 *  listed with its reason (spec board-sources, A Fencing Time file is loaded
 *  only through its preview). */
export default function FencingTimePreview({
  fileName,
  discipline,
  events,
  replacing,
  error,
  busy,
  onConfirm,
  onClose,
}: {
  fileName: string;
  discipline: string;
  events: FencingTimeEvent[];
  replacing: Replacing;
  error: string | null;
  busy: boolean;
  onConfirm: (event: string) => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const [chosen, setChosen] = useState<string | null>(() => {
    const loadable = events.filter((event) => event.reason === null);
    return loadable.length === 1 ? (loadable[0]?.guid ?? null) : null;
  });
  const samples = events.find((event) => event.guid === chosen)?.samples ?? [];

  return (
    <Modal onClose={onClose}>
      <div className="modal board-preview">
        <h2>{t("board.fencingTime.title", { file: fileName })}</h2>
        <fieldset className="board-events">
          <legend className="rail-hint">{t("board.fencingTime.hint", { discipline })}</legend>
          {events.map((event) => (
            <label key={event.guid}>
              <input
                type="radio"
                name="fencing-time-event"
                value={event.guid}
                checked={event.guid === chosen}
                disabled={busy || event.reason !== null}
                onChange={() => setChosen(event.guid)}
              />
              <span className={event.reason === null ? undefined : "muted"}>
                <EventFacts event={event} />
                {event.reason !== null && <> · {t(`board.fencingTime.reason.${event.reason}`)}</>}
              </span>
            </label>
          ))}
        </fieldset>
        {samples.length > 0 && (
          <div className="sheet-scroll">
            <table className="sheet-table" aria-label={t("board.fencingTime.samples")}>
              <thead>
                <tr>
                  <th>{t("board.role.place")}</th>
                  <th>{t("board.role.name")}</th>
                  <th>{t("board.role.club")}</th>
                  <th>{t("board.role.nationality")}</th>
                </tr>
              </thead>
              <tbody>
                {samples.map((row) => (
                  // two rows of one name are the server's to refuse, on loading
                  <tr key={`${row.place} ${row.name}`}>
                    <td>{row.place ?? ""}</td>
                    <td>{row.name}</td>
                    <td>{row.club ?? ""}</td>
                    <td>{row.nationality ?? ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {replacing.has_source && <ReplaceWarning replacing={replacing} />}
        {error && <p className="field-error">{error}</p>}
        <div className="modal-actions">
          <button type="button" className="secondary" onClick={onClose}>
            {t("common.cancel")}
          </button>
          <button
            type="button"
            className="btn-primary"
            disabled={chosen === null || busy}
            onClick={() => chosen !== null && onConfirm(chosen)}
          >
            {t("board.preview.load")}
          </button>
        </div>
      </div>
    </Modal>
  );
}

/** The event by its name where it has one, and by what tells it from the
 *  file's others. A weapon or gender we have no word for reads as written. */
function EventFacts({ event }: { event: FencingTimeEvent }) {
  const { t, i18n } = useTranslation();
  const facts = [
    event.name,
    event.weapon && t(`board.fencingTime.weapon.${event.weapon}`, { defaultValue: event.weapon }),
    event.gender && t(`board.fencingTime.gender.${event.gender}`, { defaultValue: event.gender }),
    event.start !== null && momentText(event.start, i18n.language),
    t("board.fencingTime.fencers", { count: event.fencers }),
  ];
  return <>{facts.filter(Boolean).join(" · ")}</>;
}
