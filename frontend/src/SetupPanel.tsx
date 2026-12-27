import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { useTranslation } from "react-i18next";

import { type Account, api, type SetupSuggestions, type TournamentDetail } from "./api";
import SetupPreview from "./SetupPreview";
import { BankAccountSection } from "./setup/BankAccountSection";
import { ContactEmailSection } from "./setup/ContactEmailSection";
import { CurrencySection } from "./setup/CurrencySection";
import { DangerZoneSection } from "./setup/DangerZoneSection";
import { DisciplinesSection } from "./setup/DisciplinesSection";
import { DiscountCodesSection } from "./setup/DiscountCodesSection";
import { DiscountsSection } from "./setup/DiscountsSection";
import { ExtraItemsSection } from "./setup/ExtraItemsSection";
import { IdentitySection, VsSeriesSection } from "./setup/IdentitySection";
import { LanguageSection } from "./setup/LanguageSection";
import { LegacyFeesSection } from "./setup/LegacyFeesSection";
import { OrganizersSection } from "./setup/OrganizersSection";
import { PaymentModeSection } from "./setup/PaymentModeSection";
import { PublishSection } from "./setup/PublishSection";
import { SettingsSection } from "./setup/SettingsSection";
import { SetupSaveBar } from "./setup/SetupSaveBar";
import { SetupTabBar } from "./setup/SetupTabBar";
import {
  missingTab,
  offeredSetupTabs,
  SaverRegistry,
  type SetupBarTab,
  type SetupTab,
} from "./setup/shared";
import { TeamSection } from "./setup/TeamSection";
import { TimelineSection } from "./setup/TimelineSection";
import { EMPTY_SUGGESTIONS } from "./suggestions";
import { useSetupSplitFits } from "./useSetupSplitFits";

