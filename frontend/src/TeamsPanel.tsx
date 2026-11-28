import { type ReactNode, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { api, type ConsoleTeam, type ConsoleTeamDiscipline, type TournamentDetail } from "./api";
import PhaseSummary from "./PhaseSummary";
import CancelTeamDialog from "./teams/CancelTeamDialog";
import TeamDisciplineTabs from "./teams/TeamDisciplineTabs";
import TeamEntryPanel from "./teams/TeamEntryPanel";
import TeamsTable, { type TeamEntry } from "./teams/TeamsTable";

/** The Teams phase: the tournament's team entries as one table, carrying the
 *  team agenda (spec: "Organizer's teams view").
 *
 *  It stands immediately after Fencers because the two are read together —
 *  Fencers lists who will fight, this lists the entries they fight under. A
 *  fencer who entered a team and fights nothing is not on the fencer list at
 *  all, so this is the one place that registration's team agenda is offered:
 *  the roster and its log, and cancelling one team of a registration that may
 *  hold several.
 *
 *  Admission from the waitlist is not here. It moves money and opens a payment
 *  window, and the phase that does that is the Queue, which a waitlisted row
 *  says.
 *
 *  On an automatic tournament the rail beside the table enters a team by hand,
 *  through the Fencers tab's own dialog (spec team-disciplines, A team entered
 *  by hand). */
export default function TeamsPanel({
  slug,
  automatic,
  timezone,
  detail = null,
  renderRail,
  onEntered,
}: {
  slug: string;
  /** The tournament's zone, in which the day a team lapsed is read. */
  timezone: string | null;
  /** Whether the tournament is automatic, which decides whether a team can be
   *  entered by hand here at all. */
  automatic: boolean;
  /** The tournament's structure, which the entry dialog is built from. */
  detail?: TournamentDetail | null;
  /** The console's rail, drawn beside the table with this phase's card in it. */
  renderRail?: (panel: ReactNode) => ReactNode;
  /** Told once a team is entered, so the rest of the console reads it too. */
  onEntered?: () => void;
}) {
  const { t } = useTranslation();
  const [disciplines, setDisciplines] = useState<ConsoleTeamDiscipline[] | null>(null);
  const [reload, setReload] = useState(0);
  // the dialog lives here rather than on the row: a `dialog` element cannot
  // stand inside a table body
  const [cancelling, setCancelling] = useState<TeamEntry | null>(null);
  // the discipline whose teams are listed, where there is more than one to
  // choose from; falls back to the first when unset or no longer offered
  const [chosen, setChosen] = useState<string | null>(null);

  useEffect(() => {
    api.consoleTeams(slug).then(setDisciplines, () => setDisciplines([]));
  }, [slug, reload]);

  /** A saved roster lands back in the discipline it belongs to, so the member
   *  count, the below-minimum mark and the log the response carries all move
   *  together without a reload. */
  function replaceTeam(disciplineSlug: string, saved: ConsoleTeam) {
    setDisciplines(
      (prev) =>
        prev?.map((discipline) =>
          discipline.slug === disciplineSlug
            ? {
                ...discipline,
                teams: discipline.teams.map((team) => (team.id === saved.id ? saved : team)),
              }
            : discipline,
        ) ?? prev,
    );
  }

  /** A cancelled team leaves the table at once. Reloaded as well, because the
   *  cancellation repriced its registration and freed a place: what else it
   *  moved is the server's to state. */
  function dropTeam(disciplineSlug: string, teamId: number) {
    setDisciplines(
      (prev) =>
        prev?.map((discipline) =>
          discipline.slug === disciplineSlug
            ? { ...discipline, teams: discipline.teams.filter((team) => team.id !== teamId) }
            : discipline,
        ) ?? prev,
    );
    setReload((n) => n + 1);
  }

  if (disciplines === null) return <p>{t("common.loading")}</p>;

  // the summary speaks for the whole tournament, the table for one discipline
  const allTeams = disciplines.flatMap((discipline) => discipline.teams);
  const shown =
    disciplines.find((discipline) => discipline.slug === chosen) ?? disciplines[0] ?? null;
  const entries: TeamEntry[] =
    shown === null ? [] : shown.teams.map((team) => ({ discipline: shown, team }));

  return (
    <>
      <main className="sheet-area">
        <div className="sheet-header">
          <h1>{t("teams.title")}</h1>
          {/* a team short of its own minimum is the view's outstanding work: it
            is entered, and it cannot compete as it stands */}
          <PhaseSummary
            text={t("console.summary.belowMinimum", {
              count: allTeams.filter((team) => team.below_minimum).length,
            })}
            onRefresh={() => setReload((n) => n + 1)}
          />
        </div>
        {shown !== null && disciplines.length > 1 && (
          <TeamDisciplineTabs disciplines={disciplines} active={shown.slug} onSelect={setChosen} />
        )}
        <div className="sheet-scroll">
          {disciplines.length === 0 ? (
            <p className="sheet-empty">{t("teams.empty")}</p>
          ) : entries.length === 0 && (shown?.lapsed.length ?? 0) === 0 ? (
            <p className="sheet-empty">{t("teams.noneEntered")}</p>
          ) : (
            <TeamsTable
              slug={slug}
              entries={entries}
              lapsed={shown?.lapsed ?? []}
              timezone={timezone}
              onSaved={replaceTeam}
              onCancel={setCancelling}
            />
          )}
        </div>

        {cancelling !== null && (
          <CancelTeamDialog
            team={cancelling.team}
            discipline={cancelling.discipline}
            onConfirm={async () => {
              await api.cancelTeam(slug, cancelling.team.id);
              setCancelling(null);
              dropTeam(cancelling.discipline.slug, cancelling.team.id);
            }}
            onClose={() => setCancelling(null)}
          />
        )}
      </main>

      {/* a manual tournament enters no team by hand, and the phase keeps no
        rail there, as it never had one (design add-hand-entered-teams D5) */}
      {automatic &&
        renderRail?.(
          <TeamEntryPanel
            detail={detail}
            slug={slug}
            discipline={shown?.slug}
            onEntered={() => {
              setReload((n) => n + 1);
              onEntered?.();
            }}
          />,
        )}
    </>
  );
}
