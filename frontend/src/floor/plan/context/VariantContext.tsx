import { useTranslation } from "react-i18next";

import type { FloorSetup, PlanState, Variant } from "../../floorApi";
import { PinForm, PinList } from "../PinsSection";
import { SensitivitySection } from "../SensitivitySection";
import type { Standing } from "../VariantAction";
import { WorkingDiff } from "../WorkingSection";
import { VariantFigures } from "./VariantFigures";

/** Under the segment's comparison, the shown variant's own context (spec
 *  floor-plan, The variant's context box): its figures, the referees, the
 *  sensitivity and the difference from the published version on the
 *  working version's tab, and the pins with adding one. */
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
      {standing === "working" && <WorkingDiff plan={plan} pistes={setup.pistes} />}
      <PinList slug={slug} pins={plan.pins} setup={setup} onChanged={onChanged} />
      <PinForm slug={slug} setup={setup} onChanged={onChanged} />
    </>
  );
}
