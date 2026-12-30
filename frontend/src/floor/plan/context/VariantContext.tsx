import { useTranslation } from "react-i18next";

import type { FloorSetup, PlanState, Variant } from "../../floorApi";
import { PinsSection } from "../PinsSection";
import { SensitivitySection } from "../SensitivitySection";
import type { Standing } from "../VariantAction";
import { VariantFigures } from "./VariantFigures";

/** Under the segment's comparison, the shown variant's own context (spec
 *  floor-plan, The variant's context box): its figures, the referees, the
 *  sensitivity on the working version's tab, and the fixed planner
 *  constraints. */
export function VariantContext({
  slug,
  variant,
  standing,
  plan,
  setup,
  names,
  onChanged,
}: {
  slug: string;
  variant: Variant;
  standing: Standing;
  plan: PlanState;
  setup: FloorSetup;
  names: Map<number, string>;
  onChanged: () => void;
}) {
  const { t } = useTranslation();
  const schedule = setup.scope.plan_schedule;
  return (
    <>
      <VariantFigures variant={variant} names={names} />
      {schedule && !setup.scope.plan_officials && (
        <p className="floor-missing">{t("floor.plan.workbench.referees.unchecked")}</p>
      )}
      {standing === "working" && plan.sensitivity && (
        <SensitivitySection sensitivity={plan.sensitivity} names={names} />
      )}
      <PinsSection
        slug={slug}
        pins={plan.pins}
        counts={plan.pool_counts ?? {}}
        setup={setup}
        onChanged={onChanged}
      />
    </>
  );
}
