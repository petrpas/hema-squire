import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { FloorSegment, FloorSetup, PlanState, SegmentPlan, Variant } from "../floorApi";
import { planApi } from "../floorApi";
import { dayLabel, useErrorText } from "../setup/shared";
import { SegmentAcross } from "./context/SegmentAcross";
import { SkeletonCheck } from "./context/SkeletonCheck";
import { VariantContext } from "./context/VariantContext";
import { DayLegend, DaySwitch } from "./DaySwitch";
import { SkeletonDetail } from "./detail/SkeletonDetail";
import { VariantDetail } from "./detail/VariantDetail";
import { placeMissing } from "./missing";
import type { PlanTabId } from "./PlanTabs";
import { mainShorts, within } from "./referees";
import { moved, newSegment, withLane } from "./skeleton/skeleton";
import { DayTimeline } from "./timeline/DayTimeline";
import { minutesOf, toneOf } from "./timeline/model";
import { skeletonColumns } from "./timeline/skeletonColumns";
import { itemHomes, segmentsOf, variantColumns } from "./timeline/variantColumns";
import type { WorkbenchState } from "./useWorkbench";
import { standingOf } from "./versions";

/** The day under the Plan tab's row: its switcher, its timeline, and under
 *  it the selected segment's detail beside the context box (spec floor-plan).
 *  The day and the segment are kept across Kostra and the variants. */
