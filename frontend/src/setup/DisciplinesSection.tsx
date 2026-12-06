import { IconArrowUp, IconEdit, IconX } from "@tabler/icons-react";
import { type ChangeEvent, Fragment, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { api, type Criterion, type Discipline, type TournamentDetail } from "../api";
import DisciplineDialog, { type DisciplineIdentity } from "../DisciplineDialog";
import FieldError, { invalidProps } from "../FieldError";
import HelpHint from "../HelpHint";
import { showsEur } from "../money";
import { useFieldValidation } from "../useFieldValidation";
import { apiErrors, type FieldError as FieldErrorValue } from "../validation";
import DisciplineSubrow from "./DisciplineSubrow";
import {
  blankDisciplineRow,
  type DisciplineRow,
  disciplineRowChecks,
  disciplineRowDirty,
  disciplineRowInput,
  disciplineRowTouchesPrice,
  disciplineToRow,
  type RowField,
  type RowFieldProps,
} from "./disciplineRows";
import ExclusivityDialog from "./ExclusivityDialog";
import ExclusivityLine, { offersExclusivity } from "./ExclusivityLine";
import { useExclusionDraft } from "./exclusionDraft";
import QualificationDialog from "./QualificationDialog";
import { disciplineSaveFailure, ratingsOffer } from "./rowQualification";
import {
  recalculateMissing,
  type SaveOutcome,
  type SaverRegistry,
  saveFailureMessage,
  useSectionSaver,
} from "./shared";

export function DisciplinesSection({
  detail,
  slug,
  pricingWarning,
  registry,
  onTeamKindChange,
}: {
  detail: TournamentDetail;
  slug: string;
  pricingWarning: boolean;
  registry: SaverRegistry;
  /** Reports whether the current draft holds a team discipline, so TIMELINE
   *  can offer the composition deadline before the table is saved. */
  onTeamKindChange: (hasTeamDiscipline: boolean) => void;
}) {
  const { t } = useTranslation();
  const [rows, setRows] = useState<DisciplineRow[]>(() => detail.disciplines.map(disciplineToRow));
  const [removed, setRemoved] = useState<Set<string>>(new Set());
  // "new" opens the dialog for a discipline not yet in the table (design
  // discipline-identity-modal: "a row exists only once the dialog is
  // confirmed"); a rowId reopens the dialog on that existing row.
  const [dialogRowId, setDialogRowId] = useState<string | "new" | null>(null);
  // the row whose qualification conditions are open in their own dialog
  const [qualificationRowId, setQualificationRowId] = useState<string | null>(null);
  // the exclusive pairs, drafted beside the rows and saved after them
  const exclusions = useExclusionDraft(detail, rows);
  const exclusionsRef = useRef(exclusions);
  exclusionsRef.current = exclusions;
  const [exclusivityOpen, setExclusivityOpen] = useState(false);
  const eur = showsEur(detail);
  const rate = Number(detail.eur_rate);
  const nextTempId = useRef(0);
  const validation = useFieldValidation();
  const fieldRefs = useRef<Record<string, HTMLInputElement | null>>({});

  const rowsRef = useRef(rows);
  rowsRef.current = rows;
  const removedRef = useRef(removed);
  removedRef.current = removed;

  // The composition deadline itself lives on TIMELINE with the other dates
  // (regroup-setup-parameters), but the draft this table holds is what decides
  // whether it is offered — "including a row added in the current unsaved
  // draft". The two no longer share a component, so the signal is reported up
  // to SetupPanel and passed down to TimelineSection (design Decision 3a).
  const hasTeamRow = rows.some((row) => row.kind === "team");

  useEffect(() => {
    onTeamKindChange(hasTeamRow);
  }, [hasTeamRow, onTeamKindChange]);

  // Reseed from the freshly saved detail only while the section holds no
  // pending changes, so a refetch triggered by another tab's save (or by
  // this tab's own save) cannot stomp still-pending drafts (D8). A row holds
  // none when it matches either the detail it was seeded from (untouched,
  // whatever the refetch now says — turning qualification off empties every
  // row's conditions in force) or the fresh one (just saved).
  const seededFrom = useRef(detail);
  useEffect(() => {
    const clean =
      removedRef.current.size === 0 &&
      !exclusionsRef.current.differs &&
      rowsRef.current.every(
        (row) =>
          !row.isNew &&
          (!disciplineRowDirty(row, detail) || !disciplineRowDirty(row, seededFrom.current)),
      );
    if (clean) {
      const fresh = detail.disciplines.map(disciplineToRow);
      setRows(fresh);
      exclusionsRef.current.reload(detail, fresh);
      setRemoved(new Set());
      seededFrom.current = detail;
    }
  }, [detail]);

  function patchRow(rowId: string, patch: Partial<DisciplineRow>) {
    setRows((prev) => prev.map((row) => (row.rowId === rowId ? { ...row, ...patch } : row)));
  }

  function removeRow(row: DisciplineRow) {
    setRows((prev) => prev.filter((r) => r.rowId !== row.rowId));
    exclusions.dropRow(row.rowId);
    // the server knows this row by its original slug, not a possibly-edited
    // draft one (design discipline-identity-modal D7)
    if (!row.isNew) setRemoved((prev) => new Set(prev).add(row.originalSlug));
  }

  function rowIdentity(row: DisciplineRow): DisciplineIdentity {
    return {
      kind: row.kind,
      weapon: row.weapon,
      weaponCustom: row.weaponCustom,
      gender: row.gender,
      material: row.material,
      name: row.name,
      slug: row.slug,
    };
  }

  // Confirming the dialog writes to the local draft only — no addDiscipline
  // or updateDiscipline call here; the tab's save control stays the only
  // writer (design discipline-identity-modal D2, setup-navigation).
  //
  // An unsaved row's pairs are its seed against every other row, set on adding
  // it and again on confirming its identity; a saved row is never reseeded
  // (design add-discipline-exclusivity D2).
  function confirmDialog(identity: DisciplineIdentity) {
    const current = rowsRef.current;
    if (dialogRowId === "new") {
      const added = {
        ...blankDisciplineRow(`new-${nextTempId.current++}`, current.length),
        ...identity,
      };
      setRows((prev) => [...prev, added]);
      exclusions.seed(added, [...current, added]);
    } else if (dialogRowId !== null) {
      patchRow(dialogRowId, identity);
      const row = current.find((r) => r.rowId === dialogRowId);
      if (row?.isNew) {
        const patched = { ...row, ...identity };
        exclusions.seed(
          patched,
          current.map((r) => (r.rowId === row.rowId ? patched : r)),
        );
      } else if (identity.kind === "team") {
        exclusions.dropRow(dialogRowId);
      }
    }
    setDialogRowId(null);
  }

  // Like the identity dialog, confirming stages the list into the row's draft;
  // the tab's save sends it (design add-qualification-criteria D7).
  function confirmQualification(criteria: Criterion[]) {
    if (qualificationRowId !== null) patchRow(qualificationRowId, { qualification: criteria });
    setQualificationRowId(null);
  }

  // Up-only reorder (same interaction as the team roster editor): swapping a
  // row with its predecessor both in display order and in `ordinal` marks
  // only those two rows dirty, so an untouched row never re-saves.
  function moveRowUp(index: number) {
    if (index <= 0) return;
    setRows((prev) => {
      const next = [...prev];
      const above = next[index - 1];
      const row = next[index];
      if (above === undefined || row === undefined) return prev;
      next[index - 1] = { ...row, ordinal: above.ordinal };
      next[index] = { ...above, ordinal: row.ordinal };
      return next;
    });
  }

  function recalculateAll() {
    setRows((prev) =>
      prev.map((row) => {
        const [fee, fee_eur] = recalculateMissing(row.fee, row.fee_eur, rate);
        return { ...row, fee, fee_eur };
      }),
    );
  }

  const pendingDisciplineCount =
    removed.size +
    rows.filter((row) => row.isNew || disciplineRowDirty(row, detail)).length +
    (exclusions.changed ? 1 : 0);

  function allDisciplineChecks(): Array<() => FieldErrorValue | null> {
    return rows.flatMap((row) => Object.values(disciplineRowChecks(row, detail.local_currency)));
  }

  useSectionSaver(registry, "disciplines", "disciplines", {
    pendingCount: pendingDisciplineCount,
    touchesPrice: rows.some((row) => disciplineRowTouchesPrice(row, detail)),
    validate: () => validation.validateAll(allDisciplineChecks()),
    focusFirstInvalid: () => {
      for (const row of rows) {
        for (const [field, check] of Object.entries(
          disciplineRowChecks(row, detail.local_currency),
        )) {
          if (check()) {
            fieldRefs.current[`${field}-${row.rowId}`]?.focus();
            return;
          }
        }
      }
    },
    flush: async () => {
      const outcomes: SaveOutcome[] = [];
      const stillRemoved = new Set<string>();
      for (const rowSlug of removed) {
        try {
          await api.deleteDiscipline(slug, rowSlug);
          outcomes.push({ change: rowSlug, section: "disciplines", error: null });
        } catch (err) {
          stillRemoved.add(rowSlug);
          const message = saveFailureMessage(err, [], detail, t);
          outcomes.push({ change: rowSlug, section: "disciplines", error: message });
        }
      }

      const results = new Map<string, string | null>();
      const created = new Map<string, Discipline>();
      for (const row of rowsRef.current.filter(
        (row) => !row.isNew && disciplineRowDirty(row, detail),
      )) {
        try {
          const saved = await api.updateDiscipline(
            slug,
            row.originalSlug,
            disciplineRowInput(row, detail),
          );
          results.set(row.rowId, null);
          created.set(row.rowId, saved);
          outcomes.push({ change: saved.slug, section: "disciplines", error: null });
        } catch (err) {
          const refused = apiErrors(err);
          const fieldErrors = refused.map((e) => ({
            ...e,
            field: `${e.field}-${row.rowId}`,
          }));
          validation.applyApiErrors(fieldErrors);
          const message = disciplineSaveFailure(err, refused, row, detail, t);
          results.set(row.rowId, message);
          outcomes.push({ change: row.slug, section: "disciplines", error: message });
        }
      }
      for (const row of rowsRef.current.filter((row) => row.isNew)) {
        try {
          const saved = await api.addDiscipline(slug, disciplineRowInput(row, detail));
          results.set(row.rowId, null);
          created.set(row.rowId, saved);
          outcomes.push({ change: saved.slug, section: "disciplines", error: null });
        } catch (err) {
          const refused = apiErrors(err);
          const fieldErrors = refused.map((e) => ({
            ...e,
            field: `${e.field}-${row.rowId}`,
          }));
          validation.applyApiErrors(fieldErrors);
          const message = disciplineSaveFailure(err, refused, row, detail, t);
          results.set(row.rowId, message);
          outcomes.push({ change: row.slug || row.name, section: "disciplines", error: message });
        }
      }

      // the pairs last, once every new row has a slug; sent whole whenever the
      // draft differs from what is stored, a new row's seed included (design
      // add-discipline-exclusivity D2, D4)
      if (exclusions.differs) {
        const savedSlugs = new Map([...created].map(([rowId, saved]) => [rowId, saved.slug]));
        try {
          await api.putDisciplineExclusions(slug, exclusions.slugPairs(savedSlugs));
          // a row that failed to save had no slug to send its pairs under
          if ([...results.values()].every((result) => result === null)) exclusions.markSaved();
          outcomes.push({
            change: t("setup.exclusivity.title"),
            section: "disciplines",
            error: null,
          });
        } catch (err) {
          outcomes.push({
            change: t("setup.exclusivity.title"),
            section: "disciplines",
            error: saveFailureMessage(err, [], detail, t),
          });
        }
      }

      setRemoved(stillRemoved);
      setRows((prev) =>
        prev.map((row) => {
          const result = results.get(row.rowId);
          if (result === undefined) return row;
          if (result !== null) return { ...row, error: result };
          const saved = created.get(row.rowId);
          return saved
            ? { ...disciplineToRow(saved), rowId: row.rowId }
            : { ...row, isNew: false, error: null };
        }),
      );
      return outcomes;
    },
  });

  // "new" names no row, and a row can be removed while its dialog is open
  const dialogRow = rows.find((row) => row.rowId === dialogRowId);
  const qualificationRow = rows.find((row) => row.rowId === qualificationRowId);

  return (
    <section className="rail-card">
      <h2>{t("setup.disciplines.title")}</h2>
      {pricingWarning && <p className="login-error">{t("setup.pricingWarning")}</p>}
      <table className="sheet-table">
        <thead>
          <tr>
            <th>
              {t("setup.disciplines.name")}
              <HelpHint text={t("setup.disciplines.nameHint")} />
            </th>
            <th>
              {t("setup.disciplines.slug")}
              <HelpHint text={t("setup.disciplines.slugHint")} />
            </th>
            <th className="col-num">{t("setup.disciplines.capacity")}</th>
            <th className="col-num">
              {t("setup.disciplines.fee", { currency: detail.local_currency })}
            </th>
            {eur && <th className="col-num">{t("setup.disciplines.feeEur")}</th>}
            <th className="col-actions" />
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => {
            const checks = disciplineRowChecks(row, detail.local_currency);
            function fieldProps(field: RowField): RowFieldProps {
              const check = checks[field];
              const scopedKey = `${field}-${row.rowId}`;
              return {
                ref: (el: HTMLInputElement | null) => {
                  fieldRefs.current[scopedKey] = el;
                },
                value: row[field],
                onChange: (event: ChangeEvent<HTMLInputElement>) => {
                  patchRow(row.rowId, { [field]: event.target.value });
                  validation.clearIfValid(scopedKey, check);
                },
                onBlur: () => validation.touch(scopedKey, check),
                ...invalidProps(scopedKey, validation.errors[scopedKey]),
              };
            }
            return (
              <Fragment key={row.rowId}>
                <tr>
                  <td>
                    <strong>{row.name}</strong>
                  </td>
                  <td>
                    <span className="muted">{row.slug}</span>
                  </td>
                  <td className="col-num">
                    <div className="cell-input-row">
                      <input
                        className="cell-input"
                        type="text"
                        inputMode="numeric"
                        {...fieldProps("capacity")}
                      />
                      <span className="muted">
                        {row.kind === "team"
                          ? t("setup.disciplines.capacityUnitTeam")
                          : t("setup.disciplines.capacityUnitIndividual")}
                      </span>
                    </div>
                    <FieldError
                      field={`capacity-${row.rowId}`}
                      error={validation.errors[`capacity-${row.rowId}`]}
                    />
                  </td>
                  <td className="col-num">
                    <div className="cell-input-row">
                      <input
                        className="cell-input"
                        type="text"
                        inputMode="numeric"
                        {...fieldProps("fee")}
                      />
                      {row.kind === "team" && (
                        <span className="muted">{t("setup.disciplines.feeUnitTeam")}</span>
                      )}
                    </div>
                    <FieldError
                      field={`fee-${row.rowId}`}
                      error={validation.errors[`fee-${row.rowId}`]}
                    />
                  </td>
                  {eur && (
                    <td className="col-num">
                      <div className="cell-input-row">
                        <input
                          className="cell-input"
                          type="text"
                          inputMode="numeric"
                          {...fieldProps("fee_eur")}
                        />
                      </div>
                      <FieldError
                        field={`fee_eur-${row.rowId}`}
                        error={validation.errors[`fee_eur-${row.rowId}`]}
                      />
                    </td>
                  )}
                  <td className="col-actions">
                    <div className="row-actions">
                      <button
                        type="button"
                        className="row-action"
                        title={t("actions.moveUp")}
                        disabled={index === 0}
                        onClick={() => moveRowUp(index)}
                      >
                        <IconArrowUp size={16} stroke={1.5} />
                      </button>
                      {!row.identityFrozen && (
                        <button
                          type="button"
                          className="row-action"
                          title={t("setup.disciplines.reopen")}
                          onClick={() => setDialogRowId(row.rowId)}
                        >
                          <IconEdit size={16} stroke={1.5} />
                        </button>
                      )}
                      <button
                        type="button"
                        className="row-action"
                        title={t("actions.delete")}
                        onClick={() => removeRow(row)}
                      >
                        <IconX size={16} stroke={1.5} />
                      </button>
                    </div>
                  </td>
                </tr>
                <DisciplineSubrow
                  row={row}
                  colSpan={eur ? 6 : 5}
                  showTeamBounds={row.kind === "team" && detail.feature_teams}
                  showSchedule={detail.feature_schedule}
                  showQualification={detail.feature_qualification}
                  fieldProps={fieldProps}
                  errors={validation.errors}
                  onEditQualification={() => setQualificationRowId(row.rowId)}
                />
              </Fragment>
            );
          })}
        </tbody>
      </table>
      <button type="button" className="link-button" onClick={() => setDialogRowId("new")}>
        + {t("setup.disciplines.add")}
      </button>
      {eur && (
        <button
          type="button"
          className="link-button"
          disabled={!Number.isFinite(rate) || rate <= 0}
          onClick={recalculateAll}
        >
          {t("setup.recalculateMissing")}
        </button>
      )}
      {offersExclusivity(detail.registrations_kept_by, rows) && (
        <ExclusivityLine
          rows={rows}
          pairs={exclusions.pairs}
          onEdit={() => setExclusivityOpen(true)}
        />
      )}
      {dialogRowId !== null && (
        <DisciplineDialog
          initial={dialogRow === undefined ? null : rowIdentity(dialogRow)}
          otherNames={rows.filter((row) => row.rowId !== dialogRowId).map((row) => row.name)}
          otherSlugs={
            new Set(rows.filter((row) => row.rowId !== dialogRowId).map((row) => row.slug))
          }
          offerKind={detail.feature_teams}
          onConfirm={confirmDialog}
          onClose={() => setDialogRowId(null)}
        />
      )}
      {exclusivityOpen && (
        <ExclusivityDialog
          rows={rows}
          initial={exclusions.pairs}
          pairsHeld={detail.pairs_held}
          onConfirm={(pairs) => {
            exclusions.replace(pairs);
            setExclusivityOpen(false);
          }}
          onClose={() => setExclusivityOpen(false)}
        />
      )}
      {qualificationRow !== undefined && (
        <QualificationDialog
          disciplineName={qualificationRow.name}
          initial={qualificationRow.qualification}
          ratings={ratingsOffer(qualificationRow, detail)}
          onConfirm={confirmQualification}
          onClose={() => setQualificationRowId(null)}
        />
      )}
    </section>
  );
}
