import { useState } from "react";
import { useTranslation } from "react-i18next";

import FencingTimeDialog from "./FencingTimeDialog";
import HintedAction from "./HintedAction";
import IconFileTypeFtx from "./IconFileTypeFtx";

/** The tournament as one Fencing Time file, asked for through the dialog that
 *  settles the weapons (spec `fencing-time-export`). */
export default function FencingTimeAction({ slug, active }: { slug: string; active: boolean }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  return (
    <>
      <HintedAction hint={t("export.hints.fencingTime")}>
        {(hintId) => (
          <button
            type="button"
            className="icon-action"
            aria-describedby={hintId}
            onClick={() => setOpen(true)}
          >
            <IconFileTypeFtx size={18} stroke={1.5} />
            <span className="visually-hidden">{t("export.fencingTime")}</span>
          </button>
        )}
      </HintedAction>
      {open && <FencingTimeDialog slug={slug} active={active} onClose={() => setOpen(false)} />}
    </>
  );
}
