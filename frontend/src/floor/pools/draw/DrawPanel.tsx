import { useState } from "react";
import { useTranslation } from "react-i18next";

import Modal from "../../../Modal";
import { type PoolsView, poolsApi } from "../../floorApi";
import type { ViewProps } from "../viewProps";
import { assignMarks, type Highlighting, markedCategory } from "./marks";
import { isPlaced } from "./places";
import { ScoreTable } from "./ScoreTable";
import { useAct } from "./useAct";
import type { DrawChoices } from "./useDrawChoices";

type PanelProps = ViewProps & {
  choices: DrawChoices;
  /** Whether teams fence, so the team can be highlighted. */
  teams: boolean;
};

/** The draw's operations, in the panel: draw; once drawn its score, what is
 *  highlighted, turning swaps on and taking them back, redrawing, and
 *  "Vyhlásit los" (spec floor-console). */
export function DrawPanel(props: PanelProps) {
  const { slug, discipline, view, choices, onChanged } = props;
  const { t } = useTranslation();
  const [confirming, setConfirming] = useState(false);
  const { refusal, act } = useAct(onChanged);
  const draw = view.draw;

  function run(action: (slug: string, discipline: number) => Promise<unknown>) {
    setConfirming(false);
    choices.setPicked(null);
    void act(() => action(slug, discipline));
  }

  return (
    <section className="rail-card floor-draw-panel">
      <h2>{t("floor.pools.drawTitle")}</h2>
      {draw === null ? (
        <button type="button" className="btn-primary" onClick={() => run(poolsApi.draw)}>
          {t("floor.pools.draw")}
        </button>
      ) : (
        <>
          <DrawSwitches {...props} draw={draw} />
          <div className="floor-row-actions">
            {draw.altered && (
              <button type="button" className="secondary" onClick={() => run(poolsApi.reset)}>
                {t("floor.pools.reset")}
              </button>
            )}
            <button
              type="button"
              className="secondary"
              onClick={() => (draw.altered ? setConfirming(true) : run(poolsApi.draw))}
            >
              {t("floor.pools.redraw")}
            </button>
            <button type="button" className="btn-primary" onClick={() => run(poolsApi.announce)}>
              {t("floor.pools.announce")}
            </button>
          </div>
        </>
      )}
      {refusal !== null && (
        <p className="floor-missing" role="alert">
          {refusal}
        </p>
      )}
      {confirming && (
        <Modal onClose={() => setConfirming(false)}>
          <div className="modal">
            <h2>{t("floor.pools.redraw")}</h2>
            <p>{t("floor.pools.redrawLoses")}</p>
            <div className="modal-actions">
              <button type="button" className="secondary" onClick={() => setConfirming(false)}>
                {t("common.cancel")}
              </button>
              <button type="button" className="btn-primary" onClick={() => run(poolsApi.draw)}>
                {t("floor.pools.redraw")}
              </button>
            </div>
          </div>
        </Modal>
      )}
    </section>
  );
}

function DrawSwitches({
  draw,
  schedule,
  teams,
  choices,
}: PanelProps & { draw: NonNullable<PoolsView["draw"]> }) {
  const { t } = useTranslation();
  const placed = isPlaced(schedule, draw.pools);
  const { highlight, swaps } = choices;
  const category = markedCategory(highlight);
  const unmarked =
    category === null
      ? 0
      : assignMarks(
          draw.pools.flatMap((pool) => pool.members),
          category,
        ).unmarked;
  const offered: Highlighting[] = [
    "none",
    "detail",
    "club",
    "nationality",
    ...(teams ? (["team"] as const) : []),
  ];

  return (
    <>
      <ScoreTable
        score={draw.score}
        drawn={draw.altered ? draw.drawn_score : null}
        waves={placed}
      />
      <fieldset className="floor-ticks">
        <legend>{t("floor.pools.highlight.title")}</legend>
        {offered.map((choice) => (
          <label key={choice}>
            <input
              type="radio"
              name="floor-draw-highlight"
              checked={highlight === choice}
              onChange={() => choices.setHighlight(choice)}
            />
            {t(`floor.pools.highlight.${choice}`)}
          </label>
        ))}
      </fieldset>
      {unmarked > 0 && (
        <p className="rail-hint">{t("floor.pools.highlight.unmarked", { count: unmarked })}</p>
      )}
      <div className="floor-ticks">
        <label>
          <input
            type="checkbox"
            checked={swaps}
            onChange={(event) => choices.setSwaps(event.target.checked)}
          />
          {t("floor.pools.allowSwaps")}
        </label>
      </div>
      {swaps && (
        <p className="rail-hint">
          {t(placed ? "floor.pools.swapHint" : "floor.pools.swapHintFencers")}
        </p>
      )}
    </>
  );
}
