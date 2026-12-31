import { useTranslation } from "react-i18next";

import { poolsApi } from "../floorApi";
import { useAct } from "../pools/draw/useAct";
import { PoolsFrame } from "../pools/PoolsFrame";
import { incompletePools } from "../pools/progress";
import { type PoolsState, usePoolsView } from "../pools/usePoolsView";
import type { ViewProps } from "../pools/viewProps";
import { PoolsGate } from "./PoolsGate";
import { PrintRanking } from "./PrintRanking";
import { RankingCard } from "./RankingCard";
import { RankingTable } from "./RankingTable";
import { TeamTable } from "./TeamTable";

/** Pořadí: the discipline's ranking as it stands, who advances, who does not
 *  continue, and the gate that closes the pools (spec floor-pools, The ranking
 *  tab lists who has finished). */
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
      // keyed, so who is still fencing is closed again at the next discipline
      work={(props) => <RankingView key={props.discipline} {...props} />}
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
  const ranking = view.standings?.ranking ?? [];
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
        <RankingCard
          title={t("floor.ranking.teams")}
          listed={view.teams.length}
          waiting={view.waiting?.teams ?? []}
          table={
            <TeamTable
              rows={view.teams}
              members={ranking.map((r) => r.key)}
              cut={cut}
              {...shared}
            />
          }
          {...shared}
        />
      )}
      <RankingCard
        title={t(view.teams === undefined ? "floor.pools.closedTitle" : "floor.ranking.members")}
        listed={ranking.length}
        waiting={view.waiting?.fencers ?? []}
        table={
          <RankingTable
            rows={ranking}
            seeds={seeds}
            // in a team discipline the teams advance, not their members
            cut={view.teams === undefined ? cut : undefined}
            {...shared}
          />
        }
        {...shared}
      />
    </>
  );
}
