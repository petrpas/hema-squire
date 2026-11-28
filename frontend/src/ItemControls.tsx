import { useTranslation } from "react-i18next";

import type { ExtraItem } from "./api";
import { FIELD_CONSTRAINTS } from "./constraints";
import { parseInteger } from "./numeric";

/** The quantity and option controls a selected purchasable row reveals. */
export default function ItemControls({
  item,
  qty,
  maxQty = item.max_qty,
  optionValue,
  onQty,
  onOption,
}: {
  item: ExtraItem;
  qty: number;
  maxQty?: number;
  optionValue: string;
  onQty: (qty: number) => void;
  onOption: (value: string) => void;
}) {
  const { t } = useTranslation();
  // an item with neither a quantity nor an option has nothing to reveal, and
  // an empty block would still grow the row by its margin when ticked
  if (item.max_qty <= 1 && !item.option_label) return null;
  return (
    <span className="checklist-controls">
      {item.max_qty > 1 && (
        <span className="checklist-control">
          {t("form.quantity")}
          <input
            type="text"
            inputMode="numeric"
            value={qty}
            onChange={(event) => {
              const result = parseInteger(event.target.value);
              if (result.ok) onQty(Math.max(1, Math.min(maxQty, result.value)));
            }}
          />
        </span>
      )}
      {item.option_label && (
        <span className="checklist-control">
          {item.option_label}
          {item.option_choices.length > 0 ? (
            <select value={optionValue} onChange={(event) => onOption(event.target.value)}>
              <option value="">{t("form.chooseOption")}</option>
              {item.option_choices.map((choice) => (
                <option key={choice} value={choice}>
                  {choice}
                </option>
              ))}
            </select>
          ) : (
            <input
              value={optionValue}
              maxLength={FIELD_CONSTRAINTS["ExtraSelectionIn.option_value"]?.maxLength}
              onChange={(event) => onOption(event.target.value)}
            />
          )}
        </span>
      )}
    </span>
  );
}
