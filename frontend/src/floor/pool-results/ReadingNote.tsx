import { useTranslation } from "react-i18next";

import type { SheetReading } from "../floorApi";

/** What became of the photo of the open pool's sheet (spec floor-sheet-photo,
 *  The organizer checks a reading before it is recorded). */
export function ReadingNote({
  reading,
  busy,
  onDiscard,
}: {
  reading: SheetReading;
  busy: boolean;
  onDiscard: () => void;
}) {
  const { t } = useTranslation();
  return (
    <div className="floor-reading">
      <p>{t(`floor.poolResults.reading.${reading.state}`)}</p>
      {reading.state !== "reading" && (
        <button type="button" className="link-button" disabled={busy} onClick={onDiscard}>
          {t(`floor.poolResults.reading.${reading.state === "failed" ? "dismiss" : "discard"}`)}
        </button>
      )}
    </div>
  );
}
