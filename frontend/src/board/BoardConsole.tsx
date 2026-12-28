import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";

import AccountMenu from "../AccountMenu";
import { type Account, api, type TournamentDetail } from "../api";
import { DisciplineStrip } from "../console/DisciplineStrip";
import { IconRail } from "../console/IconRail";
import { useAuth } from "../RequireAuth";
import * as routes from "../routes";
import type { Board } from "./boardApi";
import PeopleTab from "./PeopleTab";
import SourcesTab from "./SourcesTab";
import StandingTab from "./StandingTab";
import { BOARD_TABS, type BoardTab, STEP_TABS, TAB_ICONS } from "./tabs";

/** Board, the results console: the office console's bar across the top, the
 *  tabs as a rail of icons on the left, and each tab's work with its
 *  operations panel beside it (spec board-console). A thin orchestrator; each
 *  tab is its own file and draws its own frame. */
export default function BoardConsole({
  tournament,
  board,
  tab,
  discipline,
  onChanged,
}: {
  tournament: TournamentDetail;
  board: Board;
  tab: BoardTab;
  /** A step tab's discipline, by slug, from the address. */
  discipline?: string;
  /** Something was saved; the board is read again. */
  onChanged: () => void;
}) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { onLogout } = useAuth();
  const [account, setAccount] = useState<Account | null>(null);
  // the discipline last chosen on a step tab, carried to the next one opened
  // from the rail; for the session only (spec board-console)
  const [kept, setKept] = useState<string | null>(null);

  useEffect(() => {
    api.account().then(setAccount, () => setAccount(null));
  }, []);

  const slug = tournament.slug;
  const named = board.disciplines.find((d) => d.slug === discipline);
  const current =
    named ?? board.disciplines.find((d) => d.slug === kept) ?? board.disciplines[0] ?? null;

  useEffect(() => {
    if (STEP_TABS.has(tab) && named !== undefined) setKept(named.slug);
  }, [tab, named]);

  function select(next: BoardTab) {
    if (next === tab) return;
    navigate(routes.boardPath(slug, next, STEP_TABS.has(next) ? current?.slug : undefined));
  }

  const strip =
    current === null ? null : (
      <DisciplineStrip
        disciplines={board.disciplines}
        current={current.slug}
        pathFor={(target) => routes.boardPath(slug, tab, target)}
        label={t("board.disciplines")}
      />
    );

  return (
    <div className="app">
      <header className="topbar">
        <Link className="logo-button" to={routes.home()} title={t("app.title")}>
          <span className="logo">{t("app.title")}</span>
        </Link>
        <nav className="stage-control">
          <Link to={routes.consolePath(slug)}>{t("stage.pre")}</Link>
          <button type="button" disabled>
            {t("stage.in")}
          </button>
          <button type="button" className="active" aria-current="page">
            {t("stage.post")}
          </button>
        </nav>
        <div className="tournament-info">
          <div className="tournament-name">{tournament.display_name}</div>
          <div className="tournament-date">
            {new Date(tournament.date).toLocaleDateString("cs")}
          </div>
        </div>
        <AccountMenu account={account} onLogout={onLogout} />
      </header>

      <div className="icon-console-body">
        <IconRail
          tabs={BOARD_TABS}
          tab={tab}
          icons={TAB_ICONS}
          names={(id) => t(`board.tabs.${id}`)}
          label={t("board.tabs.label")}
          idPrefix="board"
          onSelect={select}
        />
        <div
          className="workspace icon-workspace"
          role="tabpanel"
          id={`board-tabpanel-${tab}`}
          aria-labelledby={`board-tab-${tab}`}
        >
          {tab === "people" ? (
            <PeopleTab slug={slug} board={board} onChanged={onChanged} />
          ) : current === null ? null : tab === "sources" ? (
            <SourcesTab slug={slug} discipline={current} head={strip} onChanged={onChanged} />
          ) : (
            <StandingTab
              slug={slug}
              discipline={current}
              anyPlaced={board.disciplines.some((d) => d.placed.length > 0)}
              head={strip}
              onChanged={onChanged}
            />
          )}
        </div>
      </div>
    </div>
  );
}
