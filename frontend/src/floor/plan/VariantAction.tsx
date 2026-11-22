import { useState } from "react";
import { useTranslation } from "react-i18next";

import Modal from "../../Modal";
import { type PlanState, planApi } from "../floorApi";

/** What the shown variant is to the stored versions. */
export type Standing = "other" | "working" | "published";

/** The shown variant's one button, whose face follows it (spec floor-plan,
 *  Publishing is a gate with its obstacles listed): "Zvolit jako pracovní"
 *  on any other variant, "Publikovat plán" with its obstacles on the
 *  working version, and "Publikováno" without an action on the published
 *  one. So the plan published is always the one shown. */
export function VariantAction({
  slug,
  plan,
  standing,
  names,
  busy,
  onChoose,
  onChanged,
}: {
  slug: string;
  plan: PlanState;
  standing: Standing;
  names: Map<number, string>;
  busy: boolean;
  onChoose: () => void;
  onChanged: () => void;
}) {
  const { t } = useTranslation();
  const [confirming, setConfirming] = useState(false);
  const [failed, setFailed] = useState(false);
  const [publishing, setPublishing] = useState(false);

  function obstacle(code: string): string {
    const [kind, a = "", b = ""] = code.split(":");
    if (kind === "format")
      return t("floor.plan.obstacles.format", { name: names.get(Number(a)) ?? a });
    if (kind === "no_piste") return t("floor.plan.obstacles.noPiste", { day: a });
    if (kind === "shortage") {
      return t("floor.plan.obstacles.shortage", {
        a: names.get(Number(a)) ?? a,
        b: names.get(Number(b)) ?? b,
      });
    }
    return code;
  }

  async function publish() {
    setPublishing(true);
    setFailed(false);
    try {
      await planApi.publish(slug);
      onChanged();
    } catch {
      setFailed(true);
    } finally {
      setPublishing(false);
      setConfirming(false);
    }
  }

  if (standing === "published") {
    return (
      <button type="button" className="btn-primary" disabled>
        {t("floor.plan.action.published", { version: plan.published?.version ?? "" })}
      </button>
    );
  }
  if (standing === "other") {
    return (
      <button type="button" className="btn-primary" disabled={busy} onClick={onChoose}>
        {t("floor.plan.action.choose")}
      </button>
    );
  }
  return (
    <div className="floor-plan-action">
      <button
        type="button"
        className="btn-primary"
        disabled={busy || publishing || plan.obstacles.length > 0}
        onClick={() => setConfirming(true)}
      >
        {t("floor.plan.working.publish")}
      </button>
      {plan.obstacles.length > 0 && (
        <ul className="floor-obstacles">
          {plan.obstacles.map((code) => (
            <li key={code} className="floor-missing">
              {obstacle(code)}
            </li>
          ))}
        </ul>
      )}
      {failed && (
        <p className="save-bar-error" role="alert">
          {t("floor.plan.failed")}
        </p>
      )}
      {confirming && (
        <Modal onClose={() => setConfirming(false)}>
          <div className="modal">
            <h2>{t("floor.plan.working.confirmTitle")}</h2>
            <p>{t("floor.plan.working.confirmBody")}</p>
            <div className="modal-actions">
              <button type="button" className="secondary" onClick={() => setConfirming(false)}>
                {t("common.cancel")}
              </button>
              <button
                type="button"
                className="btn-primary"
                disabled={publishing}
                onClick={() => void publish()}
              >
                {t("floor.plan.working.publish")}
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
