import { IconFileTypePdf, IconFileTypePng } from "@tabler/icons-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { offersEnglishTick } from "../ExportPanel";
import HintedAction from "../export/HintedAction";
import { saveBlob } from "../export/roster";
import { boardApi, type DisciplineBoard } from "./boardApi";
import { refusalText } from "./refusal";

type PrintFormat = "pdf" | "png";

const ICONS = { pdf: IconFileTypePdf, png: IconFileTypePng } as const;

/** A PNG answered as base64, as a file to offer for download. */
function pngBlob(data: string): Blob {
  const bytes = Uint8Array.from(atob(data), (char) => char.charCodeAt(0));
  return new Blob([bytes], { type: "image/png" });
}

/** The chosen discipline's standing typeset to PDF or PNG (spec
 *  results-print), in the console's language or in English. Offered once a row
 *  is placed, published or not.
 *
 *  A PNG of more than 50 rows comes back as several images, and one press
 *  downloads them all; the card says how many, so a second download the
 *  browser held back is noticed (design add-results-print D7). */
export default function ResultsPrintCard({
  slug,
  discipline,
}: {
  slug: string;
  discipline: DisciplineBoard;
}) {
  const { t, i18n } = useTranslation();
  const [english, setEnglish] = useState(false);
  const [printing, setPrinting] = useState<PrintFormat | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const nothingPlaced = discipline.placed.length === 0;

  async function print(format: PrintFormat) {
    setPrinting(format);
    setMessage(null);
    setError(null);
    try {
      if (format === "pdf") {
        const blob = await boardApi.resultsPdf(slug, discipline.slug, english);
        saveBlob(blob, `${slug}-${discipline.slug}-results.pdf`);
      } else {
        const { files } = await boardApi.resultsPng(slug, discipline.slug, english);
        for (const file of files) saveBlob(pngBlob(file.data), file.filename);
        if (files.length > 1) setMessage(t("board.print.images", { count: files.length }));
      }
    } catch (failure) {
      setError(refusalText(t, failure));
    } finally {
      setPrinting(null);
    }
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
        {(["pdf", "png"] as const).map((format) => {
          const Icon = ICONS[format];
          return (
            <HintedAction key={format} hint={t(`board.print.hints.${format}`)}>
              {(hintId) => (
                <button
                  type="button"
                  className="icon-action"
                  disabled={nothingPlaced || printing === format}
                  aria-describedby={hintId}
                  onClick={() => void print(format)}
                >
                  <Icon size={18} stroke={1.5} />
                  <span className="visually-hidden">{t(`board.print.${format}`)}</span>
                </button>
              )}
            </HintedAction>
          );
        })}
      </div>
      {nothingPlaced && <p className="rail-hint">{t("board.print.nothingPlaced")}</p>}
      {message && <p className="rail-hint">{message}</p>}
      {error && <p className="field-error">{error}</p>}
    </section>
  );
}
