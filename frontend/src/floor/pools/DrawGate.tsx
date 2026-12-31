import { useState } from "react";
import { useTranslation } from "react-i18next";

import Modal from "../../Modal";
import { poolsApi } from "../floorApi";
import { useAct } from "./draw/useAct";
import { isRecorded } from "./progress";
import type { ViewProps } from "./viewProps";

/** "Znovu otevřít los": back from the announced draw to one that can be
 *  adjusted, what that cancels stated before confirming. Once a bout has a
 *  result, one line stands in its place (spec floor-draw, Announcing the draw
 *  is a gate). */
export function DrawGate({ slug, discipline, view, onChanged }: ViewProps) {
  const { t } = useTranslation();
  const { refusal, act } = useAct(onChanged);
  /** What the open confirmation lists; null while there is none. */
  const [invalidated, setInvalidated] = useState<string[] | null>(null);
  const recorded = (view.draw?.pools ?? []).some((pool) => pool.bouts.some(isRecorded));

  async function preview() {
    const found = await poolsApi.reopenPreview(slug, discipline);
    // a result the view has not shown yet: read again, it brings the line
    if (found.refusals.length === 0) setInvalidated(found.invalidated);
  }

  function confirm() {
    setInvalidated(null);
    void act(() => poolsApi.reopen(slug, discipline));
  }

  return (
    <section className="rail-card">
      {recorded ? (
        <p className="rail-hint">{t("floor.pools.reopenDraw.recorded")}</p>
      ) : (
        <button type="button" className="secondary" onClick={() => void act(preview)}>
          {t("floor.pools.reopenDraw.action")}
        </button>
      )}
      {refusal !== null && (
        <p className="floor-missing" role="alert">
          {refusal}
        </p>
      )}
      {invalidated !== null && (
        <Modal onClose={() => setInvalidated(null)}>
          <div className="modal">
            <h2>{t("floor.pools.reopenDraw.action")}</h2>
            <p>{t("floor.pools.reopenDraw.keeps")}</p>
            <p>{t("floor.pools.reopenDraw.invalidates")}</p>
            <ul>
              {invalidated.map((code) => (
                <li key={code}>
                  {t(`floor.pools.reopenDraw.invalidated.${code}`, { defaultValue: code })}
                </li>
              ))}
            </ul>
            <div className="modal-actions">
              <button type="button" className="secondary" onClick={() => setInvalidated(null)}>
                {t("common.cancel")}
              </button>
              <button type="button" className="btn-primary" onClick={confirm}>
                {t("floor.pools.reopenDraw.action")}
              </button>
            </div>
          </div>
        </Modal>
      )}
    </section>
  );
}