export function PlanDay({
  slug,
  setup,
  plan,
  workbench,
  shown,
  current,
  onKostra,
  onChanged,
}: {
  slug: string;
  setup: FloorSetup;
  plan: PlanState;
  workbench: WorkbenchState;
  shown: { id: PlanTabId; short: string; variant: Variant }[];
  current: PlanTabId;
  onKostra: () => void;
  onChanged: () => void;
}) {
  const { t, i18n } = useTranslation();
  const [dayIndex, setDayIndex] = useState(0);
  const [selected, setSelected] = useState(0);
  const [linked, setLinked] = useState<string | null>(null);
  const errorAt = useErrorText(workbench.errors);
  const { draft } = workbench;
  if (workbench.stored === null) return <p>{t("common.loading")}</p>;
  const index = Math.min(dayIndex, draft.length - 1);
  const day = draft[index];
  if (day === undefined) return null;

  const names = new Map(setup.disciplines.map((d) => [d.id, d.name]));
  const takesFrom = new Map(setup.formats.map((f) => [f.discipline_id, f.takes_pools_from]));
  const order = setup.disciplines.map((d) => d.id);
  const tone = (discipline: number) => toneOf(discipline, order);
  const missing = plan.skeleton_missing ?? [];
  const placed = placeMissing(t, missing, draft, names);
  const errorDays = new Set<number>([
    ...Object.keys(workbench.errors).map((field) => Number(field.split(".")[0])),
    ...placed.flatMap((p) => (p.at === null ? [] : [p.at.day])),
  ]);
  const flagged = new Set<number>([
    ...Object.keys(workbench.errors).flatMap((field) => {
      const [d, kind, s] = field.split(".");
      return Number(d) === index && kind === "segments" ? [Number(s)] : [];
    }),
    ...placed.flatMap((p) => (p.at?.day === index ? [p.at.segment] : [])),
  ]);
  const label = (date: string) => dayLabel(date, i18n.language);
  const shownVariant = shown.find((s) => s.id === current);
  const kostra = current === "kostra" || shownVariant === undefined;

  function setSegments(segments: FloorSegment[]) {
    if (day === undefined) return;
    workbench.setDay(index, { ...day, segments });
  }

  const columns = kostra
    ? skeletonColumns({ t, day, names, pistes: setup.pistes })
    : variantColumns({
        t,
        variant: shownVariant.variant,
        date: day.date,
        names,
        pistes: setup.pistes,
        dayLabel: label,
      });
  const at = Math.min(selected, Math.max(columns.length - 1, 0));
  const shorts = kostra ? [] : mainShorts(shownVariant.variant);
  const shortOf = new Set(
    kostra || shownVariant === undefined
      ? []
      : segmentsOf(shownVariant.variant)
          .filter((s) => s.day === day.date)
          .flatMap((s, i) => (within(shorts, day.date, s.start, s.end).length > 0 ? [i] : [])),
  );

  async function pinRun(action: () => Promise<unknown>) {
    try {
      await action();
    } finally {
      onChanged();
    }
  }

  let detail = null;
  let context = null;
  if (kostra) {
    const segment = day.segments[at];
    if (segment !== undefined) {
      detail = (
        <SkeletonDetail
          key={`${day.date}-${at}`}
          segment={segment}
          number={at + 1}
          count={day.segments.length}
          disciplines={setup.disciplines}
          takesFrom={takesFrom}
          pistes={setup.pistes}
          tone={tone}
          errorAt={(field) => errorAt(`${index}.segments.${at}.${field}`)}
          onChange={(next) => setSegments(day.segments.map((s, i) => (i === at ? next : s)))}
          onMove={(by) => {
            setSegments(moved(day.segments, at, at + by));
            setSelected(at + by);
          }}
          onRemove={() => setSegments(day.segments.filter((_, i) => i !== at))}
        />
      );
    }
    context = (
      <SkeletonCheck
        days={draft}
        disciplines={setup.disciplines}
        takesFrom={takesFrom}
        errors={Object.keys(workbench.errors)}
        errorText={errorAt}
        missing={missing}
      />
    );
  } else {
    const variant = shownVariant.variant;
    const all = segmentsOf(variant);
    const today = all.filter((s) => s.day === day.date);
    const segPlan = today[at];
    const homes = itemHomes(variant);
    const numberOf = (s: SegmentPlan) => all.filter((x) => x.day === s.day).indexOf(s) + 1;
    const segLabel = (s: SegmentPlan) =>
      s.day === day.date
        ? t("floor.plan.timeline.segmentRef", { number: numberOf(s) })
        : t("floor.plan.timeline.segmentRefDay", { day: label(s.day), number: numberOf(s) });
    if (segPlan !== undefined) {
      detail = (
        <VariantDetail
          plan={segPlan}
          segment={day.segments.find((s) => s.id != null && s.id === segPlan.segment_id)}
          variant={variant}
          number={at + 1}
          count={today.length}
          pistes={setup.pistes}
          formats={setup.formats}
          names={names}
          pins={plan.pins}
          homes={homes}
          label={segLabel}
          tone={tone}
          busy={workbench.busy}
          onEdit={onKostra}
          onGoto={(s) => {
            const d = draft.findIndex((x) => x.date === s.day);
            if (d >= 0) setDayIndex(d);
            setSelected(numberOf(s) - 1);
          }}
          onPin={(discipline, k) =>
            void pinRun(() =>
              planApi.pin(slug, { kind: "k", target: String(discipline), value: { k } }),
            )
          }
          onUnpin={(pin) => void pinRun(() => planApi.unpin(slug, pin))}
        />
      );
    }
    context = (
      <>
        <SegmentAcross
          variants={shown}
          shown={shown.indexOf(shownVariant)}
          date={day.date}
          segmentId={segPlan?.segment_id ?? null}
          index={at}
          names={names}
          pins={plan.pins}
        />
        <VariantContext
          slug={slug}
          variant={variant}
          standing={standingOf(variant, plan)}
          plan={plan}
          setup={setup}
          names={names}
          onChanged={onChanged}
        />
      </>
    );
  }

  const end = kostra ? undefined : shownVariant?.variant.metrics.last_end[day.date];
  return (
    <>
      <section className="floor-plan-day" aria-label={t("floor.plan.timeline.title")}>
        <div className="floor-plan-day-head">
          <DaySwitch
            days={draft}
            chosen={index}
            flagged={errorDays}
            onChoose={(d) => {
              setDayIndex(d);
              setSelected(0);
            }}
          />
          <DayLegend order={order} names={names} />
          {kostra && (
            <button
              type="button"
              className="secondary"
              onClick={() => {
                setSegments([...day.segments, newSegment(t("floor.plan.skeleton.newSegment"))]);
                setSelected(day.segments.length);
              }}
            >
              {t("floor.plan.skeleton.add")}
            </button>
          )}
        </div>
        {!kostra || workbench.stored.stored ? null : (
          <p className="muted">{t("floor.plan.workbench.offered")}</p>
        )}
        <DayTimeline
          columns={columns}
          dayStart={minutesOf(day.start)}
          dayEnd={minutesOf(day.end)}
          order={order}
          selected={at}
          linked={linked}
          flagged={kostra ? flagged : new Set()}
          shortOf={shortOf}
          endLabel={end === undefined ? undefined : t("floor.plan.timeline.dayEnd", { end })}
          editing={
            kostra
              ? {
                  onMove: (from, to) => {
                    setSegments(moved(day.segments, from, to));
                    setSelected(to);
                  },
                  onInsert: (where) => {
                    const next = [...day.segments];
                    next.splice(where, 0, newSegment(t("floor.plan.skeleton.newSegment")));
                    setSegments(next);
                    setSelected(where);
                  },
                  onAddLane: (i) =>
                    setSegments(
                      day.segments.map((s, k) =>
                        k === i
                          ? withLane(s, (n) => t("floor.plan.skeleton.laneNumber", { number: n }))
                          : s,
                      ),
                    ),
                }
              : undefined
          }
          onSelect={setSelected}
          onLink={setLinked}
        />
      </section>
      <div className="floor-plan-under">
        <div className="floor-plan-detail">{detail}</div>
        <div className="floor-plan-context">{context}</div>
      </div>
    </>
  );
}
