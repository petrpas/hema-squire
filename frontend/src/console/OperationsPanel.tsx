import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";

/** A console tab's operations, built as the office console's rail is: the
 *  title "Operace · <tab>", then the cards acting on the tab as a whole or on
 *  its discipline (spec board-console, A tab's operations stand in a panel on
 *  the right). Taken from the floor branch's `OperationsRail`. */
export function OperationsPanel({
  tabName,
  onClose,
  children,
}: {
  tabName: string;
  /** Given in the narrow drawer, which offers its own close control. */
  onClose?: () => void;
  children: ReactNode;
}) {
  const { t } = useTranslation();
  const title = `${t("rail.operations")} · ${tabName}`;
  return (
    <aside className="rail ops-panel" aria-label={title}>
      <div className="ops-panel-title">
        <div className="rail-title">{title}</div>
        {onClose && (
          <button type="button" className="secondary" onClick={onClose}>
            {t("console.ops.close")}
          </button>
        )}
      </div>
      {children}
    </aside>
  );
}
