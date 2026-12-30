import { useState } from "react";
import { useTranslation } from "react-i18next";

import { type FloorSetup, type Pin, planApi } from "../floorApi";
import { PoolCountSelect } from "./PoolCountSelect";

/** The tab a gate stands on: the draw's is the pools' own. */
function gateTab(gate: string): string {
  const name = gate.split(":")[0] ?? "";
  return name === "draw" ? "pools" : name;
}

/** "Pevná omezení plánovače" in a variant's context box (spec floor-plan,
 *  The variant's context box; design move-pins-to-skeleton D5). With a
 *  schedule, a pool count is fixed in Kostra, so the box lists only what
 *  gates fixed, and is not drawn without any. Without a schedule there is
 *  no Kostra: a row per discipline with its pool count, stored at once
 *  (D3), then what gates fixed. A gate's constraint goes only by reopening
 *  its gate. */
export function PinsSection({
  slug,
  pins,
  counts,
  setup,
  onChanged,
}: {
  slug: string;
  pins: Pin[];
  /** the pool counts the planner considers, by discipline */
  counts: Record<string, number[]>;
  setup: FloorSetup;
  onChanged: () => void;
}) {
  const { t } = useTranslation();
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const schedule = setup.scope.plan_schedule;
  const names = new Map(setup.disciplines.map((d) => [String(d.id), d.name]));
  const gated = pins.filter((pin) => pin.gate !== null);
  const byHand = pins.filter((pin) => pin.gate === null && pin.kind === "k");

  if (schedule && gated.length === 0) return null;

  function describe(pin: Pin): string {
    const name = names.get(pin.target) ?? pin.target;
    if (pin.kind === "k") return t("floor.plan.pins.k", { name, k: String(pin.value.k) });
    if (pin.kind === "pools") {
      return t("floor.plan.pins.k", { name, k: String(pin.value.pools) });
    }
    if (pin.kind === "n") return t("floor.plan.pins.n", { name, n: String(pin.value.n) });
    return t("floor.plan.pins.place", { activity: pin.target, start: String(pin.value.start) });
  }

  async function setK(discipline: number, k: number | null) {
    setBusy(true);
    setFailed(false);
    try {
      const old = byHand.find((pin) => pin.target === String(discipline));
      if (old !== undefined) await planApi.unpin(slug, old.id);
      if (k !== null)
        await planApi.pin(slug, { kind: "k", target: String(discipline), value: { k } });
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
      onChanged();
    }
  }

  return (
    <section className="rail-card">
      <h2>{t("floor.plan.pins.title")}</h2>
      {!schedule && (
        <table className="sheet-table floor-pool-counts">
          <tbody>
            {setup.disciplines.map((d) => {
              const pinned = byHand.find((pin) => pin.target === String(d.id))?.value.k;
              return (
                <tr key={d.id}>
                  <th scope="row">{d.name}</th>
                  <td>
                    <PoolCountSelect
                      name={d.name}
                      value={typeof pinned === "number" ? pinned : null}
                      counts={counts[String(d.id)]}
                      disabled={busy}
                      onChange={(k) => void setK(d.id, k)}
                    />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
      {gated.length > 0 && (
        <ul className="floor-pins">
          {gated.map((pin) => (
            <li key={pin.id}>
              {describe(pin)}{" "}
              <span className="muted">
                {t("floor.plan.pins.gate", {
                  gate: t(`floor.tabs.${gateTab(pin.gate ?? "")}`),
                })}
              </span>
            </li>
          ))}
        </ul>
      )}
      {failed && (
        <p className="save-bar-error" role="alert">
          {t("floor.plan.failed")}
        </p>
      )}
    </section>
  );
}
