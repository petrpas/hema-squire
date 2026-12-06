import { IconX } from "@tabler/icons-react";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import type { Criterion, CriterionBound, CriterionKind } from "../api";
import { QUALIFICATION_MAX_CONDITIONS } from "../constraints";
import FieldError, { invalidProps } from "../FieldError";
import Modal from "../Modal";
import { parseInteger } from "../numeric";
import QualificationLine from "../QualificationLine";
import { CRITERION_BOUNDS, qualificationProblems, RATINGS_KINDS } from "../qualification";
import type { FieldError as FieldErrorValue } from "../validation";

/** Whether the discipline takes HEMA Ratings conditions, and what to say about
 *  it: the category the figures are read from (null while the discipline's
 *  identity is unsaved and the server has not named it yet), or why only free
 *  text is offered. */
export type RatingsOffer =
  | { accepted: true; category: string | null }
  | { accepted: false; reason: "team" | "unrated" };

/** One condition as the dialog edits it: the threshold as typed, so a half
 *  typed number stays on screen rather than being parsed away. */
type ConditionDraft = {
  key: number;
  kind: CriterionKind;
  bound: CriterionBound | null;
  threshold: string;
  text: string;
};

function toDraft(criterion: Criterion, key: number): ConditionDraft {
  return {
    key,
    kind: criterion.kind,
    bound: criterion.bound,
    threshold: criterion.threshold === null ? "" : String(criterion.threshold),
    text: criterion.text ?? "",
  };
}

function toCriterion(draft: ConditionDraft): Criterion {
  if (draft.kind === "text") {
    return { kind: "text", bound: null, threshold: null, text: draft.text.trim() };
  }
  const parsed = parseInteger(draft.threshold);
  return {
    kind: draft.kind,
    bound: draft.bound,
    threshold: parsed.ok ? parsed.value : null,
    text: null,
  };
}

/** The errors a typed threshold carries before it is a number at all. */
function thresholdParseError(draft: ConditionDraft, index: number): FieldErrorValue | null {
  if (draft.kind === "text" || draft.threshold.trim() === "") return null;
  const parsed = parseInteger(draft.threshold);
  return parsed.ok
    ? null
    : { field: `qualification.${index}.threshold`, code: parsed.code, params: {} };
}

/** A discipline's qualification conditions, edited in a dialog of their own
 *  (spec qualification-criteria, design add-qualification-criteria D7).
 *
 *  Not the identity dialog: that one owns exactly the fields that freeze
 *  together, and conditions never freeze. Confirming stages the list into the
 *  row's draft and writes nothing; the tab's save does, as it does for
 *  identity. A condition the server would refuse is stated at that condition,
 *  and the dialog cannot be confirmed until it is resolved. */
