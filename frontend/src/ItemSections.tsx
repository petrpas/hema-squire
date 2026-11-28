import { Fragment } from "react";
import { useTranslation } from "react-i18next";

import type { ExtraItem, ItemAvailability, TournamentDetail } from "./api";
import ChecklistRow from "./ChecklistRow";
import { groupGoods, isAction } from "./extraItems";
import ItemControls from "./ItemControls";
import { formatMoneyWithEur } from "./money";
import ScheduleLines from "./ScheduleLines";

/** The items a registration takes, as the registration form offers them: the
 *  optional programme, then a section per kind of goods, each item with its
 *  price, schedule, places and — once taken — its quantity and option.
 *
 *  One component for the form and the console's hand entries, so an item
 *  entered by the organizer is offered exactly as a fencer is offered it
 *  (design add-hand-entered-teams D7). The quantities and answers are the
 *  caller's, who submits them. */
export default function ItemSections({
  items,
  places,
  qty,
  option,
  onQty,
  onOption,
  held = {},
  money,
  overrun = false,
}: {
  items: ExtraItem[];
  places: ItemAvailability[];
  qty: Record<number, number>;
  option: Record<number, string>;
  onQty: (id: number, qty: number) => void;
  onOption: (id: number, value: string) => void;
  /** What the registration being amended already holds, by item: room the
   *  form has for itself, as a held seat is. */
  held?: Record<number, number>;
  money: Pick<TournamentDetail, "local_currency" | "eur_payments_enabled">;
  /** The organizer's own entry: a full item is stated and never closed, and a
   *  quantity is bounded by the item's maximum alone (spec item-capacity, The
   *  organizer's own entry is not refused). */
  overrun?: boolean;
}) {
  const { t } = useTranslation();
  // sections follow the item categories, so membership is data: the actions
  // gather into the one optional programme, the goods head a section each
  const programme = items.filter(isAction);
  const goods = groupGoods(items);

  function row(item: ExtraItem) {
    const taken = qty[item.id] ?? 0;
    const itemPlaces = places.find((place) => place.id === item.id);
    // what this registration holds counts as taken, and amending keeps it, so
    // it is room for this form as `freePlaces` has it for a discipline
    const free = itemPlaces ? itemPlaces.free + (held[item.id] ?? 0) : null;
    const soldOut = free !== null && free <= 0;
    return (
      <ChecklistRow
        key={item.id}
        name={item.name}
        price={formatMoneyWithEur(item.price, item.price_eur, money)}
        checked={taken > 0}
        onToggle={() => onQty(item.id, taken > 0 ? 0 : 1)}
        disabled={!overrun && soldOut && taken === 0}
      >
        <ScheduleLines when={item.schedule_when} where={item.schedule_where} remark={item.remark} />
        {itemPlaces &&
          (soldOut ? (
            <span>{t("form.soldOut")}</span>
          ) : (
            <span>{t("form.freePlaces", { free, capacity: itemPlaces.capacity })}</span>
          ))}
        {taken > 0 && (
          <ItemControls
            item={item}
            qty={taken}
            maxQty={overrun || free === null ? item.max_qty : Math.min(item.max_qty, free)}
            optionValue={option[item.id] ?? ""}
            onQty={(next) => onQty(item.id, next)}
            onOption={(value) => onOption(item.id, value)}
          />
        )}
      </ChecklistRow>
    );
  }

  return (
    <>
      {programme.length > 0 && (
        <>
          <h3 className="register-section">{t("form.sections.programme")}</h3>
          <div className="checklist">{programme.map(row)}</div>
        </>
      )}
      {goods.map((group) => (
        <Fragment key={group.category}>
          <h3 className="register-section">{t(`form.sections.goods.${group.category}`)}</h3>
          <div className="checklist">{group.items.map(row)}</div>
        </Fragment>
      ))}
    </>
  );
}

/** An item taken whose option is declared and left unanswered, if any: the
 *  registration is refused for it, so a submit stops on it first. */
export function unansweredItem(
  items: ExtraItem[],
  qty: Record<number, number>,
  option: Record<number, string>,
): ExtraItem | undefined {
  return items
    .filter((item) => (qty[item.id] ?? 0) > 0 && item.option_label)
    .find((item) => (option[item.id] ?? "").trim() === "");
}

/** The taken items as the server takes them: id, quantity, and the answer
 *  where one was given. */
export function extrasPayload(qty: Record<number, number>, option: Record<number, string>) {
  return Object.entries(qty)
    .filter(([, taken]) => taken > 0)
    .map(([id, taken]) => {
      const value = (option[Number(id)] ?? "").trim();
      return {
        extra_item_id: Number(id),
        qty: taken,
        ...(value === "" ? {} : { option_value: value }),
      };
    });
}
