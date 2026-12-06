import { useTranslation } from "react-i18next";

import { joinNames } from "./exclusivity";

/** Why a registration-form row is greyed: the selected disciplines it cannot
 *  be entered with (spec discipline-exclusivity). Names them and nothing
 *  else — not the organizer, not how an exception is had. */
export default function ExclusionLine({ names }: { names: readonly string[] }) {
  const { t, i18n } = useTranslation();
  if (names.length === 0) return null;
  return (
    <span className="exclusion-line">
      {t("form.exclusion", { names: joinNames(names, i18n.language) })}
    </span>
  );
}
