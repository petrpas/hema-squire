import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import Modal from "../../Modal";
import * as routes from "../../routes";
import { type BracketMatch, type BracketView, bracketApi, type FloorDiscipline } from "../floorApi";
import { openPdf } from "../pdf";
import { BracketProgress } from "./BracketProgress";
import { refusalText } from "./refusal";

/** The bracket's operations: "Potvrdit postup" with its confirmation, then what
 *  is recorded and missing, printing and reopening. It is one through both, so
 *  a refusal stays said when the bracket under it turns out to be confirmed
 *  (spec floor-bracket, Confirming the advancement is a gate). */
export function BracketGate({
  slug,
  discipline,
  view,
  name,
  onOpen,
  onChanged,
}: {
  slug: string;
  discipline: FloorDiscipline;
  view: BracketView;
  name: (key: string) => string;
  onOpen: (match: BracketMatch) => void;
  onChanged: () => void;
}) {
  const { t } = useTranslation();
  const [confirming, setConfirming] = useState(false);
  const [refusal, setRefusal] = useState<string | null>(null);
  const { proposal, bracket } = view;

  async function act(action: () => Promise<void>) {
    setRefusal(null);
    try {
      await action();
    } catch (error) {
      setRefusal(refusalText(t, error, bracket));
    }
    onChanged();
  }

  const refused = refusal !== null && (
    <p className="floor-missing" role="alert">
      {refusal}
    </p>
  );
  if (bracket === null) {
    if (proposal === null) {
      return (
        <p className="rail-hint">
          {t(view.pools_closed ? "floor.bracket.none" : "floor.ops.idle.poolsOpen")}
        </p>
      );
    }
    const advancing = (
      <p>
        {t("floor.bracket.advancing", { count: proposal.advancing })}{" "}
        {t("floor.bracket.places", { count: proposal.size })}
      </p>
    );
    const unplaced = proposal.unplaced ?? [];
    return (
      <section className="rail-card floor-ranking-gate">
        <h2>{t("floor.ranking.advance")}</h2>
        {advancing}
        <button type="button" className="btn-primary" onClick={() => setConfirming(true)}>
          {t("floor.bracket.confirm")}
        </button>
        {refused}
        {confirming && (
          <Modal onClose={() => setConfirming(false)}>
            <div className="modal">
              <h2>{t("floor.bracket.confirm")}</h2>
              {advancing}
              {unplaced.length > 0 && (
                <p>{t("floor.bracket.unplaced", { names: unplaced.map(name).join(", ") })}</p>
              )}
              <div className="modal-actions">
                <button type="button" className="secondary" onClick={() => setConfirming(false)}>
                  {t("common.cancel")}
                </button>
                <button
                  type="button"
                  className="btn-primary"
                  onClick={() => {
                    setConfirming(false);
                    void act(() => bracketApi.confirm(slug, discipline.id));
                  }}
                >
                  {t("floor.bracket.confirm")}
                </button>
              </div>
            </div>
          </Modal>
        )}
      </section>
    );
  }
  return (
    <section className="rail-card floor-ranking-gate">
      <h2>{t(`floor.bracket.state.${view.state}`)}</h2>
      {view.state === "closed" && (
        <p>
          {t("floor.bracket.closed")}{" "}
          <Link to={routes.floorPath(slug, "results", discipline.slug)}>
            {t("floor.tabs.results")}
          </Link>
        </p>
      )}
      <BracketProgress shape={bracket} onOpen={onOpen} />
      <div className="floor-row-actions">
        <button
          type="button"
          className="secondary"
          onClick={() => void openPdf(bracketApi.sheetUrl(slug, discipline.id))}
        >
          {t("floor.bracket.print")}
        </button>
        {view.state === "seeded" && (
          <button
            type="button"
            className="secondary"
            onClick={() => void act(() => bracketApi.reopen(slug, discipline.id))}
          >
            {t("floor.bracket.reopen")}
          </button>
        )}
      </div>
      {refused}
    </section>
  );
}
