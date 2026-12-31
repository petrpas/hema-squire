import { IconPencil } from "@tabler/icons-react";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";

/** A tab of the Plan tab's row: Kostra, a variant by its index, or the
 *  working (or published) version kept beside the variants. */
export type PlanTabId = "kostra" | "stored" | number;

export interface PlanTabSpec {
  id: PlanTabId;
  label: string;
  /** the line under the label: Kostra's state, a variant's summary */
  sub: string;
  /** "výchozí" beside the first variant's label, where it can be published */
  note?: string;
  /** the working version's stamp */
  stamp?: boolean;
  /** "nejde publikovat", "chybí rozhodčí" */
  flags?: string[];
}

/** The Plan tab's row of tabs with its actions at its head (spec floor-plan,
 *  The Plan tab's work is a row of tabs over one day's timeline): Kostra
 *  first, then the variants, or a line saying there are none yet. */
export function PlanTabs({
  tabs,
  active,
  empty,
  actions,
  status,
  onPick,
}: {
  tabs: PlanTabSpec[];
  active: PlanTabId;
  /** the line in place of the variant tabs before any is asked for */
  empty: string | null;
  actions: ReactNode;
  status: ReactNode;
  onPick: (id: PlanTabId) => void;
}) {
  const { t } = useTranslation();
  return (
    <div className="floor-plan-tabs">
      <div className="floor-plan-tabs-head">
        <span className="floor-detail-label">{t("floor.plan.tabs.title")}</span>
        <div className="floor-plan-tabs-status">{status}</div>
        <div className="floor-plan-tabs-actions">{actions}</div>
      </div>
      <div role="tablist" className="floor-plan-tablist" aria-label={t("floor.plan.tabs.title")}>
        {tabs.map((tab) => (
          <button
            key={String(tab.id)}
            type="button"
            role="tab"
            aria-selected={tab.id === active}
            className={
              tab.id === "kostra" ? "floor-plan-tab floor-plan-tab-kostra" : "floor-plan-tab"
            }
            onClick={() => onPick(tab.id)}
          >
            <span className="floor-plan-tab-label">
              {tab.id === "kostra" && <IconPencil size={14} stroke={1.5} aria-hidden="true" />}
              {tab.label}
              {tab.note && <span className="muted"> {tab.note}</span>}
              {tab.stamp && (
                <span className="floor-plan-stamp">{t("floor.plan.tabs.working")}</span>
              )}
            </span>
            <span className="floor-plan-tab-sub">{tab.sub}</span>
            {tab.flags?.map((flag) => (
              <span key={flag} className="floor-missing">
                {flag}
              </span>
            ))}
          </button>
        ))}
        {empty !== null && <p className="floor-plan-tabs-empty">{empty}</p>}
      </div>
    </div>
  );
}
