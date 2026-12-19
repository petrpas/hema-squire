import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, useNavigate, useParams } from "react-router-dom";

import { ApiError, api, type TournamentDetail } from "../api";
import NotFound from "../NotFound";
import OrganizerTermsDialog from "../OrganizerTermsDialog";
import * as routes from "../routes";
import BoardConsole from "./BoardConsole";
import { type Board, boardApi } from "./boardApi";
import { DEFAULT_TAB, isBoardTab } from "./tabs";

type Loaded = { tournament: TournamentDetail; board: Board };

/** What a failed load ends at: the terms dialog, the not-found screen for an
 *  address with no Board behind it (unknown tournament, an event, a refusal),
 *  and a plain failure otherwise. */
function failure(error: unknown): "terms" | "missing" | "failed" {
  if (!(error instanceof ApiError)) return "failed";
  if (error.detail === "organizer_terms_due") return "terms";
  return error.status === 404 || error.status === 403 ? "missing" : "failed";
}

/** Resolves Board from its address alone, as `ConsoleRoute` does the office
 *  console: the same gate, the same terms dialog, and a discipline-less event
 *  ending at the not-found screen (spec board-console). */
export default function BoardRoute() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { slug = "", tab, discipline } = useParams();
  const [loaded, setLoaded] = useState<Loaded | null | "missing" | "failed" | "terms">(null);

  const load = useCallback(() => {
    Promise.all([api.consoleTournament(slug), boardApi.board(slug)]).then(
      ([tournament, board]) => setLoaded({ tournament, board }),
      (error) => setLoaded(failure(error)),
    );
  }, [slug]);

  useEffect(load, [load]);

  if (loaded === "missing") return <NotFound />;
  if (loaded === "failed") return <p className="board-message muted">{t("board.loadFailed")}</p>;
  if (loaded === "terms") {
    return <OrganizerTermsDialog onAccepted={load} onLeave={() => navigate(routes.picker())} />;
  }
  if (loaded === null) return <p>{t("common.loading")}</p>;

  // no tab, or one that does not exist, lands on the default one (spec board-console)
  if (!isBoardTab(tab)) return <Navigate to={routes.boardPath(slug, DEFAULT_TAB)} replace />;

  return (
    <BoardConsole
      tournament={loaded.tournament}
      board={loaded.board}
      tab={tab}
      discipline={discipline}
      onChanged={load}
    />
  );
}
