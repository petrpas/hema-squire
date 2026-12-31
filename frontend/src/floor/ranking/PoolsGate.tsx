import { useState } from "react";
import { useTranslation } from "react-i18next";

import Modal from "../../Modal";
import { poolsApi } from "../floorApi";
import { useAct } from "../pools/draw/useAct";
import { PoolWarnings } from "../pools/PoolWarnings";
import type { ViewProps } from "../pools/viewProps";
import { AdvanceField } from "./AdvanceField";
import { AdvanceTexts } from "./AdvanceText";
import type { Advance } from "./useAdvance";

/** The ranking's operations: how many advance, "Uzavřít skupiny" once no bout
 *  waits for its result, and reopening (spec floor-pools, Closing the pools is
 *  a gate). */
export function PoolsGate({
  slug,
  discipline,
  view,
  name,
  onChanged,
  advance,
}: ViewProps & { advance: Advance }) {
  const { t } = useTranslation();
  const { refusal, act } = useAct(onChanged);
  const [confirming, setConfirming] = useState(false);
  const stopped = view.stopped ?? [];

  return (
    <section className="rail-card floor-ranking-gate">
      <h2>{t("floor.ranking.advance")}</h2>
      {view.state === "closed" ? (
        <AdvanceTexts advance={advance} />
      ) : (
        advance.counts.map((count) => (
          <AdvanceField
            key={count.discipline}
            count={count}
            advance={advance}
            named={advance.counts.length > 1}
          />
        ))
      )}
      {view.state === "closed" ? (
        <button
          type="button"
          className="secondary"
          onClick={() => void act(() => poolsApi.reopenPools(slug, discipline))}
        >
          {t("floor.pools.reopenPools")}
        </button>
      ) : view.state === "complete" ? (
        <button
          type="button"
          className="btn-primary"
          onClick={() =>
            // the number typed last is the one that is confirmed
            void advance.settle().then((saved) => saved && setConfirming(true))
          }
        >
          {t("floor.pools.close")}
        </button>
      ) : (
        <p className="rail-hint">{t("floor.ops.idle.running")}</p>
      )}
      {refusal !== null && (
        <p className="floor-missing" role="alert">
          {refusal}
        </p>
      )}

      {confirming && (
        <Modal onClose={() => setConfirming(false)}>
          <div className="modal">
            <h2>{t("floor.pools.close")}</h2>
            <AdvanceTexts advance={advance} />
            {stopped.length > 0 && (
              <p>{t("floor.ranking.stoppedList", { names: stopped.map(name).join(", ") })}</p>
            )}
            <PoolWarnings warnings={view.standings?.warnings ?? []} name={name} />
            <div className="modal-actions">
              <button type="button" className="secondary" onClick={() => setConfirming(false)}>
                {t("common.cancel")}
              </button>
              <button
                type="button"
                className="btn-primary"
                onClick={() => {
                  setConfirming(false);
                  void act(() => poolsApi.close(slug, discipline));
                }}
              >
                {t("floor.pools.close")}
              </button>
            </div>
          </div>
        </Modal>
      )}
    </section>
  );
}
