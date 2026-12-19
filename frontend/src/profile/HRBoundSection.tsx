import { useTranslation } from "react-i18next";

import type { Account } from "../api";

/** The bound profile: its HRID, as the way to it, and the canonical name. The
 *  club and the nationality are the account's and stated once, in the account
 *  section, where they are edited (spec profile-page). */
export default function HRBoundSection({ account }: { account: Account }) {
  const { t } = useTranslation();
  return (
    <section className="rail-card">
      <h2>{t("profile.hr.title")}</h2>
      <div className="param-fields">
        <div className="param-field">
          <span>{t("admin.accounts.hrId")}</span>
          {/* the identifier is the way to the profile, as in the rosters */}
          <strong>
            <a
              className="external-link"
              href={`https://hemaratings.com/fighters/details/${account.hr_id}/`}
              target="_blank"
              rel="noreferrer"
            >
              {account.hr_id}
            </a>
          </strong>
        </div>
        <div className="param-field">
          <span>{t("column.name")}</span>
          <strong>{account.display_name}</strong>
        </div>
      </div>
    </section>
  );
}
