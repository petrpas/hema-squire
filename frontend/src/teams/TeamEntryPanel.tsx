import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { TournamentDetail } from "../api";
import TeamEntryDialog from "./TeamEntryDialog";

/** The Teams tab's operation: entering a team that registered on paper, by
 *  e-mail or at the door, in a dialog shaped as a team — its discipline, name,
 *  members and items, and who registered it (spec team-disciplines, A team
 *  entered by hand). Drawn on an automatic tournament only, which is the
 *  caller's to decide. */
export default function TeamEntryPanel({
  detail,
  slug,
  discipline,
  onEntered,
}: {
  detail: TournamentDetail | null;
  slug: string;
  /** The team discipline the tab is showing, if any. */
  discipline: string | undefined;
  onEntered: () => void;
}) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);

  return (
    <>
      <section className="rail-card">
        <h2>{t("manualEntry.title")}</h2>
        <p className="rail-hint">{t("manualEntry.teamHint")}</p>
        {/* the dialog is built from the tournament's structure, so it opens
            only once that structure has arrived */}
        <button
          type="button"
          className="secondary param-save"
          disabled={detail === null}
          onClick={() => setOpen(true)}
        >
          {t("manualEntry.openTeam")}
        </button>
      </section>

      {open && detail !== null && (
        <TeamEntryDialog
          detail={detail}
          slug={slug}
          initialDiscipline={discipline}
          onEntered={onEntered}
          onClose={() => setOpen(false)}
        />
      )}
    </>
  );
}
