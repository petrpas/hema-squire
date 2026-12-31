import { useState } from "react";
import { useTranslation } from "react-i18next";

import { type DrawPool, type PoolBout, poolsApi } from "../floorApi";
import { PoolsFrame } from "../pools/PoolsFrame";
import { PoolWarnings } from "../pools/PoolWarnings";
import { progressOf } from "../pools/progress";
import { refusalText } from "../pools/refusal";
import { usePoolsView } from "../pools/usePoolsView";
import type { ViewProps } from "../pools/viewProps";
import { BoutList } from "./BoutList";
import { type Draft, resultOf } from "./drafts";
import { PoolList } from "./PoolList";
import { ScoreSheet } from "./ScoreSheet";
import { useDrafts } from "./useDrafts";

/** Výsledky skupin: the discipline's pools, one of them open to enter, check
 *  and correct its bouts beside a table to compare with the paper (spec
 *  floor-pools, Results are entered one pool at a time). */
export default function PoolResultsTab({
  slug,
  discipline,
  fallback,
  onChanged,
}: {
  slug: string;
  discipline?: string;
  fallback?: string;
  onChanged: () => void;
}) {
  const { t } = useTranslation();
  const pools = usePoolsView(slug, discipline, fallback);
  const drafts = useDrafts();
  const [open, setOpen] = useState<{ discipline: number; number: number } | null>(null);
  const [saving, setSaving] = useState(false);
  const [refusal, setRefusal] = useState<string | null>(null);

  async function save(props: ViewProps, bouts: PoolBout[]) {
    const sent = new Map<number, Draft>();
    const results = bouts.flatMap((bout) => {
      const draft = drafts.of(bout);
      const result = resultOf(draft);
      if (result === null) return [];
      sent.set(bout.id, draft);
      return [{ ...result, id: bout.id }];
    });
    const [first] = results;
    if (first === undefined || saving) return;
    setSaving(true);
    setRefusal(null);
    try {
      if (results.length === 1) {
        const { id, ...result } = first;
        await poolsApi.record(slug, id, result);
      } else {
        await poolsApi.transcribe(slug, props.discipline, results);
      }
      drafts.saved(sent);
    } catch (error) {
      setRefusal(refusalText(t, error));
      // what someone else recorded meanwhile takes the place of what was typed
      await poolsApi.view(slug, props.discipline).then(
        (view) =>
          drafts.dropStale(
            (view.draw?.pools ?? []).flatMap((p) => p.bouts).filter((b) => sent.has(b.id)),
          ),
        () => {},
      );
    }
    setSaving(false);
    props.onChanged();
  }

  function work(props: ViewProps) {
    const { view, name, pistes, schedule } = props;
    const all = view.draw?.pools ?? [];
    const chosen = open?.discipline === props.discipline ? open.number : undefined;
    const pool: DrawPool | undefined = all.find((p) => p.number === chosen) ?? all[0];
    if (pool === undefined) return null;
    const pisteOf = (p: DrawPool) =>
      schedule && p.piste_id !== null ? (pistes.get(p.piste_id) ?? String(p.piste_id)) : null;

    return (
      <div className="floor-entry">
        <PoolList
          entries={all.map((p) => ({
            number: p.number,
            piste: pisteOf(p),
            progress: progressOf(p, view.stopped),
            unsaved: p.bouts.some(drafts.isUnsaved),
          }))}
          open={pool.number}
          onOpen={(number) => {
            setRefusal(null);
            setOpen({ discipline: props.discipline, number });
          }}
        />
        <section className="floor-entry-pool">
          <h2>{t("floor.pools.pool", { number: pool.number })}</h2>
          <PoolWarnings
            warnings={(view.standings?.warnings ?? []).filter(
              (w) => w.pool === pool.number || w.pool === null,
            )}
            name={name}
          />
          <div className="floor-entry-body">
            <BoutList
              bouts={pool.bouts}
              drafts={drafts}
              name={name}
              locked={view.state === "closed"}
              saving={saving}
              refusal={refusal}
              onSave={(bouts) => void save(props, bouts)}
            />
            <ScoreSheet pool={pool} drafts={drafts} name={name} />
          </div>
        </section>
      </div>
    );
  }

  function rail({ view }: ViewProps) {
    const progress = (view.draw?.pools ?? []).map((pool) => progressOf(pool, view.stopped));
    return (
      <p className="rail-hint">
        {t("floor.poolResults.completePools", {
          done: progress.filter((p) => p.complete).length,
          total: progress.length,
        })}
      </p>
    );
  }

  return (
    <PoolsFrame
      slug={slug}
      tab="pool-results"
      pools={pools}
      onChanged={onChanged}
      work={work}
      rail={rail}
    />
  );
}
