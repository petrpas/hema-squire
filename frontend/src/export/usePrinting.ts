import { useState } from "react";
import { useTranslation } from "react-i18next";

import { api, type ExportBandTab, type RosterFormat, type SheetRow } from "../api";
import { type PrintSwitches, printTables, rosterBody, saveBlob } from "./roster";

/** The phase's printouts: the open tab's to PDF or PNG, and every table as one
 *  PDF (spec roster-print). Both compose their rows with `printTables`, under
 *  the switches as they stand when pressed. */
export function usePrinting(
  slug: string,
  english: boolean,
  switches: PrintSwitches,
  /** States a printout's outcome in the open tab's card. */
  onMessage: (message: string | null) => void,
) {
  const { t, i18n } = useTranslation();
  // the format being typeset, so its button waits without a spinner
  const [printing, setPrinting] = useState<RosterFormat | null>(null);
  const locale = english ? i18n.getFixedT("en") : t;

  async function printTab(tab: ExportBandTab, rows: SheetRow[], format: RosterFormat) {
    setPrinting(format);
    onMessage(null);
    try {
      const tables = printTables(locale, rows, tab, switches);
      const name = `${slug}-${tab.key}`;
      if (format === "pdf" && tables.length > 1) {
        // several seminars are one file, each on a page of its own
        const body = { tables, english, summary: false, finances: false };
        saveBlob(await api.exportTablesPdf(slug, body), `${name}.pdf`);
        return;
      }
      // every image first, then the saving: a failure leaves no half a set
      const files = await Promise.all(
        tables.map((table) => api.exportRoster(slug, format, rosterBody(table, english))),
      );
      files.forEach((file, index) => {
        saveBlob(file, files.length > 1 ? `${name}-${index + 1}.${format}` : `${name}.${format}`);
      });
      if (files.length > 1) onMessage(t("export.images", { count: files.length }));
    } catch {
      onMessage(t("export.printFailed"));
    } finally {
      setPrinting(null);
    }
  }

  /** Every table of the band as one PDF, whichever tab is open. Its rows are
   *  read afresh, since the phase holds the open tab's alone. Throws where it
   *  fails, for the card that asked to say so. */
  async function printAll(tabs: ExportBandTab[], finances: boolean) {
    const read = await Promise.all(
      tabs
        .filter((tab) => tab.kind !== "summary" && tab.kind !== "revenue")
        .map((tab) => api.exportTable(slug, tab.kind, tab.key)),
    );
    const tables = read.flatMap((table) => printTables(locale, table.rows, table, switches));
    const body = { tables, english, summary: true, finances };
    saveBlob(await api.exportTablesPdf(slug, body), `${slug}-export.pdf`);
  }

  return { printing, printTab, printAll };
}
