import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { api, type TournamentDetail } from "../api";
import HelpHint from "../HelpHint";
import i18n from "../i18n";
import { apiErrors } from "../validation";
import { type SaverRegistry, saveFailureMessage, useSectionSaver } from "./shared";

const IMPLEMENTED_LANGUAGES = Object.keys(i18n.options.resources ?? {});

/** The tournament's communication language: what mail falls back to for a
 *  fencer whose own language Squire does not know (spec localization).
 *
 *  A setting like any other on `TOURNAMENT`: a pick is a pending change of the
 *  tab, written only by its save control (spec setup-navigation, The
 *  communication language is saved with its tab). Only the owner may change
 *  it; anyone else is told the language and offered no control, so their save
 *  of the tab never carries it. */
export function LanguageSection({
  slug,
  detail,
  isOwner,
  registry,
}: {
  slug: string;
  detail: TournamentDetail;
  isOwner: boolean;
  registry: SaverRegistry;
}) {
  const { t } = useTranslation();
  const [language, setLanguage] = useState(detail.language);

  // the refetch after a save is what returns the pending count to zero, from
  // the stored value rather than from the pick
  useEffect(() => {
    setLanguage(detail.language);
  }, [detail]);

  const changed = isOwner && language !== detail.language;

  useSectionSaver(registry, "tournament", "language", {
    pendingCount: changed ? 1 : 0,
    touchesPrice: false,
    validate: () => 0,
    focusFirstInvalid: () => {},
    flush: async () => {
      try {
        // the language alone: the owner-only field never rides along with
        // another section's write
        await api.updateTournament(slug, { language });
        return [{ change: "language", section: "language", error: null }];
      } catch (err) {
        const message = saveFailureMessage(err, apiErrors(err), detail, t);
        return [{ change: "language", section: "language", error: message }];
      }
    },
  });

  return (
    <section className="rail-card">
      <h2>
        {t("setup.language.title")}
        <HelpHint text={t("setup.language.hint")} />
      </h2>
      {isOwner ? (
        <label className="param-field">
          <span>{t("setup.language.label")}</span>
          <select value={language} onChange={(event) => setLanguage(event.target.value)}>
            {IMPLEMENTED_LANGUAGES.map((code) => (
              <option key={code} value={code}>
                {t(`languages.${code}`)}
              </option>
            ))}
          </select>
        </label>
      ) : (
        <>
          <p>{t(`languages.${detail.language}`, { defaultValue: detail.language })}</p>
          <p className="rail-hint">{t("setup.language.ownerOnly")}</p>
        </>
      )}
    </section>
  );
}
