import { useTranslation } from "react-i18next";

import type { Infeasible } from "../floorApi";
import { dayLabel } from "../setup/shared";

/** Why there is no variant, in one of four messages that are never merged:
 *  a structure, a pin, a rule, an overrun (spec floor-planner, Explaining an
 *  empty result). An overrun names its segment, and a fixed length by its
 *  minutes; where referees are the cause, the place no one could take is
 *  named too. */
export function InfeasibleText({
  infeasible,
  names,
}: {
  infeasible: Infeasible;
  names: Map<number, string>;
}) {
  const { t, i18n } = useTranslation();
  const { reason, subject } = infeasible;
  let text: string;
  if (reason === "structure") {
    text = t("floor.plan.infeasible.structure", {
      name: typeof subject === "string" ? (names.get(Number(subject)) ?? subject) : "",
      detail: infeasible.detail,
    });
  } else if (reason === "pin" && typeof subject !== "string" && "kind" in subject) {
    const name = names.get(Number(subject.target)) ?? subject.target;
    text = t(`floor.plan.infeasible.pin.${subject.kind}`, {
      name,
      day: subject.day ?? "",
      k: subject.k ?? "",
      defaultValue: t("floor.plan.infeasible.pin.other", { name }),
    });
  } else if (reason === "rule") {
    text = t("floor.plan.infeasible.rule", {
      rule: t(`floor.plan.rules.${typeof subject === "string" ? subject : ""}`),
    });
  } else if (typeof subject !== "string" && "segment" in subject && subject.segment) {
    // the segment that overruns, and its fixed length or the bound it overran
    text =
      infeasible.fixed != null
        ? t("floor.plan.infeasible.overrunFixed", {
            segment: subject.segment,
            fixed: infeasible.fixed,
            needed: infeasible.fixed + infeasible.minutes,
          })
        : t("floor.plan.infeasible.overrunSegment", {
            segment: subject.segment,
            minutes: infeasible.minutes,
            bound: t(`floor.plan.variants.bound.${infeasible.detail}`, { defaultValue: "" }),
          });
  } else {
    text = t("floor.plan.infeasible.overrun", { minutes: infeasible.minutes });
  }
  // where referees are the cause: whom the plan lacked, for what, from when
  const short = infeasible.short;
  const lacking =
    short == null
      ? null
      : t(short.main ? "floor.plan.infeasible.shortMain" : "floor.plan.infeasible.shortSide", {
          discipline: names.get(short.discipline_id) ?? "",
          day: short.date === null ? "" : dayLabel(short.date, i18n.language),
          at: short.at,
        });
  return (
    <p className="floor-missing" role="status">
      {text}
      {lacking !== null && ` ${lacking}`}
    </p>
  );
}
