import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import Modal from "../Modal";
import type { PlanDraft } from "./plan/PlanTab";

type State =
  | { step: "asked"; failed: boolean }
  | { step: "saving" }
  | { step: "refused"; reasons: string[] };

/** Asks before unsaved changes are left behind (spec floor-console, Every way
 *  out in the console's frame asks about unsaved changes): Setup's can only
 *  be discarded, Plan's skeleton also saved. A refused save is told here, with
 *  its reasons and the way to the first of them (spec floor-plan, The
 *  skeleton is edited on the Kostra tab). */
export function LeaveDialog({
  draft,
  onLeave,
  onStay,
}: {
  /** Plan's skeleton; null on Setup, whose changes are saved by section */
  draft: PlanDraft | null;
  onLeave: () => void;
  onStay: () => void;
}) {
  const { t } = useTranslation();
  const [state, setState] = useState<State>({ step: "asked", failed: false });
  const saving = state.step === "saving";

  // The browser lets a dialog refuse Escape once and closes it on the second
  // press, so while a save runs the key is stopped before it gets there. A
  // save finishing late would otherwise leave from a dismissed dialog.
  useEffect(() => {
    if (!saving) return;
    const hold = (event: KeyboardEvent) => {
      if (event.key === "Escape") event.preventDefault();
    };
    document.addEventListener("keydown", hold, true);
    return () => document.removeEventListener("keydown", hold, true);
  }, [saving]);

  async function save(from: PlanDraft) {
    setState({ step: "saving" });
    const outcome = await from.save();
    if (outcome.kind === "stored") onLeave();
    else if (outcome.kind === "refused") setState({ step: "refused", reasons: outcome.reasons });
    else setState({ step: "asked", failed: true });
  }

  const discard = (className: string) => (
    <button type="button" className={className} disabled={saving} onClick={onLeave}>
      {t(draft === null ? "console.leaveSetup.confirm" : "floor.leavePlan.confirm")}
    </button>
  );

  return (
    <Modal
      onClose={() => {
        if (!saving) onStay();
      }}
    >
      <div className={draft === null ? "modal" : "modal modal-choice"}>
        <h2>{t(draft === null ? "console.leaveSetup.title" : "floor.leavePlan.title")}</h2>
        {state.step === "refused" ? (
          <div role="alert">
            <p>{t("floor.leavePlan.refused")}</p>
            <ul className="floor-check-list">
              {[...new Set(state.reasons)].map((reason) => (
                <li key={reason} className="floor-missing">
                  {reason}
                </li>
              ))}
            </ul>
          </div>
        ) : (
          <p>{t(draft === null ? "console.leaveSetup.body" : "floor.leavePlan.body")}</p>
        )}
        {state.step === "asked" && state.failed && (
          <p className="save-bar-error" role="alert">
            {t("floor.leavePlan.failed")}
          </p>
        )}
        {state.step === "refused" ? (
          <div className="modal-actions">
            {discard("secondary")}
            <button
              type="button"
              className="btn-primary"
              onClick={() => {
                onStay();
                draft?.correct();
              }}
            >
              {t("floor.leavePlan.correct")}
            </button>
          </div>
        ) : (
          <div className="modal-actions">
            <button type="button" className="secondary" disabled={saving} onClick={onStay}>
              {t("common.cancel")}
            </button>
            {draft === null ? (
              discard("btn-primary")
            ) : (
              <div className="modal-actions-end">
                {discard("secondary")}
                <button
                  type="button"
                  className="btn-primary"
                  disabled={saving}
                  onClick={() => void save(draft)}
                >
                  {t(saving ? "floor.leavePlan.saving" : "floor.leavePlan.save")}
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </Modal>
  );
}
