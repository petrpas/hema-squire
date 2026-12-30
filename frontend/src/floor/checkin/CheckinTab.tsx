import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import * as routes from "../../routes";
import { DisciplineStrip } from "../DisciplineStrip";
import { FloorLayout } from "../FloorLayout";
import { checkinApi } from "../floorApi";
import { usePolled } from "../usePolled";
import { DeskCounts } from "./DeskCounts";
import { DisciplineGate } from "./DisciplineGate";
import { entrantsOf, type Order, ordered, personMatches, teamMatches, teamsOf } from "./deskModel";
import { EntrantList } from "./EntrantList";
import { EverybodyList } from "./EverybodyList";
import { TeamList } from "./TeamList";

/** The desk (spec floor-checkin): a filter of who goes in, editing nothing.
 *  "Všichni" answers who came and holds the ticks; a discipline's tab answers
 *  who of them enters it and holds the withdrawals and the close gate. */
export default function CheckinTab({ slug, discipline }: { slug: string; discipline?: string }) {
  const { t, i18n } = useTranslation();
  const { data, failed, freshAt, reload } = usePolled(() => checkinApi.desk(slug));
  const [search, setSearch] = useState("");
  const [order, setOrder] = useState<Order>("surname");
  const [missing, setMissing] = useState(false);
  const [error, setError] = useState(false);

  if (data === null) {
    return (
      <FloorLayout tab="checkin">
        <p className="floor-not-yet muted">
          {failed ? t("floor.checkin.failed") : t("common.loading")}
        </p>
      </FloorLayout>
    );
  }

  const selected = data.disciplines.find((d) => d.slug === discipline);

  async function act(action: () => Promise<unknown>) {
    setError(false);
    try {
      await action();
    } catch {
      setError(true);
    }
    reload();
  }

  function onWithdraw(entry: string, out: boolean) {
    void act(() =>
      out ? checkinApi.withdraw(slug, entry) : checkinApi.undoWithdrawal(slug, entry),
    );
  }

  const head = (
    <>
      <DisciplineStrip
        slug={slug}
        tab="checkin"
        disciplines={data.disciplines}
        current={selected?.slug ?? null}
        all
      />
      <div className="desk-tools">
        <label className="form-field">
          <span>
            {t(selected?.kind === "team" ? "floor.checkin.searchTeams" : "floor.checkin.search")}
          </span>
          <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} />
        </label>
        {selected === undefined && (
          <label className="checkbox-line">
            <input
              type="checkbox"
              checked={missing}
              onChange={(event) => setMissing(event.target.checked)}
            />
            {t("floor.checkin.onlyMissing")}
          </label>
        )}
      </div>
    </>
  );

  const rail =
    selected === undefined ? (
      <section className="rail-card">
        <h2>{t("floor.ops.all")}</h2>
        <DeskCounts
          counts={[
            {
              label: t("floor.checkin.fencersLabel"),
              of: [data.persons.filter((p) => p.arrived).length, data.persons.length],
            },
          ]}
        />
      </section>
    ) : (
      <DisciplineGate key={selected.id} slug={slug} discipline={selected} onChanged={reload} />
    );

  return (
    <FloorLayout tab="checkin" className="floor-data" head={head} rail={rail}>
      {error && (
        <p className="save-bar-error" role="alert">
          {t("floor.plan.failed")}
        </p>
      )}

      {selected !== undefined && (
        <p className="muted">
          {t(selected.closed ? "floor.checkin.italicsClosed" : "floor.checkin.italics")}{" "}
          <Link to={routes.floorPath(slug, "checkin")}>{t("floor.checkin.toEverybody")}</Link>
        </p>
      )}

      {selected === undefined ? (
        <EverybodyList
          key={String(missing)}
          persons={ordered(data.persons, order)}
          matches={(person) => personMatches(person, search)}
          names={new Map(data.disciplines.map((d) => [d.id, d.name]))}
          missing={missing}
          order={order}
          onOrder={setOrder}
          onArrive={(person, here) =>
            void act(() =>
              here ? checkinApi.arrive(slug, person.key) : checkinApi.leave(slug, person.key),
            )
          }
        />
      ) : selected.kind === "team" ? (
        <TeamList
          groups={teamsOf(data, selected, order).filter((group) => teamMatches(group, search))}
          closed={selected.closed}
          order={order}
          onOrder={setOrder}
          onWithdraw={onWithdraw}
        />
      ) : (
        <EntrantList
          entrants={entrantsOf(data, selected, order).filter(({ person }) =>
            personMatches(person, search),
          )}
          closed={selected.closed}
          order={order}
          onOrder={setOrder}
          onWithdraw={onWithdraw}
        />
      )}

      {freshAt !== null && (
        <p className="muted">
          {t(failed ? "floor.today.stale" : "floor.today.fresh", {
            time: freshAt.toLocaleTimeString(i18n.language, { hour: "2-digit", minute: "2-digit" }),
          })}
        </p>
      )}
    </FloorLayout>
  );
}
