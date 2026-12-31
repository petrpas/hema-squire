import { useTranslation } from "react-i18next";

import type { PoolBout } from "../floorApi";
import type { Drafts } from "../useDrafts";
import { BoutRow } from "./BoutRow";
import { type Draft, resultOf } from "./drafts";
import type { BoutCheck } from "./reading";

/** One pool's bouts in the paper sheet's order: each saved on its own, or all
 *  that is typed at once (spec floor-pools, Bouts are recorded by the adopted
 *  model). */
export function BoutList({
  bouts,
  drafts,
  target,
  checks,
  name,
  locked,
  saving,
  refusal,
  onSave,
}: {
  bouts: PoolBout[];
  drafts: Drafts<PoolBout, Draft>;
  /** The point target of a pool bout, where the format states one. */
  target: number | null;
  /** What to compare with the paper, by bout, where the bouts were read from a
   *  photo. They are then recorded together, by confirming. */
  checks: Map<number, BoutCheck> | null;
  name: (key: string) => string;
  /** The pools are closed: the results are shown and cannot be changed. */
  locked: boolean;
  saving: boolean;
  refusal: string | null;
  onSave: (bouts: PoolBout[]) => void;
}) {
  const { t } = useTranslation();
  const ready = bouts.filter(
    (bout) => (checks !== null || drafts.isUnsaved(bout)) && resultOf(drafts.of(bout)) !== null,
  );

  return (
    <div className="floor-entry-bouts">
      <ol className="floor-bouts">
        {bouts.map((bout) => (
          <BoutRow
            key={bout.id}
            bout={bout}
            draft={drafts.of(bout)}
            target={target}
            check={checks?.get(bout.id)}
            // a bout read from a photo is not saved on its own
            unsaved={checks === null && drafts.isUnsaved(bout)}
            name={name}
            locked={locked}
            onEdit={(fields) => drafts.edit(bout, fields)}
            onSave={() => onSave([bout])}
          />
        ))}
      </ol>
      {!locked && ready.length > 0 && (
        <button
          type="button"
          className="btn-primary"
          disabled={saving}
          onClick={() => onSave(ready)}
        >
          {checks === null
            ? t("floor.pools.saveSheet", { count: ready.length })
            : t("floor.poolResults.reading.confirm")}
        </button>
      )}
      {refusal !== null && (
        <p className="floor-missing" role="alert">
          {refusal}
        </p>
      )}
    </div>
  );
}
