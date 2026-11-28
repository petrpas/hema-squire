import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import type { TournamentDetail } from "../api";
import { consolePath } from "../routes";
import ManualEntryDialog from "./ManualEntryDialog";

/** The Fencers tab's own operation: adding a fencer the tournament knows by no
 *  other route (spec etl-console, Where the two source actions live). The Teams
 *  tab opens the same dialog to enter a team; Import offers neither.
 *
 *  A tournament offering no individual discipline has nothing a fencer could be
 *  entered into alone. Its fencers are its teams' members, so on an automatic
 *  tournament the card says where they are added instead, and on a manual one,
 *  where no team can be entered by hand either, it is not drawn (spec
 *  etl-console, Manual entry of a fencer). */
export default function ManualEntryPanel({
  detail,
  slug,
  onEntered,
}: {
  detail: TournamentDetail | null;
  slug: string;
  onEntered: () => void;
}) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const automatic = detail?.registrations_kept_by === "squire";
  // a team tournament: team disciplines and no individual one to enter a
  // fencer into alone
  const kinds = new Set(detail?.disciplines.map((discipline) => discipline.kind));
  const teamsOnly = kinds.has("team") && !kinds.has("individual");

  if (teamsOnly && !automatic) return null;

  return (
    <>
      <section className="rail-card">
        <h2>{t("manualEntry.title")}</h2>
        {teamsOnly ? (
          <p className="rail-hint">
            {t("manualEntry.teamTournament.lead")}
            <Link to={consolePath(slug, "teams")}>{t("manualEntry.teamTournament.link")}</Link>
            {t("manualEntry.teamTournament.tail")}
          </p>
        ) : (
          <>
            <p className="rail-hint">{t("manualEntry.hint")}</p>
            {/* what the entry becomes follows the mode: a registration at once
                on an automatic tournament, which the organizer should know
                before pressing (design manual-entry-registers) */}
            {automatic && <p className="rail-hint">{t("manualEntry.registersHint")}</p>}
            {/* the dialog is built from the tournament's structure, so it opens
                only once that structure has arrived */}
            <button
              type="button"
              className="secondary param-save"
              disabled={detail === null}
              onClick={() => setOpen(true)}
            >
              {t("manualEntry.open")}
            </button>
          </>
        )}
      </section>

      {open && detail !== null && (
        <ManualEntryDialog
          detail={detail}
          slug={slug}
          onEntered={onEntered}
          onClose={() => setOpen(false)}
        />
      )}
    </>
  );
}
