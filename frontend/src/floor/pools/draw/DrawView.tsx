import { useMemo } from "react";
import { useTranslation } from "react-i18next";

import { poolsApi } from "../../floorApi";
import type { ViewProps } from "../viewProps";
import { DrawGrid } from "./DrawGrid";
import { assignMarks, markedCategory } from "./marks";
import { isPlaced } from "./places";
import { useAct } from "./useAct";
import type { DrawChoices, Picked } from "./useDrawChoices";

/** Before the draw is announced: its pools in their places, and swaps, picked
 *  two at a time on the tiles or the pools' heads (spec floor-draw). The score
 *  and the switches are the tab's operations (DrawPanel). */
export function DrawView({
  slug,
  discipline,
  view,
  name,
  pistes,
  schedule,
  choices,
  onChanged,
}: ViewProps & { choices: DrawChoices }) {
  const { t } = useTranslation();
  const { refusal, clear, act } = useAct(onChanged);
  const { swaps, picked, setPicked } = choices;
  const category = markedCategory(choices.highlight);
  const draw = view.draw;

  const highlight = useMemo(() => {
    if (draw === null || category === null) return null;
    const members = draw.pools.flatMap((pool) => pool.members);
    return { category, marks: assignMarks(members, category).marks };
  }, [draw, category]);

  const poolOf = (key: string) =>
    draw?.pools.find((pool) => pool.members.some((member) => member.key === key))?.number;

  function pick(next: Picked) {
    clear();
    if (picked?.kind === "fencer" && next.kind === "fencer") {
      if (picked.key === next.key) return setPicked(null);
      // a swap within a pool changes nothing, so the choice moves there
      if (poolOf(picked.key) === poolOf(next.key)) return setPicked(next);
      setPicked(null);
      void act(() => poolsApi.swap(slug, discipline, picked.key, next.key));
      return;
    }
    if (picked?.kind === "pool" && next.kind === "pool") {
      setPicked(null);
      if (picked.number === next.number) return;
      void act(() => poolsApi.swapPools(slug, discipline, picked.number, next.number));
      return;
    }
    setPicked(next);
  }

  return (
    <section className="rail-card">
      <h2>{t("floor.pools.drawTitle")}</h2>
      {refusal !== null && (
        <p className="floor-missing" role="alert">
          {refusal}
        </p>
      )}
      {draw === null ? (
        <p className="muted">{t("floor.pools.notDrawn")}</p>
      ) : (
        <DrawGrid
          pools={draw.pools}
          pistes={pistes}
          context={{
            name,
            highlight,
            compact: choices.highlight === "none",
            swaps,
            placed: isPlaced(schedule, draw.pools),
            picked,
            onPick: pick,
          }}
        />
      )}
    </section>
  );
}
