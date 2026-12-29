import { IconFileTypePdf } from "@tabler/icons-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import HintedAction from "./HintedAction";

/** Every export table as one PDF (spec roster-print, Every table prints as one
 *  PDF). The button waits while it is made, with no spinner; the outcome is the
 *  card's to state. */
export default function PrintAllAction({
  onPrint,
  onFailed,
}: {
  onPrint: () => Promise<void>;
  /** Told false as a printout starts and true where it failed. */
  onFailed: (failed: boolean) => void;
}) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);

  async function print() {
    setBusy(true);
    onFailed(false);
    try {
      await onPrint();
    } catch {
      onFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <HintedAction hint={t("export.hints.printAll")}>
      {(hintId) => (
        <button
          type="button"
          className="icon-action"
          disabled={busy}
          aria-describedby={hintId}
          onClick={() => void print()}
        >
          <IconFileTypePdf size={18} stroke={1.5} />
          <span className="visually-hidden">{t("export.printAll")}</span>
        </button>
      )}
    </HintedAction>
  );
}