export default function QualificationDialog({
  disciplineName,
  initial,
  ratings,
  onConfirm,
  onClose,
}: {
  disciplineName: string;
  initial: readonly Criterion[];
  ratings: RatingsOffer;
  onConfirm: (criteria: Criterion[]) => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const nextKey = useRef(initial.length);
  const [drafts, setDrafts] = useState<ConditionDraft[]>(() =>
    initial.map((criterion, index) => toDraft(criterion, index)),
  );
  // conditions whose field has been left at least once: a condition just
  // appended is empty by design, and is not told so before it is filled in
  const [left, setLeft] = useState<ReadonlySet<number>>(new Set());

  const criteria = drafts.map(toCriterion);
  const errors = [
    ...drafts
      .map((draft, index) => thresholdParseError(draft, index))
      .filter((error): error is FieldErrorValue => error !== null),
    ...qualificationProblems(criteria, ratings.accepted),
  ];
  // one message per condition: the first that applies is the one to resolve.
  // An empty field still keeps the dialog from being confirmed while unsaid.
  const errorAt = (index: number, key: number): FieldErrorValue | undefined =>
    errors.find(
      (error) =>
        (error.field === `qualification.${index}` ||
          error.field.startsWith(`qualification.${index}.`)) &&
        (error.code !== "required" || left.has(key)),
    );
  const listError = errors.find((error) => error.field === "qualification");

  function patch(key: number, change: Partial<ConditionDraft>) {
    setDrafts((prev) => prev.map((draft) => (draft.key === key ? { ...draft, ...change } : draft)));
  }

  function changeKind(draft: ConditionDraft, kind: CriterionKind) {
    // a kind's columns only: free text carries no bound or threshold, a HEMA
    // Ratings condition no text (the backend refuses a mixed shape)
    patch(
      draft.key,
      kind === "text"
        ? { kind, bound: null, threshold: "" }
        : { kind, bound: draft.bound ?? "reaches", text: "" },
    );
  }

  function append() {
    const key = nextKey.current++;
    setDrafts((prev) => [
      ...prev,
      ratings.accepted
        ? { key, kind: "hr_rating", bound: "reaches", threshold: "", text: "" }
        : { key, kind: "text", bound: null, threshold: "", text: "" },
    ]);
  }

  function remove(key: number) {
    setDrafts((prev) => prev.filter((draft) => draft.key !== key));
  }

  return (
    <Modal onClose={onClose}>
      <div className="modal modal-wide">
        <h2>{t("setup.qualification.title", { name: disciplineName })}</h2>
        <p className="rail-hint">
          {ratings.accepted
            ? ratings.category === null
              ? t("setup.qualification.categoryOnSave")
              : t("setup.qualification.category", { category: ratings.category })
            : t(`setup.qualification.textOnly.${ratings.reason}`)}
        </p>
        {/* wherever HEMA Rank is offered: a fencer inactive for 24 months
            holds no rank, so a rank condition passes them and only a rating
            condition reaches them (spec qualification-criteria) */}
        {ratings.accepted && <p className="rail-hint">{t("setup.qualification.rankActive")}</p>}
        {drafts.length > 0 && (
          <ol className="qualification-conditions">
            {drafts.map((draft, index) => {
              const error = errorAt(index, draft.key);
              const leave = () => setLeft((prev) => new Set(prev).add(draft.key));
              const errorField = `qualification-${draft.key}`;
              // a HEMA Ratings kind stays selectable on a condition already
              // holding it, so the select can show what is stored and the
              // error below can say why it has to go
              const kinds: CriterionKind[] = [
                ...RATINGS_KINDS.filter((kind) => ratings.accepted || kind === draft.kind),
                "text",
              ];
              return (
                <li key={draft.key} className="qualification-condition">
                  <div className="qualification-condition-fields">
                    {/* the inputs wrap among themselves on a narrow screen;
                        the remove control stays at the condition's first line */}
                    <div className="qualification-condition-inputs">
                      <select
                        aria-label={t("setup.qualification.kindLabel")}
                        value={draft.kind}
                        onChange={(event) => changeKind(draft, event.target.value as CriterionKind)}
                      >
                        {kinds.map((kind) => (
                          <option key={kind} value={kind}>
                            {t(`setup.qualification.kind.${kind}`)}
                          </option>
                        ))}
                      </select>
                      {draft.kind === "text" ? (
                        <input
                          className="qualification-text"
                          aria-label={t("setup.qualification.textLabel")}
                          value={draft.text}
                          onChange={(event) => patch(draft.key, { text: event.target.value })}
                          onBlur={leave}
                          {...invalidProps(errorField, error)}
                        />
                      ) : (
                        <>
                          <select
                            aria-label={t("setup.qualification.boundLabel")}
                            value={draft.bound ?? "reaches"}
                            onChange={(event) =>
                              patch(draft.key, { bound: event.target.value as CriterionBound })
                            }
                          >
                            {CRITERION_BOUNDS.map((bound) => (
                              <option key={bound} value={bound}>
                                {t(`setup.qualification.bound.${draft.kind}.${bound}`)}
                              </option>
                            ))}
                          </select>
                          <input
                            className="cell-input"
                            type="text"
                            inputMode="numeric"
                            aria-label={t("setup.qualification.thresholdLabel")}
                            value={draft.threshold}
                            onChange={(event) =>
                              patch(draft.key, { threshold: event.target.value })
                            }
                            onBlur={leave}
                            {...invalidProps(errorField, error)}
                          />
                        </>
                      )}
                    </div>
                    <button
                      type="button"
                      className="row-action"
                      title={t("setup.qualification.remove")}
                      onClick={() => remove(draft.key)}
                    >
                      <IconX size={16} stroke={1.5} />
                    </button>
                  </div>
                  <FieldError field={errorField} error={error} />
                </li>
              );
            })}
          </ol>
        )}
        <FieldError field="qualification" error={listError} />
        <button
          type="button"
          className="link-button"
          disabled={drafts.length >= QUALIFICATION_MAX_CONDITIONS}
          onClick={append}
        >
          + {t("setup.qualification.add")}
        </button>
        <div className="qualification-preview">
          <span className="muted">{t("setup.qualification.preview")}</span>
          {criteria.length === 0 ? (
            <span className="muted">{t("setup.qualification.empty")}</span>
          ) : (
            <QualificationLine criteria={criteria} />
          )}
        </div>
        <div className="modal-actions">
          <button type="button" className="secondary" onClick={onClose}>
            {t("common.cancel")}
          </button>
          <button
            type="button"
            className="btn-primary"
            disabled={errors.length > 0}
            onClick={() => onConfirm(criteria)}
          >
            {t("setup.qualification.confirm")}
          </button>
        </div>
      </div>
    </Modal>
  );
}
