import { IconFileTypePdf, IconFileTypePng, IconFileTypeXls, IconJson } from "@tabler/icons-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { offersEnglishTick } from "../ExportPanel";
import HintedAction from "../export/HintedAction";
import { saveBlob } from "../export/roster";
import { boardApi, type DisciplineBoard } from "./boardApi";
import { refusalText } from "./refusal";

type ExportFormat = "pdf" | "png" | "xlsx" | "json";

const ICONS = {
  pdf: IconFileTypePdf,
  png: IconFileTypePng,
  xlsx: IconFileTypeXls,
  json: IconJson,
} as const;

/** A PNG answered as base64, as a file to offer for download. */
function pngBlob(data: string): Blob {
  const bytes = Uint8Array.from(atob(data), (char) => char.charCodeAt(0));
  return new Blob([bytes], { type: "image/png" });
}

/** The chosen discipline's standing typeset to PDF or PNG (spec
 *  results-print), in the console's language or in English. Offered once a row
 *  is placed, published or not. Beside them, under a label of their own, the
 *  XLSX and JSON of every discipline at once (spec results-data-export),
 *  offered once anything is placed anywhere.
 *
 *  A PNG of more than 50 rows comes back as several images, and one press
 *  downloads them all; the card says how many, so a second download the
 *  browser held back is noticed (design add-results-print D7). */
export default function ResultsPrintCard({
  slug,
  discipline,
  anyPlaced,
}: {
  slug: string;
  discipline: DisciplineBoard;
  /** Whether any discipline of the tournament has a placed row. */
  anyPlaced: boolean;
}) {
  const { t, i18n } = useTranslation();
  const [english, setEnglish] = useState(false);
  const [exporting, setExporting] = useState<ExportFormat | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const nothingPlaced = discipline.placed.length === 0;

  async function download(format: ExportFormat) {
    setExporting(format);
    setMessage(null);
    setError(null);
    try {
      if (format === "pdf") {
        const blob = await boardApi.resultsPdf(slug, discipline.slug, english);
        saveBlob(blob, `${slug}-${discipline.slug}-results.pdf`);
      } else if (format === "xlsx") {
        saveBlob(await boardApi.allResultsXlsx(slug, english), `${slug}-results.xlsx`);
      } else if (format === "json") {
        const data = await boardApi.allResultsJson(slug);
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
        saveBlob(blob, `${slug}-results.json`);
      } else {
        const { files } = await boardApi.resultsPng(slug, discipline.slug, english);
        for (const file of files) saveBlob(pngBlob(file.data), file.filename);
        if (files.length > 1) setMessage(t("board.print.images", { count: files.length }));
      }
    } catch (failure) {
      setError(refusalText(t, failure));
    } finally {
      setExporting(null);
    }
  }

  function action(format: ExportFormat, name: string, hint: string, disabled: boolean) {
    const Icon = ICONS[format];
    return (
      <HintedAction hint={hint}>
        {(hintId) => (
          <button
            type="button"
            className="icon-action"
            disabled={disabled || exporting === format}
            aria-describedby={hintId}
            onClick={() => void download(format)}
          >
            <Icon size={18} stroke={1.5} />
            <span className="visually-hidden">{name}</span>
          </button>
        )}
      </HintedAction>
    );
  }

  return (
    <section className="rail-card">
      <h2>{t("board.print.title", { discipline: discipline.name })}</h2>
      {offersEnglishTick(i18n.language) && (
        <label className="rail-check">
          <input
            type="checkbox"
            checked={english}
            onChange={(event) => setEnglish(event.currentTarget.checked)}
          />
          <span>{t("board.print.english")}</span>
        </label>
      )}
      <div className="export-actions">
        {action("pdf", t("board.print.pdf"), t("board.print.hints.pdf"), nothingPlaced)}
        {action("png", t("board.print.png"), t("board.print.hints.png"), nothingPlaced)}
      </div>
      {nothingPlaced && <p className="rail-hint">{t("board.print.nothingPlaced")}</p>}
      <h3 className="form-label export-actions-label">{t("board.print.all.label")}</h3>
      <div className="export-actions">
        {action("xlsx", t("board.print.all.xlsx"), t("board.print.all.hints.xlsx"), !anyPlaced)}
        {action("json", t("board.print.all.json"), t("board.print.all.hints.json"), !anyPlaced)}
      </div>
      {!anyPlaced && <p className="rail-hint">{t("board.print.all.nothingPlaced")}</p>}
      {message && <p className="rail-hint">{message}</p>}
      {error && <p className="field-error">{error}</p>}
    </section>
  );
}
