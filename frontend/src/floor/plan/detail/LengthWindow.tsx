import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { FloorSegment } from "../../floorApi";
import { NumberField } from "../../setup/NumberField";
import { FieldNote } from "../../setup/shared";

type Mode = "fixed" | "range" | "planner";

/** A segment's length and window on the Kostra tab (spec floor-plan, The
 *  skeleton is edited on the Kostra tab). "Určí plánovač" is a range with
 *  neither bound; "od–do" chosen with both fields still empty stays chosen
 *  until another mode is. */
export function LengthWindow({
  segment,
  errorAt,
  onChange,
}: {
  segment: FloorSegment;
  errorAt: (field: string) => string | null;
  onChange: (segment: FloorSegment) => void;
}) {
  const { t } = useTranslation();
  const [rangePicked, setRangePicked] = useState(false);
  // a length fixed from outside, as a ceremony's is, ends the empty range
  if (rangePicked && segment.fixed !== null) setRangePicked(false);
  let mode: Mode = "range";
  if (segment.fixed !== null) mode = "fixed";
  else if (segment.min === null && segment.max === null && !rangePicked) mode = "planner";

  function setMode(next: Mode) {
    setRangePicked(next === "range");
    const was = segment.fixed ?? segment.min ?? segment.max;
    if (next === "fixed") onChange({ ...segment, fixed: was ?? 60, min: null, max: null });
    if (next === "range") onChange({ ...segment, fixed: null, min: was, max: null });
    if (next === "planner") onChange({ ...segment, fixed: null, min: null, max: null });
  }

  return (
    <div className="floor-detail-params">
      <fieldset className="floor-detail-param">
        <legend className="floor-detail-label">{t("floor.plan.skeleton.length")}</legend>
        <div className="floor-ticks">
          {(["fixed", "range", "planner"] as const).map((m) => (
            <label key={m}>
              <input type="radio" checked={mode === m} onChange={() => setMode(m)} />
              {t(`floor.plan.detail.mode.${m}`)}
            </label>
          ))}
        </div>
        {mode === "fixed" && (
          <NumberField
            label={t("floor.plan.skeleton.minutes")}
            value={segment.fixed}
            min={1}
            max={1440}
            error={errorAt("fixed")}
            onChange={(value) => onChange({ ...segment, fixed: value ?? 1 })}
          />
        )}
        {mode === "range" && (
          <>
            <NumberField
              label={t("floor.plan.skeleton.min")}
              value={segment.min}
              min={1}
              max={1440}
              error={errorAt("fixed") ?? errorAt("min")}
              onChange={(value) => onChange({ ...segment, min: value })}
            />
            <NumberField
              label={t("floor.plan.skeleton.max")}
              value={segment.max}
              min={1}
              max={1440}
              error={errorAt("max")}
              onChange={(value) => onChange({ ...segment, max: value })}
            />
          </>
        )}
        {mode === "planner" && <FieldNote text={errorAt("fixed") ?? errorAt("min")} />}
      </fieldset>
      <fieldset className="floor-detail-param">
        <legend className="floor-detail-label">{t("floor.plan.skeleton.window")}</legend>
        <label>
          {t("floor.plan.skeleton.windowStart")}
          <input
            type="time"
            value={segment.window_start ?? ""}
            aria-invalid={errorAt("window_start") !== null}
            onChange={(event) => onChange({ ...segment, window_start: event.target.value || null })}
          />
          <FieldNote text={errorAt("window_start")} />
        </label>
        <label>
          {t("floor.plan.skeleton.windowEnd")}
          <input
            type="time"
            value={segment.window_end ?? ""}
            aria-invalid={errorAt("window_end") !== null}
            onChange={(event) => onChange({ ...segment, window_end: event.target.value || null })}
          />
          <FieldNote text={errorAt("window_end")} />
        </label>
      </fieldset>
    </div>
  );
}