export default function SetupPanel({
  detail,
  slug,
  onSaved,
  hasRegistrations,
  onDeleted,
  onDirtyChange,
}: {
  detail: TournamentDetail | null;
  slug: string;
  onSaved: () => void;
  hasRegistrations: boolean;
  onDeleted: () => void;
  onDirtyChange: (dirty: boolean) => void;
}) {
  const { t } = useTranslation();
  const [account, setAccount] = useState<Account | null>(null);
  // TOURNAMENT is where Setup opens, and where it falls back to when the
  // selected tab stops being offered — turning extra services off while
  // EXTRA is open must not leave the pane on nothing.
  const [tab, setTab] = useState<SetupTab>("tournament");
  // Where the preview no longer fits beside the settings it is the bar's last
  // tab. Selecting it leaves `tab` as it was, which is where the pane returns
  // when the window widens and the preview tab goes away (setup-preview-tab
  // D4). Widening also forgets it, so narrowing again never selects the
  // preview on its own.
  const splitFits = useSetupSplitFits();
  const [previewOpen, setPreviewOpen] = useState(false);
  useEffect(() => {
    if (splitFits) setPreviewOpen(false);
  }, [splitFits]);
  const registry = useRef(new SaverRegistry()).current;
  useSyncExternalStore(registry.subscribe, registry.getVersion);
  // Whether a team discipline exists in the DISCIPLINES draft, reported up by
  // that section so TIMELINE can offer the composition deadline before the
  // table is saved (design Decision 3a). Seeded from saved state so the first
  // render is right even before the section reports.
  const [hasTeamDiscipline, setHasTeamDiscipline] = useState(
    () => detail?.disciplines.some((discipline) => discipline.kind === "team") ?? false,
  );

  // Values this organizer has used on their own earlier tournaments, fetched
  // once for the whole panel: the payload is bounded and the matching is done
  // in the browser, so there is nothing to re-request as they type. A failure
  // falls back to the empty set, which renders plain fields — indistinguishable
  // from an organizer who has no history yet.
  const [suggestions, setSuggestions] = useState<SetupSuggestions>(EMPTY_SUGGESTIONS);

  useEffect(() => {
    api.account().then(setAccount, () => setAccount(null));
    api.setupSuggestions().then(setSuggestions, () => setSuggestions(EMPTY_SUGGESTIONS));
  }, []);

  const totalPending = registry.all().reduce((sum, entry) => sum + entry.saver.pendingCount, 0);

  useEffect(() => {
    onDirtyChange(totalPending > 0);
  }, [totalPending, onDirtyChange]);

  if (detail === null) return <p>{t("common.loading")}</p>;

  const isOwner = account !== null && account.id === detail.owner_id;
  const offeredTabs = offeredSetupTabs(detail, isOwner);
  const selected = offeredTabs.includes(tab) ? tab : "tournament";
  const missing = detail.setup_missing ?? [];
  // A marker is only ever raised on a tab the mode offers: an item whose
  // editor the features conceal marks PUBLISH alone, which names the feature
  // that brings the editor back (spec: setup-navigation).
  const markedTabs = new Set(
    missing
      .map((key) => missingTab(key, detail))
      .filter((value): value is SetupTab => value !== undefined && offeredTabs.includes(value)),
  );
  // PUBLISH carries a marker whenever any other tab does — it is where the
  // items are listed (design D7)
  if (markedTabs.size > 0) markedTabs.add("publish");

  const barTabs: SetupBarTab[] = splitFits ? offeredTabs : [...offeredTabs, "preview"];
  const previewing = !splitFits && previewOpen;

  function selectTab(next: SetupBarTab) {
    if (next === "preview") {
      setPreviewOpen(true);
      return;
    }
    setPreviewOpen(false);
    setTab(next);
  }

  const dirtyTabs = new Set(
    offeredTabs.filter((setupTab) =>
      registry.forTab(setupTab).some((entry) => entry.saver.pendingCount > 0),
    ),
  );

  return (
    <div className={previewing ? "setup-split previewing" : "setup-split"}>
      <div className="setup-panel">
        <div className="setup-panel-header">
          <SetupTabBar
            tabs={barTabs}
            tab={previewing ? "preview" : selected}
            mode={detail}
            onSelect={selectTab}
            markedTabs={markedTabs}
            dirtyTabs={dirtyTabs}
          />
        </div>
        <div className="setup-panel-body" hidden={previewing}>
          <div
            className="setup-tabpanel"
            id="setup-tabpanel-tournament"
            role="tabpanel"
            aria-labelledby="setup-tab-tournament"
            hidden={selected !== "tournament"}
          >
            <IdentitySection
              detail={detail}
              slug={slug}
              onSaved={onSaved}
              registry={registry}
              suggestions={suggestions}
            />
            <OrganizersSection
              detail={detail}
              slug={slug}
              registry={registry}
              suggestions={suggestions}
            />
            <LanguageSection slug={slug} detail={detail} isOwner={isOwner} registry={registry} />
          </div>
          <div
            className="setup-tabpanel"
            id="setup-tabpanel-disciplines"
            role="tabpanel"
            aria-labelledby="setup-tab-disciplines"
            hidden={selected !== "disciplines"}
          >
            <DisciplinesSection
              detail={detail}
              slug={slug}
              pricingWarning={hasRegistrations}
              registry={registry}
              onTeamKindChange={setHasTeamDiscipline}
            />
          </div>
          {/* a section whose feature is off is not rendered at all, so its
              saver never registers and no marker can be raised on a tab that
              is not in the bar (spec: setup-navigation) */}
          {detail.feature_extras && (
            <div
              className="setup-tabpanel"
              id="setup-tabpanel-extra"
              role="tabpanel"
              aria-labelledby="setup-tab-extra"
              hidden={selected !== "extra"}
            >
              <ExtraItemsSection
                detail={detail}
                slug={slug}
                pricingWarning={hasRegistrations}
                registry={registry}
              />
            </div>
          )}
          <div
            className="setup-tabpanel"
            id="setup-tabpanel-timeline"
            role="tabpanel"
            aria-labelledby="setup-tab-timeline"
            hidden={selected !== "timeline"}
          >
            <TimelineSection
              detail={detail}
              slug={slug}
              registry={registry}
              hasTeamDiscipline={hasTeamDiscipline}
            />
          </div>
          <div
            className="setup-tabpanel"
            id="setup-tabpanel-payments"
            role="tabpanel"
            aria-labelledby="setup-tab-payments"
            hidden={selected !== "payments"}
          >
            {/* while payments are off the tab is titled PRICING and holds
                only what survives that: the currency the tournament prices
                in, its discounts, and any legacy fixed fees it still carries
                (design D7) */}
            {detail.feature_payments && (
              <>
                <PaymentModeSection detail={detail} slug={slug} registry={registry} />
                <BankAccountSection
                  detail={detail}
                  slug={slug}
                  registry={registry}
                  suggestions={suggestions}
                  onSaved={onSaved}
                />
              </>
            )}
            <CurrencySection detail={detail} slug={slug} registry={registry} />
            {detail.feature_payments && <VsSeriesSection detail={detail} />}
            <DiscountsSection
              detail={detail}
              slug={slug}
              pricingWarning={hasRegistrations}
              registry={registry}
            />
            {detail.registrations_kept_by === "squire" && (
              <DiscountCodesSection detail={detail} slug={slug} registry={registry} />
            )}
            <LegacyFeesSection detail={detail} slug={slug} onSaved={onSaved} />
          </div>
          {isOwner && (
            <div
              className="setup-tabpanel"
              id="setup-tabpanel-other"
              role="tabpanel"
              aria-labelledby="setup-tab-other"
              hidden={selected !== "other"}
            >
              <SettingsSection detail={detail} onApplied={onSaved} />
              <ContactEmailSection slug={slug} />
              <TeamSection slug={slug} />
              <DangerZoneSection
                slug={slug}
                hasRegistrations={hasRegistrations}
                cancelled={detail.cancelled_at !== null}
                onDeleted={onDeleted}
                onCancelled={onSaved}
              />
            </div>
          )}
          <div
            className="setup-tabpanel"
            id="setup-tabpanel-publish"
            role="tabpanel"
            aria-labelledby="setup-tab-publish"
            hidden={selected !== "publish"}
          >
            <PublishSection
              slug={slug}
              detail={detail}
              hasUnsavedChanges={totalPending > 0}
              onPublished={onSaved}
            />
          </div>
          {/* hidden with the rest of the body on the preview tab, but kept
              mounted: a report of a failed save must still be there when the
              organizer comes back from looking at the preview */}
          <SetupSaveBar
            tab={selected}
            registry={registry}
            hasRegistrations={hasRegistrations}
            onSaved={onSaved}
          />
        </div>
      </div>
      {/* one preview in one place in the tree whatever the layout, so neither
          a tab switch nor the window crossing the threshold remounts it and
          loses its face and its form selections (setup-preview-tab D1) */}
      <SetupPreview
        detail={detail}
        slug={slug}
        shown={splitFits || previewing}
        asTabPanel={!splitFits}
      />
    </div>
  );
}
