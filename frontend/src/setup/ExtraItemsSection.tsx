import { IconX } from "@tabler/icons-react";
import { type ChangeEvent, Fragment, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { api, type ExtraCategory, type ItemAvailability, type TournamentDetail } from "../api";
import FieldError, { invalidProps } from "../FieldError";
import { showsEur } from "../money";
import { useFieldValidation } from "../useFieldValidation";
import { apiErrors, type FieldError as FieldErrorValue } from "../validation";
import ExtraItemSubrow from "./ExtraItemSubrow";
import {
  blankExtraRow,
  type ExtraRow,
  extraItemToRow,
  extraRowChecks,
  extraRowDirty,
  extraRowInput,
  extraRowTouchesPrice,
} from "./extraItemRows";
import {
  _int,
  EXTRA_CATEGORIES,
  isActionCategory,
  recalculateMissing,
  type SaveOutcome,
  type SaverRegistry,
  saveFailureMessage,
  useSectionSaver,
} from "./shared";

export function ExtraItemsSection({
  detail,
  slug,
  pricingWarning,
  registry,
}: {
  detail: TournamentDetail;
  slug: string;
  pricingWarning: boolean;
  registry: SaverRegistry;
}) {
  const { t } = useTranslation();
  const [rows, setRows] = useState<ExtraRow[]>(() => detail.extra_items.map(extraItemToRow));
  const [places, setPlaces] = useState<ItemAvailability[]>([]);
  const [removed, setRemoved] = useState<Set<number>>(new Set());
  const eur = showsEur(detail);
  const rate = Number(detail.eur_rate);
  const nextTempId = useRef(0);
  const validation = useFieldValidation();
  const fieldRefs = useRef<Record<string, HTMLInputElement | null>>({});

  const rowsRef = useRef(rows);
  rowsRef.current = rows;
  const removedRef = useRef(removed);
  removedRef.current = removed;

  // Reseed from the freshly saved detail only while the section holds no
  // pending changes (D8), matching the discipline table's guard.
  useEffect(() => {
    const clean =
      removedRef.current.size === 0 &&
      rowsRef.current.every((row) => !row.isNew && !extraRowDirty(row, detail));
    if (clean) {
      setRows(detail.extra_items.map(extraItemToRow));
      setRemoved(new Set());
    }
  }, [detail]);

  useEffect(() => {
    api.itemAvailability(detail.slug).then(setPlaces, () => setPlaces([]));
  }, [detail]);

  function patchRow(rowId: string, patch: Partial<ExtraRow>) {
    setRows((prev) => prev.map((row) => (row.rowId === rowId ? { ...row, ...patch } : row)));
  }

  function removeRow(row: ExtraRow) {
    setRows((prev) => prev.filter((r) => r.rowId !== row.rowId));
    const id = row.id;
    if (!row.isNew && id !== null) setRemoved((prev) => new Set(prev).add(id));
  }

  function addRow() {
    setRows((prev) => [...prev, blankExtraRow(`new-${nextTempId.current++}`)]);
  }

  function recalculateAll() {
    setRows((prev) =>
      prev.map((row) => {
        const [price, price_eur] = recalculateMissing(
          String(row.price),
          row.price_eur === null ? "" : String(row.price_eur),
          rate,
        );
        return {
          ...row,
          price: Number(price),
          price_eur: price_eur === "" ? null : Number(price_eur),
        };
      }),
    );
  }

  const pendingExtraCount =
    removed.size + rows.filter((row) => row.isNew || extraRowDirty(row, detail)).length;

  function allExtraChecks(): Array<() => FieldErrorValue | null> {
    return rows.flatMap((row) => Object.values(extraRowChecks(row, detail.local_currency)));
  }

  useSectionSaver(registry, "extra", "extra", {
    pendingCount: pendingExtraCount,
    touchesPrice: rows.some((row) => extraRowTouchesPrice(row, detail)),
    validate: () => validation.validateAll(allExtraChecks()),
    focusFirstInvalid: () => {
      for (const row of rows) {
        for (const [field, check] of Object.entries(extraRowChecks(row, detail.local_currency))) {
          if (check()) {
            fieldRefs.current[`${field}-${row.rowId}`]?.focus();
            return;
          }
        }
      }
    },
    flush: async () => {
      const outcomes: SaveOutcome[] = [];
      const stillRemoved = new Set<number>();
      for (const id of removed) {
        try {
          await api.deleteExtraItem(slug, id);
          outcomes.push({ change: String(id), section: "extra", error: null });
        } catch (err) {
          stillRemoved.add(id);
          const message = saveFailureMessage(err, [], detail, t);
          outcomes.push({ change: String(id), section: "extra", error: message });
        }
      }

      const results = new Map<string, string | null>();
      for (const row of rowsRef.current.filter((row) => !row.isNew && extraRowDirty(row, detail))) {
        if (row.id === null) continue;
        try {
          await api.updateExtraItem(slug, row.id, extraRowInput(row));
          results.set(row.rowId, null);
          outcomes.push({ change: row.name, section: "extra", error: null });
        } catch (err) {
          const fieldErrors = apiErrors(err).map((e) => ({
            ...e,
            field: `${e.field}-${row.rowId}`,
          }));
          validation.applyApiErrors(fieldErrors);
          const message = saveFailureMessage(err, fieldErrors, detail, t);
          results.set(row.rowId, message);
          outcomes.push({ change: row.name, section: "extra", error: message });
        }
      }
      for (const row of rowsRef.current.filter((row) => row.isNew)) {
        try {
          await api.addExtraItem(slug, extraRowInput(row));
          results.set(row.rowId, null);
          outcomes.push({ change: row.name, section: "extra", error: null });
        } catch (err) {
          const fieldErrors = apiErrors(err).map((e) => ({
            ...e,
            field: `${e.field}-${row.rowId}`,
          }));
          validation.applyApiErrors(fieldErrors);
          const message = saveFailureMessage(err, fieldErrors, detail, t);
          results.set(row.rowId, message);
          outcomes.push({ change: row.name, section: "extra", error: message });
        }
      }

      setRemoved(stillRemoved);
      setRows((prev) =>
        prev.map((row) => {
          const result = results.get(row.rowId);
          if (result === undefined) return row;
          return result === null
            ? { ...row, isNew: false, error: null }
            : { ...row, error: result };
        }),
      );
      return outcomes;
    },
  });

  return (
    <section className="rail-card">
      <h2>{t("setup.extras.title")}</h2>
      {pricingWarning && <p className="login-error">{t("setup.pricingWarning")}</p>}
      <table className="sheet-table">
        <thead>
          <tr>
            <th>{t("setup.extras.name")}</th>
            <th>{t("setup.extras.category")}</th>
            <th className="col-num">
              {t("setup.extras.price", { currency: detail.local_currency })}
            </th>
            {eur && <th className="col-num">{t("setup.extras.priceEur")}</th>}
            <th className="col-num">{t("setup.extras.maxQty")}</th>
            <th className="col-num">{t("setup.extras.capacity")}</th>
            <th className="col-actions" />
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const checks = extraRowChecks(row, detail.local_currency);
            function fieldProps(
              field: string,
              value: string,
              onValue: (value: string) => Partial<ExtraRow>,
            ) {
              const check = checks[field];
              const scopedKey = `${field}-${row.rowId}`;
              return {
                ref: (el: HTMLInputElement | null) => {
                  fieldRefs.current[scopedKey] = el;
                },
                value,
                onChange: (event: ChangeEvent<HTMLInputElement>) => {
                  patchRow(row.rowId, onValue(event.target.value));
                  if (check) validation.clearIfValid(scopedKey, check);
                },
                onBlur: () => {
                  if (check) validation.touch(scopedKey, check);
                },
                ...invalidProps(scopedKey, validation.errors[scopedKey]),
              };
            }
            return (
              <Fragment key={row.rowId}>
                <tr>
                  <td>
                    <input
                      className="cell-input"
                      {...fieldProps("name", row.name, (value) => ({ name: value }))}
                    />
                    <FieldError
                      field={`name-${row.rowId}`}
                      error={validation.errors[`name-${row.rowId}`]}
                    />
                  </td>
                  <td>
                    <select
                      value={row.category}
                      onChange={(event) => {
                        const category = event.target.value as ExtraCategory;
                        const action = isActionCategory(category);
                        patchRow(row.rowId, {
                          category,
                          max_qty: action ? 1 : row.max_qty,
                          schedule_when: action ? row.schedule_when : null,
                          schedule_where: action ? row.schedule_where : null,
                        });
                      }}
                    >
                      {EXTRA_CATEGORIES.map((category) => (
                        <option key={category} value={category}>
                          {t(`setup.extras.categories.${category}`)}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="col-num">
                    <input
                      className="cell-input"
                      type="text"
                      inputMode="numeric"
                      {...fieldProps("price", String(row.price), (value) => ({
                        price: _int(value) ?? 0,
                      }))}
                    />
                    <FieldError
                      field={`price-${row.rowId}`}
                      error={validation.errors[`price-${row.rowId}`]}
                    />
                  </td>
                  {eur && (
                    <td className="col-num">
                      <input
                        className="cell-input"
                        type="text"
                        inputMode="numeric"
                        {...fieldProps(
                          "price_eur",
                          row.price_eur === null ? "" : String(row.price_eur),
                          (value) => ({
                            price_eur: value === "" ? null : _int(value),
                          }),
                        )}
                      />
                      <FieldError
                        field={`price_eur-${row.rowId}`}
                        error={validation.errors[`price_eur-${row.rowId}`]}
                      />
                    </td>
                  )}
                  <td className="col-num">
                    {!isActionCategory(row.category) && (
                      <>
                        <input
                          className="cell-input"
                          type="text"
                          inputMode="numeric"
                          {...fieldProps("max_qty", String(row.max_qty), (value) => ({
                            max_qty: _int(value) ?? 1,
                          }))}
                        />
                        <FieldError
                          field={`max_qty-${row.rowId}`}
                          error={validation.errors[`max_qty-${row.rowId}`]}
                        />
                      </>
                    )}
                  </td>
                  <td className="col-num">
                    <input
                      className="cell-input"
                      type="text"
                      inputMode="numeric"
                      {...fieldProps(
                        "capacity",
                        row.capacity === null ? "" : String(row.capacity),
                        (value) => ({
                          capacity: value === "" ? null : _int(value),
                        }),
                      )}
                    />
                    <FieldError
                      field={`capacity-${row.rowId}`}
                      error={validation.errors[`capacity-${row.rowId}`]}
                    />
                    {places.some((place) => place.id === row.id) && (
                      <span className="muted">
                        {t("setup.extras.taken", {
                          taken: places.find((place) => place.id === row.id)?.taken,
                        })}
                      </span>
                    )}
                  </td>
                  <td className="col-actions">
                    <button
                      type="button"
                      className="row-action"
                      title={t("actions.delete")}
                      onClick={() => removeRow(row)}
                    >
                      <IconX size={16} stroke={1.5} />
                    </button>
                  </td>
                </tr>
                <ExtraItemSubrow
                  row={row}
                  colSpan={eur ? 7 : 6}
                  fieldProps={fieldProps}
                  errors={validation.errors}
                  onPatch={(patch) => patchRow(row.rowId, patch)}
                />
              </Fragment>
            );
          })}
        </tbody>
      </table>
      <button type="button" className="link-button" onClick={addRow}>
        + {t("setup.extras.add")}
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
    </section>
  );
}
