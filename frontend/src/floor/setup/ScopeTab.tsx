import { useTranslation } from "react-i18next";

import HelpHint from "../../HelpHint";
import type { FloorScope } from "../floorApi";
import {
  FieldNote,
  SectionCard,
  type SectionProps,
  useDraft,
  useErrorText,
  useSectionSave,
} from "./shared";

/** What the floor plans: four ticks nested by what they depend on (spec
 *  floor-setup, Scope decides what is planned). Turning one off turns off
 *  those under it, hides what it governs and deletes nothing. What a tick
 *  means is behind its [i], never running text. */
export function ScopeTab({ slug, onSaved, onDirty, scope }: SectionProps & { scope: FloorScope }) {
  const { t } = useTranslation();
  const [draft, setDraft, dirty] = useDraft(scope, "scope", onDirty);
  const { errors, failed, saving, save } = useSectionSave(slug, "scope", onSaved);
  const errorAt = useErrorText(errors);

  function schedule(on: boolean) {
    setDraft(
      on
        ? { ...draft, plan_schedule: true }
        : {
            plan_schedule: false,
            multi_day: false,
            plan_officials: false,
            fencing_referees: false,
          },
    );
  }

  function officials(on: boolean) {
    setDraft({ ...draft, plan_officials: on, fencing_referees: on && draft.fencing_referees });
  }

  return (
    <SectionCard
      title={t("floor.setup.scope.title")}
      dirty={dirty}
      saving={saving}
      failed={failed}
      onSave={() => void save(draft)}
    >
      <div className="floor-scope">
        <div className="floor-scope-item">
          <label className="floor-check">
            <input
              type="checkbox"
              checked={draft.plan_schedule}
              onChange={(event) => schedule(event.target.checked)}
            />
            {t("floor.setup.scope.plan_schedule")}
            <HelpHint text={t("floor.setup.scope.plan_scheduleHint")} />
          </label>
        </div>
        <div className="floor-scope-item floor-nested">
          <label className="floor-check">
            <input
              type="checkbox"
              checked={draft.multi_day}
              disabled={!draft.plan_schedule}
              onChange={(event) => setDraft({ ...draft, multi_day: event.target.checked })}
            />
            {t("floor.setup.scope.multi_day")}
          </label>
          <FieldNote text={errorAt("multi_day")} />
        </div>
        <div className="floor-scope-item floor-nested">
          <label className="floor-check">
            <input
              type="checkbox"
              checked={draft.plan_officials}
              disabled={!draft.plan_schedule}
              onChange={(event) => officials(event.target.checked)}
            />
            {t("floor.setup.scope.plan_officials")}
          </label>
          <FieldNote text={errorAt("plan_officials")} />
        </div>
        <div className="floor-scope-item floor-nested-2">
          <label className="floor-check">
            <input
              type="checkbox"
              checked={draft.fencing_referees}
              disabled={!draft.plan_officials}
              onChange={(event) => setDraft({ ...draft, fencing_referees: event.target.checked })}
            />
            {t("floor.setup.scope.fencing_referees")}
            <HelpHint text={t("floor.setup.scope.fencing_refereesHint")} />
          </label>
          <FieldNote text={errorAt("fencing_referees")} />
        </div>
      </div>
    </SectionCard>
  );
}
