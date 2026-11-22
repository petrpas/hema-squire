import { useTranslation } from "react-i18next";

import type { FloorFormat } from "../floorApi";
import { FieldNote, wholeNumber } from "./shared";

/** Referees per bout, per stage, as "1 hlavní + [n] vedlejší" (spec
 *  floor-setup, Every discipline has a format). A block always has one main
 *  place, so the main referee is stated and only the side referees are
 *  asked; the format stores the total, 1 + n. */
export function RefereesFields({
  format,
  pools,
  errorAt,
  onChange,
}: {
  format: FloorFormat;
  /** false for a discipline that takes over: it fences no pools */
  pools: boolean;
  errorAt: (field: string) => string | null;
  onChange: (fields: Partial<FloorFormat>) => void;
}) {
  const { t } = useTranslation();

  return (
    <fieldset className="floor-referees">
      <legend>{t("floor.setup.formats.referees")}</legend>
      {pools && (
        <RefereeRow
          stage={t("floor.setup.formats.referees_pool")}
          total={format.referees_pool}
          error={errorAt("referees_pool")}
          onChange={(total) => onChange({ referees_pool: total })}
        />
      )}
      <RefereeRow
        stage={t("floor.setup.formats.referees_elim")}
        total={format.referees_elim}
        error={errorAt("referees_elim")}
        onChange={(total) => onChange({ referees_elim: total })}
      />
    </fieldset>
  );
}

function RefereeRow({
  stage,
  total,
  error,
  onChange,
}: {
  stage: string;
  total: number;
  error: string | null;
  onChange: (total: number) => void;
}) {
  const { t } = useTranslation();
  return (
    <>
      <label className="floor-referees-row">
        <span>{stage}</span>
        <span>{t("floor.setup.formats.refereesMain")}</span>
        <input
          type="number"
          inputMode="numeric"
          min={0}
          max={8}
          aria-label={t("floor.setup.formats.refereesSideOf", { stage })}
          value={Math.max(total - 1, 0)}
          onChange={(event) => onChange(1 + (wholeNumber(event.target.value) ?? 0))}
        />
        <span>{t("floor.setup.formats.refereesSide")}</span>
      </label>
      <FieldNote text={error} />
    </>
  );
}
