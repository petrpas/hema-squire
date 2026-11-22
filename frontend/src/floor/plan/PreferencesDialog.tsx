import { IconAdjustmentsHorizontal } from "@tabler/icons-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import Modal from "../../Modal";
import type { FloorPreferences } from "../floorApi";
import { PreferencesSection } from "./PreferencesSection";

// a preference left unsaved is not guarded: it only orders the next variants
function ignoreDirty() {}

/** "Preference" at the head of the Plan tab's row, opening the plan's
 *  preferences in a dialog with their one save (spec floor-plan, The plan's
 *  preferences are edited on the Plan tab). */
export function PreferencesDialog({
  slug,
  preferences,
  onSaved,
}: {
  slug: string;
  preferences: FloorPreferences;
  onSaved: () => void;
}) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        type="button"
        className="link-button floor-plan-prefs"
        aria-haspopup="dialog"
        onClick={() => setOpen(true)}
      >
        <IconAdjustmentsHorizontal size={16} stroke={1.5} aria-hidden="true" />
        {t("floor.plan.tabs.preferences")}
      </button>
      {open && (
        <Modal onClose={() => setOpen(false)}>
          <div className="modal floor-plan-prefs-modal">
            <PreferencesSection
              key={JSON.stringify(preferences)}
              slug={slug}
              preferences={preferences}
              onDirty={ignoreDirty}
              onSaved={() => {
                onSaved();
                setOpen(false);
              }}
            />
            <div className="modal-actions">
              <button type="button" className="secondary" onClick={() => setOpen(false)}>
                {t("common.close")}
              </button>
            </div>
          </div>
        </Modal>
      )}
    </>
  );
}
