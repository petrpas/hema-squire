import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import * as routes from "../../routes";
import { DisciplineStrip } from "../DisciplineStrip";
import { FloorLayout } from "../FloorLayout";
import {
  type BracketMatch,
  type BracketView,
  bracketApi,
  type FloorSetup,
  floorApi,
} from "../floorApi";
import { usePolled } from "../usePolled";
import { BracketGate } from "./BracketGate";
import { BracketTree } from "./BracketTree";
import { targetOf } from "./target";
import { useEntry } from "./useEntry";

/** Pavouk: the whole bracket as a tree, proposed and then recorded in its
 *  place; its confirmation, progress and printing in the operations panel (spec
 *  floor-bracket, spec floor-console). */
export default function BracketTab({
  slug,
  discipline,
  fallback,
}: {
  slug: string;
  discipline?: string;
  /** The discipline kept across the console, for an address naming none. */
  fallback?: string;
}) {
  const { t, i18n } = useTranslation();
  const [setup, setSetup] = useState<FloorSetup | null>(null);

  useEffect(() => {
    floorApi.setup(slug).then(setSetup, () => setSetup(null));
  }, [slug]);

  const selected =
    setup?.disciplines.find((d) => d.slug === discipline) ??
    setup?.disciplines.find((d) => d.slug === fallback) ??
    setup?.disciplines[0] ??
    null;
  const fetchView = useCallback(
    (): Promise<BracketView | null> =>
      selected === null ? Promise.resolve(null) : bracketApi.view(slug, selected.id),
    [slug, selected],
  );
  const { data, failed, reload, replace } = usePolled(fetchView, selected?.id);
  const shape = data?.bracket ?? data?.proposal ?? null;
  const entry = useEntry({ slug, discipline: selected?.id ?? 0, shape, replace });

  if (setup === null || selected === null) {
    return (
      <FloorLayout tab="bracket">
        <p>{t("common.loading")}</p>
      </FloorLayout>
    );
  }
  const name = (key: string) => data?.names[key] ?? key;
  const pistes = new Map(setup.pistes.map((p) => [p.id, p.name]));
  const format = setup.formats.find((f) => f.discipline_id === selected.id);

  /** "planš A · 14:20", where a schedule is planned. */
  function placeOf({ piste_id, starts_at }: BracketMatch): string | null {
    if (!setup?.scope.plan_schedule) return null;
    const start =
      starts_at === null
        ? null
        : new Date(starts_at).toLocaleTimeString(i18n.language, {
            hour: "2-digit",
            minute: "2-digit",
          });
    const piste =
      piste_id === null
        ? null
        : t("floor.pools.piste", { name: pistes.get(piste_id) ?? String(piste_id) });
    return [piste, start].filter((part) => part !== null).join(" · ") || null;
  }

  function work() {
    if (data === null || selected === null) {
      return <p className="muted">{failed ? t("floor.bracket.failed") : t("common.loading")}</p>;
    }
    if (shape !== null) {
      return (
        <>
          <h2>
            {data.bracket === null
              ? t("floor.bracket.proposal")
              : t(`floor.bracket.state.${data.state}`)}
          </h2>
          <BracketTree
            key={selected.id}
            shape={shape}
            name={name}
            placeOf={placeOf}
            targetOf={(match) => targetOf(shape, match, format, selected)}
            entry={data.bracket === null ? null : entry}
          />
        </>
      );
    }
    if (data.pools_closed) return <p className="muted">{t("floor.bracket.none")}</p>;
    // a discipline that takes over waits on its source's pools
    const source = setup?.disciplines.find((d) => d.id === data.source) ?? selected;
    return (
      <p>
        {source === selected
          ? t("floor.bracket.poolsOpen")
          : t("floor.bracket.sourceOpen", { name: source.name })}{" "}
        <Link to={routes.floorPath(slug, "ranking", source.slug)}>{t("floor.tabs.ranking")}</Link>
      </p>
    );
  }

  return (
    <FloorLayout
      tab="bracket"
      className="floor-data floor-bracket"
      head={
        <DisciplineStrip
          slug={slug}
          tab="bracket"
          disciplines={setup.disciplines}
          current={selected.slug}
        />
      }
      rail={
        data === null
          ? null
          : (close) => (
              <BracketGate
                key={selected.id}
                slug={slug}
                discipline={selected}
                view={data}
                name={name}
                onOpen={({ round, position, bout }) => {
                  close();
                  entry.goTo({ round, position, part: bout === null ? "card" : "a" });
                }}
                onChanged={reload}
              />
            )
      }
    >
      {work()}
    </FloorLayout>
  );
}
