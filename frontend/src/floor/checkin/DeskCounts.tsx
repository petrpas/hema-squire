import { useTranslation } from "react-i18next";

import type { DeskDiscipline } from "../floorApi";

/** Figures with their unit beside them (spec floor-checkin, Every count names
 *  what it counts). */
export function DeskCounts({ counts }: { counts: { label: string; of: [number, number] }[] }) {
  return (
    <dl className="floor-counts">
      {counts.map(({ label, of: [here, all] }) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>
            {here} / {all}
          </dd>
        </div>
      ))}
    </dl>
  );
}

/** A discipline's counts: its fencers, and for a team discipline its teams
 *  apart from them; once closed, its N. */
export function DisciplineCounts({ discipline }: { discipline: DeskDiscipline }) {
  const { t } = useTranslation();
  const team = discipline.kind === "team";
  if (discipline.closed) {
    return (
      <p>
        {t("floor.checkin.closedAt", {
          n: t(team ? "floor.checkin.teams" : "floor.checkin.fencers", {
            count: discipline.n ?? 0,
          }),
        })}
      </p>
    );
  }
  const fencers = {
    label: t("floor.checkin.fencersLabel"),
    of: [discipline.persons_arrived, discipline.persons_entered] as [number, number],
  };
  if (!team) return <DeskCounts counts={[fencers]} />;
  return (
    <>
      <DeskCounts
        counts={[
          {
            label: t("floor.checkin.teamsLabel"),
            of: [discipline.present, discipline.entered],
          },
          fencers,
        ]}
      />
      <p className="rail-hint">
        {t("floor.checkin.presentFrom", { count: discipline.team_min ?? 1 })}
      </p>
    </>
  );
}
