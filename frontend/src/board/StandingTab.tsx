import {
  IconArrowDown,
  IconArrowUp,
  IconCornerDownRight,
  IconEqual,
  IconTrash,
} from "@tabler/icons-react";
import { type ReactNode, useState } from "react";
import { useTranslation } from "react-i18next";

import { TabLayout } from "../console/TabLayout";
import AddFencerCard from "./AddFencerCard";
import { type BoardEntry, boardApi, type DisciplineBoard, type OrderOp } from "./boardApi";
import PublishCard from "./PublishCard";
import ResultsPrintCard from "./ResultsPrintCard";
import { refusalText } from "./refusal";

/** Pořadí: the chosen discipline's standing on the left and its unplaced rows
 *  on the right; picking a row on the right places it next (spec
 *  board-standing, The organizer orders by hand). Every action is a rule. */
export default function StandingTab({
  slug,
  discipline,
  anyPlaced,
  head,
  onChanged,
}: {
  slug: string;
  discipline: DisciplineBoard;
  /** Whether any discipline of the tournament has a placed row. */
  anyPlaced: boolean;
  head: ReactNode;
  onChanged: () => void;
}) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function act(work: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await work();
      onChanged();
    } catch (failure) {
      setError(refusalText(t, failure));
    } finally {
      setBusy(false);
    }
  }

  const order = (op: OrderOp) => act(() => boardApi.order(slug, discipline.slug, op));
  const placed = discipline.placed;

  const panel = (
    <>
      <PublishCard slug={slug} discipline={discipline} onChanged={onChanged} />
      <ResultsPrintCard slug={slug} discipline={discipline} anyPlaced={anyPlaced} />
      <AddFencerCard slug={slug} discipline={discipline} onChanged={onChanged} />
    </>
  );

  return (
    <TabLayout tabName={t("board.tabs.standing")} head={head} panel={panel}>
      <div className="board-body">
        {discipline.published && <p className="board-notice">{t("board.standing.liveNotice")}</p>}
        {error && <p className="field-error board-notice">{error}</p>}
        {discipline.source === null && placed.length === 0 && discipline.unplaced.length === 0 ? (
          <p className="board-message muted">{t("board.standing.noSource")}</p>
        ) : (
          <div className="board-standing">
            <section aria-label={t("board.standing.placed")}>
              <h2>{t("board.standing.placed")}</h2>
              {placed.length === 0 ? (
                <p className="muted">{t("board.standing.nonePlaced")}</p>
              ) : (
                <table className="sheet-table board-table">
                  <tbody>
                    {placed.map((entry, index) => (
                      <PlacedRow
                        key={entry.key}
                        entry={entry}
                        first={index === 0}
                        last={index === placed.length - 1}
                        busy={busy}
                        onUp={() => order({ op: "place", key: entry.key, position: index })}
                        onDown={() => order({ op: "place", key: entry.key, position: index + 2 })}
                        onShare={() => order({ op: "share", key: entry.key, on: !entry.shares })}
                        onUnplace={() => order({ op: "unplace", key: entry.key })}
                        onRemove={
                          entry.added_by === null
                            ? undefined
                            : () => act(() => boardApi.deleteRule(slug, entry.added_by ?? 0))
                        }
                      />
                    ))}
                  </tbody>
                </table>
              )}
            </section>
            <section aria-label={t("board.standing.unplaced")}>
              <h2>{t("board.standing.unplaced")}</h2>
              <p className="rail-hint">{t("board.standing.pickHint")}</p>
              {discipline.unplaced.length === 0 ? (
                <p className="muted">{t("board.standing.noneUnplaced")}</p>
              ) : (
                <ul className="board-unplaced">
                  {discipline.unplaced.map((entry) => (
                    <li key={entry.key}>
                      <button
                        type="button"
                        className="board-pick"
                        disabled={busy}
                        title={t("board.standing.pick")}
                        onClick={() => order({ op: "place", key: entry.key })}
                      >
                        <span>{entry.name}</span>
                        <span className="muted">
                          {[entry.club, entry.nationality].filter(Boolean).join(" · ")}
                        </span>
                      </button>
                      {entry.added_by !== null && (
                        <button
                          type="button"
                          className="row-action"
                          disabled={busy}
                          title={t("board.standing.remove")}
                          aria-label={t("board.standing.removeNamed", { name: entry.name })}
                          onClick={() => act(() => boardApi.deleteRule(slug, entry.added_by ?? 0))}
                        >
                          <IconTrash size={16} stroke={1.5} />
                        </button>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        )}
      </div>
    </TabLayout>
  );
}

function PlacedRow({
  entry,
  first,
  last,
  busy,
  onUp,
  onDown,
  onShare,
  onUnplace,
  onRemove,
}: {
  entry: BoardEntry;
  first: boolean;
  last: boolean;
  busy: boolean;
  onUp: () => void;
  onDown: () => void;
  onShare: () => void;
  onUnplace: () => void;
  onRemove?: () => void;
}) {
  const { t } = useTranslation();
  const named = (key: string) => t(key, { name: entry.name });
  return (
    <tr>
      <td className="col-gutter board-place">{entry.place}</td>
      <td>
        {entry.name}
        {entry.members && entry.members.length > 0 && (
          <div className="muted board-members">{entry.members.map((m) => m.name).join(", ")}</div>
        )}
      </td>
      <td className="col-club">{entry.club}</td>
      <td className="col-nat">{entry.nationality}</td>
      <td className="col-actions">
        <div className="row-actions">
          <button
            type="button"
            className="row-action"
            disabled={busy || first}
            title={t("board.standing.up")}
            aria-label={named("board.standing.upNamed")}
            onClick={onUp}
          >
            <IconArrowUp size={16} stroke={1.5} />
          </button>
          <button
            type="button"
            className="row-action"
            disabled={busy || last}
            title={t("board.standing.down")}
            aria-label={named("board.standing.downNamed")}
            onClick={onDown}
          >
            <IconArrowDown size={16} stroke={1.5} />
          </button>
          <button
            type="button"
            className={entry.shares ? "row-action active" : "row-action"}
            disabled={busy || first}
            title={entry.shares ? t("board.standing.unshare") : t("board.standing.share")}
            aria-label={named(
              entry.shares ? "board.standing.unshareNamed" : "board.standing.shareNamed",
            )}
            aria-pressed={entry.shares}
            onClick={onShare}
          >
            <IconEqual size={16} stroke={1.5} />
          </button>
          <button
            type="button"
            className="row-action"
            disabled={busy}
            title={t("board.standing.unplace")}
            aria-label={named("board.standing.unplaceNamed")}
            onClick={onUnplace}
          >
            <IconCornerDownRight size={16} stroke={1.5} />
          </button>
          {onRemove && (
            <button
              type="button"
              className="row-action"
              disabled={busy}
              title={t("board.standing.remove")}
              aria-label={named("board.standing.removeNamed")}
              onClick={onRemove}
            >
              <IconTrash size={16} stroke={1.5} />
            </button>
          )}
        </div>
      </td>
    </tr>
  );
}
