import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import * as routes from "../../routes";
import { DisciplineStrip } from "../DisciplineStrip";
import { FloorLayout } from "../FloorLayout";
import type { PoolsState } from "./usePoolsView";
import type { ViewProps } from "./viewProps";

/** What the three pools tabs share: the discipline strip, and what each says
 *  where it has nothing to show — a discipline that takes over, check-in still
 *  open, the draw not announced (spec floor-pools, The pools have four states,
 *  worked on in three tabs). */
export function PoolsFrame({
  slug,
  tab,
  pools,
  onChanged,
  work,
  rail,
}: {
  slug: string;
  tab: "pools" | "pool-results" | "ranking";
  pools: PoolsState | null;
  /** Something was saved, besides reading the pools again. */
  onChanged?: () => void;
  work: (props: ViewProps) => ReactNode;
  rail: (props: ViewProps) => ReactNode;
}) {
  const { t } = useTranslation();
  if (pools === null) {
    return (
      <FloorLayout tab={tab}>
        <p>{t("common.loading")}</p>
      </FloorLayout>
    );
  }
  const { setup, selected, source, view, failed, reload } = pools;

  function frame(body: ReactNode, operations: ReactNode) {
    return (
      <FloorLayout
        tab={tab}
        className="floor-data floor-pools"
        head={
          <DisciplineStrip
            slug={slug}
            tab={tab}
            disciplines={setup.disciplines}
            current={selected.slug}
          />
        }
        rail={operations}
      >
        {body}
      </FloorLayout>
    );
  }
  const idle = (code: string) => <p className="rail-hint">{t(`floor.ops.idle.${code}`)}</p>;

  if (source !== undefined) {
    return frame(
      <p>
        {t("floor.pools.takenOver", { name: source.name })}{" "}
        {view !== null &&
          t("floor.pools.sourceState", { state: t(`floor.today.steps.pools.${view.state}`) })}{" "}
        <Link to={routes.floorPath(slug, tab, source.slug)}>{source.name}</Link>
      </p>,
      idle("takenOver"),
    );
  }
  if (view === null) {
    return frame(
      <p className="muted">{failed ? t("floor.pools.failed") : t("common.loading")}</p>,
      null,
    );
  }
  if (tab !== "pools" && view.state === "waiting") {
    return frame(
      <p>
        {t("floor.pools.notAnnounced")}{" "}
        <Link to={routes.floorPath(slug, "pools", selected.slug)}>{t("floor.tabs.pools")}</Link>
      </p>,
      idle("notAnnounced"),
    );
  }
  if (!view.checkin_closed) {
    return frame(
      <p>
        {t("floor.pools.checkinOpen")}{" "}
        <Link to={routes.floorPath(slug, "checkin", selected.slug)}>{t("floor.tabs.checkin")}</Link>
      </p>,
      idle("checkinOpen"),
    );
  }
  const props: ViewProps = {
    slug,
    discipline: selected.id,
    disciplineName: selected.name,
    view,
    name: (key) => view.names[key] ?? key,
    pistes: new Map(setup.pistes.map((p) => [p.id ?? 0, p.name])),
    schedule: setup.scope.plan_schedule,
    onChanged: () => {
      reload();
      onChanged?.();
    },
  };
  return frame(work(props), rail(props));
}
