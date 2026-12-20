import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { ApiToken, TokenArea } from "../api";

const AREAS: TokenArea[] = ["setup", "data"];
const DAY_MS = 24 * 60 * 60 * 1000;

/** One token: what it may do, how long it has, when it was last used, why it
 *  ended if it has, and its record of writes behind a disclosure (spec
 *  `profile-page`). Only the hint is ever shown of the token itself. */
export default function ApiTokenRow({
  token,
  language,
  onRevoke,
}: {
  token: ApiToken;
  language: string;
  onRevoke: () => void;
}) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const day = (moment: string) => new Date(moment).toLocaleDateString(language);
  const instant = (moment: string) =>
    new Date(moment).toLocaleString(language, { dateStyle: "short", timeStyle: "short" });
  const daysLeft = Math.ceil((new Date(token.expires_at).getTime() - Date.now()) / DAY_MS);
  const permissions = AREAS.map((area) => {
    const level = token.grants.find((grant) => grant.area === area)?.level ?? "off";
    return `${t(`profile.api.area.${area}`)}: ${t(`profile.api.level.${level}`)}`;
  }).join(" · ");
  const activityId = `api-token-activity-${token.id}`;

  return (
    <li className={token.ended ? "api-token is-ended" : "api-token"}>
      <div className="api-token-head">
        <strong>{token.name}</strong>
        <code>hsq_pat_…{token.hint}</code>
        {token.ended && (
          <span className="api-token-ended">{t(`profile.api.ended.${token.ended}`)}</span>
        )}
      </div>
      <p className="rail-hint">{permissions}</p>
      <dl className="api-token-facts">
        <dt>{t("profile.api.created")}</dt>
        <dd>{day(token.created_at)}</dd>
        <dt>{t("profile.api.expires")}</dt>
        <dd>
          {token.ended === null
            ? t("profile.api.expiresIn", { date: day(token.expires_at), count: daysLeft })
            : day(token.expires_at)}
        </dd>
        <dt>{t("profile.api.lastUsed")}</dt>
        <dd>{token.last_used_at ? instant(token.last_used_at) : t("profile.api.neverUsed")}</dd>
      </dl>
      <div className="api-token-actions">
        <button
          type="button"
          className="link-button"
          aria-expanded={open}
          aria-controls={activityId}
          onClick={() => setOpen(!open)}
        >
          {t("profile.api.activity", { count: token.activity_count })}
        </button>
        {token.ended === null && (
          <button type="button" className="secondary" onClick={onRevoke}>
            {t("profile.api.revoke")}
          </button>
        )}
      </div>
      {open && (
        <div id={activityId}>
          {token.activity.length === 0 ? (
            <p className="rail-hint">{t("profile.api.noActivity")}</p>
          ) : (
            <ul className="api-token-activity">
              {token.activity.map((line) => (
                <li key={line.id}>
                  <span>{instant(line.at)}</span>
                  <code>
                    {line.method} {line.path}
                  </code>
                  {line.tournament && <span>{line.tournament}</span>}
                  <span>{line.status}</span>
                </li>
              ))}
            </ul>
          )}
          {token.activity_count > token.activity.length && (
            <p className="rail-hint">
              {t("profile.api.olderActivity", {
                count: token.activity_count - token.activity.length,
              })}
            </p>
          )}
        </div>
      )}
    </li>
  );
}
