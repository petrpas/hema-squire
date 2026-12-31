import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { FloorLayout } from "../FloorLayout";
import { type FloorSetup, floorApi, type PlanState, planApi, type Variant } from "../floorApi";
import { AssignmentActions, AssignmentSection, useAssignments } from "./AssignmentSection";
import { VariantContext } from "./context/VariantContext";
import { InfeasibleText } from "./InfeasibleText";
import { PlanDay, type PlanPlace } from "./PlanDay";
import { type PlanTabId, type PlanTabSpec, PlanTabs } from "./PlanTabs";
import { PreferencesDialog } from "./PreferencesDialog";
import { reserveCalls } from "./referees";
import { firstRefused } from "./refusals";
import { shortName } from "./timeline/model";
import { type SaveOutcome, useWorkbench } from "./useWorkbench";
import { VariantAction } from "./VariantAction";
import { asVariant, keptVersion, standingOf } from "./versions";

/** Parked: not shown until the process around them is finished (spec
 *  floor-console, Parked features are not shown). Flip to bring one back. */
const PARKED = { assignment: true, replan: true } as const;

/** What the console's leave dialog does with the skeleton's draft. */
export interface PlanDraft {
  save: () => Promise<SaveOutcome>;
  /** opens Kostra at the first segment the last save refused */
  correct: () => void;
}

/** The Plan tab (spec floor-plan, The Plan tab's work is a row of tabs over
 *  one day's timeline): Kostra and the variants as tabs with Plan's actions
 *  at their head, the day as a timeline, the selected segment's detail and
 *  a context box; Obsazení under them, while not parked. No operations panel
 *  (spec floor-console). Without a schedule, the variants alone. */
