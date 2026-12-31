import { IconPrinter } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";

import type { DrawPool } from "../../floorApi";
import RowAction from "../../RowAction";
import { FencerTile, type Highlight } from "./FencerTile";
import type { Picked } from "./useDrawChoices";

/** What the grid passes down to every pool alike. */
export interface PoolContext {
  name: (key: string) => string;
  highlight: Highlight | null;
  /** Whether a tile states its first line alone. */
  compact: boolean;
  swaps: boolean;
  /** Whether two pools can swap: only where a schedule gives them places. */
  placed: boolean;
  picked: Picked | null;
  onPick: (picked: Picked) => void;
  /** Prints one pool's sheet; offered once the draw is announced. */
  onPrint?: (number: number) => void;
}

/** One pool of the draw: its number, fencers and bouts, and its fencers in
 *  seed order. With swaps on, the number picks the whole pool. */
export function DrawPoolCard({
  pool,
  context,
  piste,
  heading: Heading = "h3",
}: {
  pool: DrawPool;
  context: PoolContext;
  /** Named only where no row of the grid names it. */
  piste?: string;
  heading?: "h3" | "h4";
}) {
  const { t } = useTranslation();
  const { name, highlight, compact, swaps, placed, picked, onPick, onPrint } = context;
  const label = t("floor.pools.pool", { number: pool.number });
  const chosen = picked?.kind === "pool" && picked.number === pool.number;
  const count = pool.members.length;

  return (
    <article className="floor-draw-pool">
      <div className="floor-draw-pool-head">
        <Heading>
          {swaps && placed ? (
            <button
              type="button"
              className={chosen ? "floor-pool-pick floor-picked" : "floor-pool-pick"}
              aria-pressed={chosen}
              onClick={() => onPick({ kind: "pool", number: pool.number })}
            >
              {label}
            </button>
          ) : (
            label
          )}
        </Heading>
        <span className="muted">
          {piste !== undefined && `${t("floor.pools.piste", { name: piste })} · `}
          {t("floor.pools.fencerCount", { count })} ·{" "}
          {t("floor.pools.boutCount", { count: (count * (count - 1)) / 2 })}
        </span>
        {onPrint && (
          <RowAction
            icon={IconPrinter}
            label={t("floor.pools.print", { number: pool.number })}
            onClick={() => onPrint(pool.number)}
          />
        )}
      </div>
      <ol className="floor-tiles">
        {[...pool.members]
          .sort((a, b) => a.seed - b.seed)
          .map((member) => (
            <li key={member.key}>
              <FencerTile
                member={member}
                name={name(member.key)}
                highlight={highlight}
                compact={compact}
                swaps={swaps}
                picked={picked?.kind === "fencer" && picked.key === member.key}
                onPick={() => onPick({ kind: "fencer", key: member.key })}
              />
            </li>
          ))}
      </ol>
    </article>
  );
}
