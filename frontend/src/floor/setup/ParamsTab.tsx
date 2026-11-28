import { useTranslation } from "react-i18next";

import type { FloorParams } from "../floorApi";
import {
  FieldNote,
  SectionCard,
  type SectionProps,
  useDraft,
  useErrorText,
  useSectionSave,
  wholeNumber,
} from "./shared";

/** Setup's parameters, each with its kind in words and a line under it
 *  saying what it does: the slack planned into each segment, the minimum
 *  rest and, with officials planned, rotating referees in pools (spec
 *  floor-setup, Parameters have a default and one editor). Hidden, the
 *  rotation keeps its stored value. Where finals go is the skeleton's; the
 *  pool-size preference and the draw weights are the plan's. */
export function ParamsTab({
  slug,
  onSaved,
  onDirty,
  params,
  officials,
}: SectionProps & { params: FloorParams; officials: boolean }) {
  const { t } = useTranslation();
  const [draft, setDraft, dirty] = useDraft(params, "params", onDirty);
  const { errors, failed, saving, save } = useSectionSave(slug, "params", onSaved);
  const errorAt = useErrorText(errors);

  return (
    <SectionCard
      title={t("floor.setup.params.title")}
      dirty={dirty}
      saving={saving}
      failed={failed}
      onSave={() => void save(draft)}
    >
      <table className="sheet-table floor-params">
        <tbody>
          <tr>
            <th scope="row">
              <label htmlFor="floor-param-slack">{t("floor.setup.params.slack_percent")}</label>
            </th>
            <td>
              <input
                id="floor-param-slack"
                type="number"
                inputMode="numeric"
                min={0}
                max={100}
                value={draft.slack_percent}
                onChange={(event) =>
                  setDraft({ ...draft, slack_percent: wholeNumber(event.target.value) ?? 0 })
                }
              />
              <FieldNote text={errorAt("slack_percent")} />
            </td>
            <td className="muted">{t("floor.setup.params.kind.preference")}</td>
          </tr>
          <Explained text={t("floor.setup.params.slack_percentHint")} />
          <tr>
            <th scope="row">
              <label htmlFor="floor-param-min-rest">
                {t("floor.setup.params.min_rest_minutes")}
              </label>
            </th>
            <td>
              <input
                id="floor-param-min-rest"
                type="number"
                inputMode="numeric"
                min={0}
                max={240}
                value={draft.min_rest_minutes}
                onChange={(event) =>
                  setDraft({ ...draft, min_rest_minutes: wholeNumber(event.target.value) ?? 0 })
                }
              />
              <FieldNote text={errorAt("min_rest_minutes")} />
            </td>
            <td className="muted">{t("floor.setup.params.kind.estimate")}</td>
          </tr>
          <Explained text={t("floor.setup.params.min_rest_minutesHint")} />
          {officials && (
            <>
              <tr>
                <th scope="row">
                  <label htmlFor="floor-param-rotate">
                    {t("floor.setup.params.rotate_referees")}
                  </label>
                </th>
                <td>
                  <input
                    id="floor-param-rotate"
                    type="checkbox"
                    checked={draft.rotate_referees}
                    onChange={(event) =>
                      setDraft({ ...draft, rotate_referees: event.target.checked })
                    }
                  />
                </td>
                <td className="muted">{t("floor.setup.params.kind.preference")}</td>
              </tr>
              <Explained text={t("floor.setup.params.rotate_refereesHint")} />
            </>
          )}
        </tbody>
      </table>
    </SectionCard>
  );
}

/** The line under a parameter: what it does to the plan, in plain words. */
function Explained({ text }: { text: string }) {
  return (
    <tr className="floor-param-explained">
      <td colSpan={3} className="muted">
        {text}
      </td>
    </tr>
  );
}