export default function PlanTab({
  slug,
  onChanged,
  onDirtyChange,
  onDraft,
}: {
  slug: string;
  onChanged: () => void;
  /** the skeleton's draft differs from what is stored: leaving is confirmed */
  onDirtyChange: (dirty: boolean) => void;
  /** hands the console the draft, for its leave dialog */
  onDraft?: (draft: PlanDraft | null) => void;
}) {
  const { t } = useTranslation();
  const [plan, setPlan] = useState<PlanState | null | "error">(null);
  const [setup, setSetup] = useState<FloorSetup | null>(null);
  const [active, setActive] = useState<PlanTabId>("kostra");
  const [place, setPlace] = useState<PlanPlace>({ day: 0, segment: 0 });
  const assignments = useAssignments(slug);

  const load = useCallback(() => {
    planApi.state(slug).then(setPlan, () => setPlan("error"));
    floorApi.setup(slug).then(setSetup, () => setSetup(null));
  }, [slug]);

  useEffect(load, [load]);

  function changed() {
    load();
    assignments.load();
    onChanged();
  }

  const planSchedule = setup?.scope.plan_schedule ?? false;
  const workbench = useWorkbench({
    slug,
    planSchedule,
    onDirty: onDirtyChange,
    onSaved: changed,
    onAsked: () => setActive(0),
  });

  const { save, errors } = workbench;
  useEffect(() => {
    onDraft?.({
      save,
      correct: () => {
        setActive("kostra");
        // a refusal of a pool count names no segment, and only opens Kostra
        const first = firstRefused(errors);
        if (first !== null) setPlace(first);
      },
    });
  });
  useEffect(() => () => onDraft?.(null), [onDraft]);

  if (plan === "error") {
    return (
      <FloorLayout tab="plan">
        <p className="floor-not-yet muted">{t("floor.plan.loadFailed")}</p>
      </FloorLayout>
    );
  }
  if (plan === null || setup === null) {
    return (
      <FloorLayout tab="plan">
        <p>{t("common.loading")}</p>
      </FloorLayout>
    );
  }

  const names = new Map(setup.disciplines.map((d) => [d.id, d.name]));
  const preferences = (
    <PreferencesDialog slug={slug} preferences={setup.preferences} onSaved={load} />
  );
  if (plan.setup_missing.length > 0) {
    return (
      <FloorLayout tab="plan" className="floor-plan">
        <div className="floor-plan-tabs-head">
          <p>{t("floor.plan.setupMissing")}</p>
          {preferences}
        </div>
      </FloorLayout>
    );
  }

  const found = workbench.found;
  const kept = keptVersion(plan, found);
  const shown: { id: PlanTabId; short: string; variant: Variant }[] = [
    ...(found?.variants ?? []).map((variant, i) => ({ id: i, short: `V${i + 1}`, variant })),
    ...(kept === null
      ? []
      : [{ id: "stored" as const, short: "P", variant: asVariant(kept, "stored") }]),
  ];
  const summary = (variant: Variant) =>
    [
      ...Object.values(variant.metrics.last_end).map((end) => t("floor.plan.tabs.until", { end })),
      ...variant.choices
        .filter((c) => c.k > 0)
        .map((c) => `${shortName(names.get(c.discipline_id) ?? "")} ${c.k}`),
    ].join(" · ");
  const tabs: PlanTabSpec[] = [
    ...(planSchedule
      ? [
          {
            id: "kostra" as const,
            label: t("floor.plan.tabs.kostra"),
            sub: workbench.dirty ? t("floor.plan.tabs.draft") : t("floor.plan.tabs.saved"),
          },
        ]
      : []),
    ...shown.map(({ id, variant }) => {
      const standing = standingOf(variant, plan);
      const short = variant.metrics.shortage > 0;
      return {
        id,
        label:
          id === "stored"
            ? t(
                standing === "published"
                  ? "floor.plan.tabs.published"
                  : "floor.plan.tabs.workingTab",
              )
            : t("floor.plan.variants.number", { number: Number(id) + 1 }),
        note: id === 0 && !short ? t("floor.plan.variants.default") : undefined,
        stamp: standing === "working",
        sub: summary(variant),
        flags: [
          ...(short ? [t("floor.plan.variants.unpublishable")] : []),
          ...(reserveCalls(variant).length > 0 ? [t("floor.plan.workbench.referees.reserve")] : []),
        ],
      };
    }),
  ];
  const fallback: PlanTabId = planSchedule ? "kostra" : (shown[0]?.id ?? "kostra");
  const current = tabs.some((tab) => tab.id === active) ? active : fallback;
  const pick = shown.find((s) => s.id === current);
  const standing = pick === undefined ? null : standingOf(pick.variant, plan);
  const officials = !PARKED.assignment && setup.scope.plan_officials && planSchedule;

  const actions = (
    <>
      {preferences}
      {!PARKED.replan && plan.published !== null && (
        <button
          type="button"
          className="secondary"
          disabled={workbench.busy}
          onClick={() => void workbench.replan()}
        >
          {t("floor.plan.working.replan")}
        </button>
      )}
      {planSchedule && (
        <button
          type="button"
          className="secondary"
          disabled={workbench.busy || !workbench.dirty}
          onClick={() => void workbench.save()}
        >
          {t("floor.plan.tabs.save")}
        </button>
      )}
      <div className="floor-plan-ask">
        {planSchedule && <span className="rail-hint">{t("floor.plan.workbench.askHint")}</span>}
        <button
          type="button"
          className={pick === undefined ? "btn-primary" : "secondary"}
          disabled={workbench.busy}
          onClick={() => void workbench.ask()}
        >
          {workbench.busy
            ? t("floor.plan.variants.working")
            : found === null
              ? t("floor.plan.variants.ask")
              : t("floor.plan.tabs.askAgain")}
        </button>
      </div>
      {pick !== undefined && standing !== null && (
        <VariantAction
          slug={slug}
          plan={plan}
          standing={standing}
          names={names}
          busy={workbench.busy}
          onChoose={() => void workbench.choose(pick.variant)}
          onChanged={changed}
        />
      )}
    </>
  );
  const listed = (ids: number[]) => ids.map((id) => names.get(id) ?? id).join(", ");
  const status = (
    <>
      {workbench.stale && (
        <p className="floor-missing" role="status">
          {t("floor.plan.workbench.stale")}
        </p>
      )}
      {workbench.refusal !== null && (
        <p className="save-bar-error" role="alert">
          {t(`floor.plan.workbench.${workbench.refusal}`)}
        </p>
      )}
      {workbench.failed && (
        <p className="save-bar-error" role="alert">
          {t("floor.plan.failed")}
        </p>
      )}
      {found?.infeasible && <InfeasibleText infeasible={found.infeasible} names={names} />}
      {found !== null && found.empty.length > 0 && (
        <p className="muted">{t("floor.plan.variants.empty", { names: listed(found.empty) })}</p>
      )}
      {found !== null && found.capped.length > 0 && (
        <p className="muted">{t("floor.plan.variants.capped", { names: listed(found.capped) })}</p>
      )}
    </>
  );

  return (
    <FloorLayout tab="plan" className="floor-plan">
      <PlanTabs
        tabs={tabs}
        active={current}
        empty={shown.length === 0 ? t("floor.plan.tabs.none") : null}
        actions={actions}
        status={status}
        onPick={setActive}
      />
      {planSchedule ? (
        <PlanDay
          slug={slug}
          setup={setup}
          plan={plan}
          workbench={workbench}
          shown={shown}
          current={current}
          place={place}
          onPlace={setPlace}
          onKostra={() => setActive("kostra")}
          onChanged={changed}
        />
      ) : (
        pick !== undefined &&
        standing !== null && (
          <div className="floor-plan-context">
            <VariantContext
              slug={slug}
              variant={pick.variant}
              standing={standing}
              plan={plan}
              setup={setup}
              names={names}
              onChanged={changed}
            />
          </div>
        )
      )}
      {officials && (
        <section className="floor-plan-assignment">
          <AssignmentActions
            slug={slug}
            setup={setup}
            data={assignments.data}
            load={assignments.load}
          />
          <AssignmentSection
            slug={slug}
            setup={setup}
            data={assignments.data}
            load={assignments.load}
          />
        </section>
      )}
    </FloorLayout>
  );
}
