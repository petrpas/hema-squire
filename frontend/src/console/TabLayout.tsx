import { type ReactNode, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import Modal from "../Modal";
import { useNarrow } from "../useNarrow";
import { OperationsPanel } from "./OperationsPanel";

/** One console tab's frame, the office console's shape: the work, and beside
 *  it the tab's operations panel where the tab has one. Below the canonical
 *  breakpoint the panel is a drawer over the work, opened from "Operace" at
 *  the head of the work (spec board-console). Taken from the floor branch's
 *  `FloorLayout`. A tab with nothing to act on passes no `panel`. */
export function TabLayout({
  tabName,
  head,
  panel,
  className,
  children,
}: {
  tabName: string;
  /** What stands at the head of the work: the discipline strip, a search. */
  head?: ReactNode;
  panel?: ReactNode;
  className?: string;
  children: ReactNode;
}) {
  const { t } = useTranslation();
  const narrow = useNarrow();
  const [drawer, setDrawer] = useState(false);
  const hasPanel = panel !== undefined && panel !== null && panel !== false;

  // widening the window puts the panel back beside the work
  useEffect(() => {
    if (!narrow) setDrawer(false);
  }, [narrow]);

  const opener = narrow && hasPanel && (
    <button
      type="button"
      className="secondary ops-panel-open"
      aria-haspopup="dialog"
      onClick={() => setDrawer(true)}
    >
      {t("console.ops.open")}
    </button>
  );

  return (
    <>
      <div className={className ? `tab-work ${className}` : "tab-work"}>
        {(head || opener) && (
          <div className="tab-head">
            <div className="tab-head-main">{head}</div>
            {opener}
          </div>
        )}
        {children}
      </div>
      {hasPanel && !narrow && <OperationsPanel tabName={tabName}>{panel}</OperationsPanel>}
      {hasPanel && narrow && drawer && (
        <Modal placement="drawer" onClose={() => setDrawer(false)}>
          <OperationsPanel tabName={tabName} onClose={() => setDrawer(false)}>
            {panel}
          </OperationsPanel>
        </Modal>
      )}
    </>
  );
}
