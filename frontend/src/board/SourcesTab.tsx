import { type ReactNode, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { TabLayout } from "../console/TabLayout";
import Modal from "../Modal";
import {
  type BoardSource,
  boardApi,
  type ColumnRole,
  type DisciplineBoard,
  type FencingTimePreview as FencingTimeEvents,
  type Preview,
  type Replacing,
} from "./boardApi";
import FencingTimePreview from "./FencingTimePreview";
import ImportPreview from "./ImportPreview";
import ReplaceWarning from "./ReplaceWarning";
import { momentText, refusalText } from "./refusal";

/** Zdroje: where the chosen discipline's standing comes from now, and the
 *  ways to load one — the office roster, a table or a Fencing Time file
 *  (spec board-sources). */
export default function SourcesTab({
  slug,
  discipline,
  head,
  onChanged,
}: {
  slug: string;
  discipline: DisciplineBoard;
  head: ReactNode;
  onChanged: () => void;
}) {
  const { t } = useTranslation();
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [rosterConfirm, setRosterConfirm] = useState<Replacing | null>(null);
  const [table, setTable] = useState<{
    file: File;
    preview: Preview;
    replacing: Replacing;
  } | null>(null);
  const [tableError, setTableError] = useState<string | null>(null);
  const fencingTimeInput = useRef<HTMLInputElement>(null);
  const [fencingTime, setFencingTime] = useState<{
    file: File;
    preview: FencingTimeEvents;
    replacing: Replacing;
  } | null>(null);
  const [fencingTimeError, setFencingTimeError] = useState<string | null>(null);

  async function run<T>(work: () => Promise<T>): Promise<T | undefined> {
    setBusy(true);
    setError(null);
    try {
      return await work();
    } catch (failure) {
      setError(refusalText(t, failure));
      return undefined;
    } finally {
      setBusy(false);
    }
  }

  async function askRoster() {
    const replacing = await run(() => boardApi.replacing(slug, discipline.slug));
    if (replacing === undefined) return;
    if (replacing.has_source) setRosterConfirm(replacing);
    else await takeRoster();
  }

  async function takeRoster() {
    setRosterConfirm(null);
    const done = await run(() => boardApi.takeRoster(slug, discipline.slug));
    if (done !== undefined) onChanged();
  }

  async function chooseFile(file: File) {
    const answers = await run(() =>
      Promise.all([boardApi.preview(slug, file), boardApi.replacing(slug, discipline.slug)]),
    );
    if (answers === undefined) return;
    const [preview, replacing] = answers;
    setTableError(null);
    setTable({ file, preview, replacing });
  }

  async function chooseSheet(sheet: string) {
    if (table === null) return;
    setBusy(true);
    setTableError(null);
    try {
      const preview = await boardApi.preview(slug, table.file, sheet);
      setTable({ ...table, preview });
    } catch (failure) {
      setTableError(refusalText(t, failure));
    } finally {
      setBusy(false);
    }
  }

  async function loadTable(roles: Record<string, ColumnRole>, surnameFirst: boolean) {
    if (table === null) return;
    setBusy(true);
    setTableError(null);
    try {
      await boardApi.loadTable(
        slug,
        discipline.slug,
        table.file,
        roles,
        surnameFirst,
        table.preview.sheet,
      );
      setTable(null);
      onChanged();
    } catch (failure) {
      setTableError(refusalText(t, failure));
    } finally {
      setBusy(false);
    }
  }

  async function chooseFencingTime(file: File) {
    // the server refuses it too, but only once an event is chosen
    if (discipline.team) {
      setError(t("board.error.fencing_time_team_discipline"));
      return;
    }
    const answers = await run(() =>
      Promise.all([
        boardApi.previewFencingTime(slug, file),
        boardApi.replacing(slug, discipline.slug),
      ]),
    );
    if (answers === undefined) return;
    const [preview, replacing] = answers;
    setFencingTimeError(null);
    setFencingTime({ file, preview, replacing });
  }

  async function loadFencingTime(event: string) {
    if (fencingTime === null) return;
    setBusy(true);
    setFencingTimeError(null);
    try {
      await boardApi.loadFencingTime(slug, discipline.slug, fencingTime.file, event);
      setFencingTime(null);
      onChanged();
    } catch (failure) {
      setFencingTimeError(refusalText(t, failure));
    } finally {
      setBusy(false);
    }
  }

  const panel = (
    <section className="rail-card">
      <h2>{t("board.sources.load", { discipline: discipline.name })}</h2>
      <p className="rail-hint">{t("board.sources.loadHint")}</p>
      <button
        type="button"
        className="secondary param-save"
        disabled={busy}
        onClick={() => void askRoster()}
      >
        {t("board.sources.takeRoster")}
      </button>
      <input
        ref={input}
        type="file"
        accept=".csv,.xlsx"
        style={{ display: "none" }}
        onChange={(event) => {
          const file = event.target.files?.[0];
          event.target.value = "";
          if (file) void chooseFile(file);
        }}
      />
      <button
        type="button"
        className="secondary param-save"
        disabled={busy}
        onClick={() => input.current?.click()}
      >
        {t("board.sources.uploadTable")}
      </button>
      <input
        ref={fencingTimeInput}
        type="file"
        accept=".ftx4"
        style={{ display: "none" }}
        onChange={(event) => {
          const file = event.target.files?.[0];
          event.target.value = "";
          if (file) void chooseFencingTime(file);
        }}
      />
      <button
        type="button"
        className="secondary param-save"
        disabled={busy}
        onClick={() => fencingTimeInput.current?.click()}
      >
        {t("board.sources.uploadFencingTime")}
      </button>
      {error && <p className="field-error">{error}</p>}
    </section>
  );

  return (
    <TabLayout tabName={t("board.tabs.sources")} head={head} panel={panel}>
      <div className="board-body">
        <div className="board-section">
          <h2>{t("board.sources.current")}</h2>
          {discipline.source === null ? (
            <p className="muted">{t("board.sources.none")}</p>
          ) : (
            <SourceLine source={discipline.source} />
          )}
        </div>

        {rosterConfirm !== null && (
          <Modal onClose={() => setRosterConfirm(null)}>
            <div className="modal">
              <h2>{t("board.sources.rosterConfirm", { discipline: discipline.name })}</h2>
              <ReplaceWarning replacing={rosterConfirm} />
              <div className="modal-actions">
                <button type="button" className="secondary" onClick={() => setRosterConfirm(null)}>
                  {t("common.cancel")}
                </button>
                <button type="button" className="btn-primary" onClick={() => void takeRoster()}>
                  {t("board.sources.takeRoster")}
                </button>
              </div>
            </div>
          </Modal>
        )}
        {table !== null && (
          <ImportPreview
            // another sheet has other columns, so the roles start over from its own guess
            key={table.preview.sheet ?? ""}
            fileName={table.file.name}
            preview={table.preview}
            replacing={table.replacing}
            error={tableError}
            busy={busy}
            onSheet={(sheet) => void chooseSheet(sheet)}
            onConfirm={(roles, surnameFirst) => void loadTable(roles, surnameFirst)}
            onClose={() => setTable(null)}
          />
        )}
        {fencingTime !== null && (
          <FencingTimePreview
            fileName={fencingTime.file.name}
            discipline={discipline.name}
            events={fencingTime.preview.events}
            replacing={fencingTime.replacing}
            error={fencingTimeError}
            busy={busy}
            onConfirm={(event) => void loadFencingTime(event)}
            onClose={() => setFencingTime(null)}
          />
        )}
      </div>
    </TabLayout>
  );
}

function SourceLine({ source }: { source: BoardSource }) {
  const { t, i18n } = useTranslation();
  return (
    <p>
      {t(`board.sources.kind.${source.kind}`)}
      {/* a file source is named by its file; the roster needs no name beyond its kind */}
      {source.label && <> · {source.label}</>} · {t("board.sources.rows", { count: source.rows })} ·{" "}
      {t("board.sources.loadedBy", {
        who: source.loaded_by,
        when: momentText(source.loaded_at, i18n.language),
      })}
    </p>
  );
}
