import { useTranslation } from "react-i18next";

import { poolsApi } from "../floorApi";
import { useAct } from "../pools/draw/useAct";
import { PoolsFrame } from "../pools/PoolsFrame";
import { finishedFencers, finishedTeams, incompletePools } from "../pools/progress";
import { type PoolsState, usePoolsView } from "../pools/usePoolsView";
import type { ViewProps } from "../pools/viewProps";
import { PoolsGate } from "./PoolsGate";
import { PrintRanking } from "./PrintRanking";
import { RankingTable } from "./RankingTable";
import { TeamTable } from "./TeamTable";

/** Pořadí: the discipline's ranking as it stands, who advances, who does not
 *  continue, and the gate that closes the pools (spec floor-pools, The ranking
 *  has a tab of its own). */
export default function RankingTab({
  slug,
  discipline,
  fallback,
  onChanged,
}: {
  slug: string;
  discipline?: string;
  fallback?: string;
  onChanged: () => void;
}) {
  const pools: PoolsState | null = usePoolsView(slug, discipline, fallback);
  return (
    <PoolsFrame
      slug={slug}
      tab="ranking"
      pools={pools}
      onChanged={onChanged}
      work={(props) => <RankingView {...props} />}
      rail={(props) => (
        <>
          <PoolsGate {...props} />
          <PrintRanking {...props} />
        </>
      )}
    />
  );
}

function RankingView({ slug, discipline, view, name, onChanged }: ViewProps) {
  const { t } = useTranslation();
  const { refusal, act } = useAct(onChanged);
  const incomplete = incompletePools(view);
  const settled = view.state === "complete" || view.state === "closed";
  const cut = settled ? view.advance : undefined;
  const fencers = finishedFencers(view);
  const shared = {
    stopped: view.stopped ?? [],
    name,
    // a mark holds until the pools are closed, and lasts beyond
    onStop:
      view.state === "closed"
        ? undefined
        : (key: string, stop: boolean) =>
            void act(() => poolsApi[stop ? "stop" : "resume"](slug, discipline, key)),
  };
  const seeds = new Map(
    (view.draw?.pools ?? []).flatMap((pool) => pool.members.map((m) => [m.key, m.seed] as const)),
  );

  return (
    <>
      {!settled && (
        <p className="floor-missing">
          {t("floor.ranking.provisional", { pools: incomplete.join(", ") })}
        </p>
      )}
      {refusal !== null && (
        <p className="floor-missing" role="alert">
          {refusal}
        </p>
      )}
      {view.teams !== undefined && (
        <section className="rail-card">
          <h2>{t("floor.ranking.teams")}</h2>
          <TeamTable
            rows={view.teams}
            cut={cut}
            finished={finishedTeams(view, fencers)}
            {...shared}
          />
        </section>
      )}
      <section className="rail-card">
        <h2>{t(view.teams === undefined ? "floor.pools.closedTitle" : "floor.ranking.members")}</h2>
        <RankingTable
          rows={view.standings?.ranking ?? []}
          seeds={seeds}
          finished={fencers}
          // in a team discipline the teams advance, not their members
          cut={view.teams === undefined ? cut : undefined}
          {...shared}
        />
      </section>
    </>
  );
}
