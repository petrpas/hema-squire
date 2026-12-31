import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useLocation, useOutletContext } from "react-router-dom";

import { ApiError } from "../../api";
import type { FencerOutletContext } from "../../FencerHome";
import { SendPhoto } from "./SendPhoto";
import { type SheetPool, sheetApi } from "./sheetApi";

type State =
  | { kind: "loading" }
  | { kind: "ready"; pool: SheetPool }
  /** The draw was reopened since the print, or the code is not a sheet's. */
  | { kind: "invalid" }
  | { kind: "failed" };

/** What the code on a pool sheet opens: the volunteer sends a photo of the
 *  sheet and is done (spec floor-sheet-photo). No account is needed, and no
 *  fencer or score is shown. */
export default function SheetPage() {
  const key = useLocation().hash.slice(1);
  // another sheet's code opened in the same tab starts from the beginning
  return <Sheet key={key} sheetKey={key} />;
}

function Sheet({ sheetKey }: { sheetKey: string }) {
  const { t } = useTranslation();
  const { speak } = useOutletContext<FencerOutletContext>();
  const [state, setState] = useState<State>({ kind: "loading" });

  const load = useCallback(() => {
    if (sheetKey === "") {
      setState({ kind: "invalid" });
      return;
    }
    setState({ kind: "loading" });
    sheetApi.pool(sheetKey).then(
      (pool) => setState({ kind: "ready", pool }),
      (error) =>
        setState({
          kind: error instanceof ApiError && error.status === 410 ? "invalid" : "failed",
        }),
    );
  }, [sheetKey]);
  useEffect(load, [load]);

  // the one public page that is not in English to a visitor without an account
  // (spec localization, A visitor without an account reads English); kept where
  // the sheet turns out invalid while the page is open
  const language = state.kind === "ready" ? state.pool.language : null;
  useEffect(() => {
    if (language !== null) speak(language);
  }, [language, speak]);
  useEffect(() => () => speak(null), [speak]);

  if (state.kind === "loading") return <p>{t("common.loading")}</p>;
  if (state.kind !== "ready") {
    return (
      <div className="workspace">
        <section className="rail-card dashed sheet-photo">
          <p>{t(`floor.sheet.${state.kind}`)}</p>
          {state.kind === "failed" && (
            <button type="button" className="secondary" onClick={load}>
              {t("floor.sheet.retry")}
            </button>
          )}
        </section>
      </div>
    );
  }

  const { pool } = state;
  return (
    <div className="workspace">
      <section className="rail-card sheet-photo">
        <p className="muted">{pool.tournament}</p>
        <h2>
          {pool.discipline} · {t("floor.pools.pool", { number: pool.pool })}
        </h2>
        {pool.closed ? (
          <p>{t("floor.sheet.closed")}</p>
        ) : (
          <SendPhoto
            sheetKey={sheetKey}
            pool={pool}
            onClosed={() => setState({ kind: "ready", pool: { ...pool, closed: true } })}
            onInvalid={() => setState({ kind: "invalid" })}
          />
        )}
      </section>
    </div>
  );
}
