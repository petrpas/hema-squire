import { useTranslation } from "react-i18next";

import type { PoolBout } from "../floorApi";
import { BoutRow } from "./BoutRow";
import { resultOf } from "./drafts";
import type { Drafts } from "./useDrafts";

/** One pool's bouts in the paper sheet's order: each saved on its own, or all
 *  that is typed at once (spec floor-pools, Bouts are recorded by the adopted
 *  model). */
export function BoutList({
  bouts,
  drafts,
  name,
  locked,
  saving,
  refusal,
  onSave,
}: {
  bouts: PoolBout[];
  drafts: Drafts;
  name: (key: string) => string;
  /** The pools are closed: the results are shown and cannot be changed. */
  locked: boolean;
  saving: boolean;
  refusal: string | null;
  onSave: (bouts: PoolBout[]) => void;
}) {
  const { t } = useTranslation();
  const ready = bouts.filter(
    (bout) => drafts.isUnsaved(bout) && resultOf(drafts.of(bout)) !== null,
  );

  return (
    <div className="floor-entry-bouts">
      <ol className="floor-bouts">
        {bouts.map((bout) => (
          <BoutRow
            key={bout.id}
            bout={bout}
            draft={drafts.of(bout)}
            unsaved={drafts.isUnsaved(bout)}
            name={name}
            locked={locked}
            onEdit={(fields) => drafts.edit(bout, fields)}
            onSave={() => onSave([bout])}
          />
        ))}
      </ol>
      {!locked && ready.length > 1 && (
        <button
          type="button"
          className="btn-primary"
          disabled={saving}
          onClick={() => onSave(ready)}
        >
          {t("floor.pools.saveSheet", { count: ready.length })}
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
