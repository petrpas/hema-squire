import type { KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";

import type { Account } from "../api";

export type ProfileTab = "profile" | "privacy" | "api";

/** The tabs this account is offered. The API tab only where tokens can be of
 *  use or one is still held (spec `profile-page`): a fencer with no console
 *  has nothing a token could reach. */
export function profileTabs(account: Account): ProfileTab[] {
  return account.api_tab ? ["profile", "privacy", "api"] : ["profile", "privacy"];
}

/** The tab an address names, where this account is offered it; the first
 *  otherwise. */
export function chosenTab(requested: string | null, tabs: ProfileTab[]): ProfileTab {
  return tabs.find((tab) => tab !== "profile" && tab === requested) ?? "profile";
}

/** The Profile page's tabs: who the account is, everything about its
 *  personal data in one place, and its API tokens (spec `profile-page`).
 *  Arrows move between them as on the admin panel's strip. */
export default function ProfileTabs({
  tabs,
  active,
  onChoose,
}: {
  tabs: ProfileTab[];
  active: ProfileTab;
  onChoose: (tab: ProfileTab) => void;
}) {
  const { t } = useTranslation();

  function move(index: number, event: KeyboardEvent<HTMLButtonElement>) {
    const step = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (step === 0) return;
    event.preventDefault();
    const next = tabs[(index + step + tabs.length) % tabs.length];
    if (next) {
      onChoose(next);
      document.getElementById(`profile-tab-${next}`)?.focus();
    }
  }

  return (
    <div
      className="stage-control stage-control-band admin-tabs"
      role="tablist"
      aria-label={t("profile.tabs.label")}
    >
      {tabs.map((tab, index) => (
        <button
          key={tab}
          type="button"
          role="tab"
          id={`profile-tab-${tab}`}
          aria-selected={tab === active}
          aria-controls={`profile-tabpanel-${tab}`}
          tabIndex={tab === active ? 0 : -1}
          className={tab === active ? "active" : ""}
          onClick={() => onChoose(tab)}
          onKeyDown={(event) => move(index, event)}
        >
          {t(`profile.tabs.${tab}`)}
        </button>
      ))}
    </div>
  );
}
