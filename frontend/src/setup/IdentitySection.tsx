import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { api, type CoverGround, type SetupSuggestions, type TournamentDetail } from "../api";
import FieldError, { invalidProps } from "../FieldError";
import HelpHint from "../HelpHint";
import SuggestionAnchor from "../SuggestionAnchor";
import SuggestionList from "../SuggestionList";
import { plainEntries } from "../suggestions";
import { coverTint as coverTintOf } from "../TournamentCover";
import { useFieldValidation } from "../useFieldValidation";
import { useSuggestions } from "../useSuggestions";
import { apiErrors, checkString, type FieldError as FieldErrorValue } from "../validation";
import CoverGroundField from "./CoverGroundField";
import LogoControl from "./LogoControl";
import ShortCodeField, { shortCodeCheck, shortCodePatch, shortCodeShown } from "./ShortCodeField";
import { type SaverRegistry, saveFailureMessage, useSectionSaver } from "./shared";

// Identity fields patched as a whole, mirroring ParamPanel's save pattern
// but for the fields that live in the Setup tab's main content, not the rail.
export const IDENTITY_FIELDS = [
  { key: "display_name", type: "text" },
  { key: "subtitle", type: "text" },
  { key: "date", type: "date" },
  // the town, plain: it is what a card carries, where a link would have
  // nowhere to go — the card is a link already
  { key: "city", type: "text" },
  // where in that town. One line, so the inline markdown subset only — a
  // venue with a map link is the whole reason this field is separate
  { key: "address", type: "text", inlineMarkdown: true },
  { key: "description", type: "textarea", markdown: true },
  // shown only on the registration form, unlike description
  {
    key: "registration_instructions",
    type: "textarea",
    hint: "setup.identity.registrationInstructionsHint",
    markdown: true,
  },
  // where registration is held when Squire does not hold it. Here rather than
  // on TIMELINE because it is a fencer-facing fact about the tournament, not a
  // date on its schedule (design add-external-registration, Open Questions)
  {
    key: "external_registration_url",
    type: "text",
    hint: "setup.identity.externalRegistrationHint",
  },
] as const;

// rendered as three runs — [display_name, subtitle], [date, city, address,
// description], [registration_instructions] — with the logo block after the
// first and the qualification block after the second, so the section reads
// name, subtitle, logo, date, city, address, description, qualification,
// reg. instructions (design D5). The registration window moved to TIMELINE (regroup-setup-parameters);
// the tournament's own date stays here, its only editor.
const IDENTITY_RUN_1 = IDENTITY_FIELDS.slice(0, 2);
const IDENTITY_RUN_2 = IDENTITY_FIELDS.slice(2, 6);
const IDENTITY_RUN_3 = IDENTITY_FIELDS.slice(6);

// text/textarea IDENTITY_FIELDS checked against TournamentUpdate's bounds
// (dates are excluded — the browser's own date input is already typed)
const IDENTITY_TEXT_CHECKS: Record<string, (value: string) => FieldErrorValue | null> = {
  display_name: (value) =>
    checkString("display_name", "TournamentUpdate.display_name", value, { required: true }),
  subtitle: (value) => checkString("subtitle", "TournamentUpdate.subtitle", value),
  city: (value) => checkString("city", "TournamentUpdate.city", value),
  address: (value) => checkString("address", "TournamentUpdate.address", value),
  description: (value) =>
    checkString("description", "TournamentUpdate.description", value, { multiline: true }),
  registration_instructions: (value) =>
    checkString("registration_instructions", "TournamentUpdate.registration_instructions", value, {
      multiline: true,
    }),
  external_registration_url: (value) =>
    checkString("external_registration_url", "TournamentUpdate.external_registration_url", value),
};

export function IdentitySection({
  detail,
  slug,
  onSaved,
  registry,
  suggestions,
}: {
  detail: TournamentDetail;
  slug: string;
  onSaved: () => void;
  registry: SaverRegistry;
  suggestions: SetupSuggestions;
}) {
  const { t } = useTranslation();
  const [values, setValues] = useState<Record<string, string>>({});
  const [coverTint, setCoverTint] = useState<CoverGround | null>(null);
  // the photo is sent the moment it is chosen, but the choice to wear it
  // saves with the section; held here so an upload need not reload the
  // section and drop what else is being edited
  const [hasCoverPhoto, setHasCoverPhoto] = useState(false);
  const [qualificationOpen, setQualificationOpen] = useState(true);
  const [qualificationCriteria, setQualificationCriteria] = useState("");
  const [dirty, setDirty] = useState(false);
  // null while the field follows the name; a string once the organizer has
  // typed or a stored code was loaded (spec tournament-admin, Tournament
  // short code)
  const [shortCode, setShortCode] = useState<string | null>(null);
  const validation = useFieldValidation();
  const fieldRefs = useRef<Record<string, HTMLInputElement | HTMLTextAreaElement | null>>({});

  // CITY and ADDRESS recall what this organizer has used before — the towns
  // they have held tournaments in, and the venues within them. Choosing sets
  // the value through the same path typing does, so the dirty flag and the
  // field's own validation behave identically either way.
  function recall(key: "city" | "address") {
    return (entry: { value: string }) => {
      setValues((current) => ({ ...current, [key]: entry.value }));
      setDirty(true);
      validation.clearIfValid(key, () => IDENTITY_TEXT_CHECKS[key]?.(entry.value) ?? null);
    };
  }
  const citySuggestions = useSuggestions(
    plainEntries(suggestions.cities),
    values.city ?? "",
    recall("city"),
  );
  const addressSuggestions = useSuggestions(
    plainEntries(suggestions.addresses),
    values.address ?? "",
    recall("address"),
  );
  // keyed by the field they belong to, so the input below asks for its own
  // rather than testing for each key in turn
  const RECALLED = { city: citySuggestions, address: addressSuggestions };
  const recalled = (key: string) =>
    key in RECALLED ? RECALLED[key as keyof typeof RECALLED] : null;

  const displayName = values.display_name ?? detail.display_name;
  const shortCodeValue = shortCodeShown(shortCode, displayName);

  function qualificationCriteriaCheck(): FieldErrorValue | null {
    if (!qualificationOpen && qualificationCriteria.trim() === "") {
      return {
        field: "qualification_criteria",
        code: "qualification_criteria_required",
        params: {},
      };
    }
    return checkString(
      "qualification_criteria",
      "TournamentUpdate.qualification_criteria",
      qualificationCriteria,
      { multiline: true },
    );
  }

  useEffect(() => {
    const next: Record<string, string> = {};
    for (const field of IDENTITY_FIELDS) {
      const value = detail[field.key];
      next[field.key] = value === null || value === undefined ? "" : String(value);
    }
    setValues(next);
    setShortCode(detail.short_code);
    setCoverTint(detail.cover_tint);
    setHasCoverPhoto(detail.has_cover_photo);
    setQualificationOpen(detail.qualification_open);
    setQualificationCriteria(detail.qualification_criteria ?? "");
    validation.clearAll();
    setDirty(false);
  }, [detail, validation.clearAll]);

  useSectionSaver(registry, "tournament", "identity", {
    pendingCount: dirty ? 1 : 0,
    touchesPrice: false,
    validate: () =>
      validation.validateAll([
        ...Object.entries(IDENTITY_TEXT_CHECKS).map(
          ([key, check]) =>
            () =>
              check(values[key] ?? ""),
        ),
        qualificationCriteriaCheck,
        () => shortCodeCheck(shortCodeValue),
      ]),
    focusFirstInvalid: () => {
      for (const [key, check] of Object.entries(IDENTITY_TEXT_CHECKS)) {
        if (check(values[key] ?? "")) {
          fieldRefs.current[key]?.focus();
          return;
        }
      }
      if (shortCodeCheck(shortCodeValue)) {
        fieldRefs.current.short_code?.focus();
        return;
      }
      if (qualificationCriteriaCheck()) fieldRefs.current.qualification_criteria?.focus();
    },
    flush: async () => {
      try {
        const patch: Record<string, unknown> = {};
        for (const field of IDENTITY_FIELDS) {
          const raw = values[field.key] ?? "";
          patch[field.key] = raw === "" ? null : raw;
        }
        patch.short_code = shortCodePatch(shortCode, displayName);
        patch.cover_tint = coverTint;
        patch.qualification_open = qualificationOpen;
        patch.qualification_criteria = qualificationOpen ? null : qualificationCriteria || null;
        await api.updateTournament(slug, patch);
        setDirty(false);
        return [{ change: "identity", section: "identity", error: null }];
      } catch (err) {
        const fieldErrors = apiErrors(err);
        validation.applyApiErrors(fieldErrors);
        const message = saveFailureMessage(err, fieldErrors, detail, t);
        return [{ change: "identity", section: "identity", error: message }];
      }
    },
  });

  function renderField(field: (typeof IDENTITY_FIELDS)[number]) {
    const check = IDENTITY_TEXT_CHECKS[field.key];
    const error = validation.errors[field.key];
    const suggest = recalled(field.key);
    return field.type === "textarea" ? (
      <label key={field.key} className="form-field">
        <span>
          {t(`param.${field.key}`)}
          {"hint" in field && <HelpHint text={t(field.hint)} />}
        </span>
        <textarea
          ref={(el) => {
            fieldRefs.current[field.key] = el;
          }}
          className={"markdown" in field && field.markdown ? "markdown-input" : undefined}
          value={values[field.key] ?? ""}
          onChange={(event) => {
            setValues({ ...values, [field.key]: event.target.value });
            setDirty(true);
            if (check) validation.clearIfValid(field.key, () => check(event.target.value));
          }}
          onBlur={(event) => {
            if (check) validation.touch(field.key, () => check(event.target.value));
          }}
          {...invalidProps(field.key, error)}
        />
        {"markdown" in field && field.markdown && (
          <span className="markdown-hint">{t("setup.identity.markdownHint")}</span>
        )}
        <FieldError field={field.key} error={error} />
      </label>
    ) : (
      <label key={field.key} className="form-field">
        <span>{t(`param.${field.key}`)}</span>
        {/* CITY and ADDRESS recall prior values; the anchor positions the
            list, and the combobox props ride on the same input */}
        <SuggestionAnchor active={suggest !== null}>
          <input
            ref={(el) => {
              fieldRefs.current[field.key] = el;
            }}
            type={field.type}
            value={values[field.key] ?? ""}
            onChange={(event) => {
              setValues({ ...values, [field.key]: event.target.value });
              setDirty(true);
              if (check) validation.clearIfValid(field.key, () => check(event.target.value));
            }}
            onBlur={(event) => {
              suggest?.close();
              if (check) validation.touch(field.key, () => check(event.target.value));
            }}
            {...(suggest ? suggest.inputProps : {})}
            {...invalidProps(field.key, error)}
          />
          {suggest && (
            <SuggestionList
              suggestions={suggest}
              label={t(`setup.suggestions.${field.key === "city" ? "cities" : "addresses"}`)}
            />
          )}
        </SuggestionAnchor>
        {"inlineMarkdown" in field && field.inlineMarkdown && (
          <span className="markdown-hint">{t("setup.inlineMarkdownHint")}</span>
        )}
        <FieldError field={field.key} error={error} />
      </label>
    );
  }

  return (
    <section className="rail-card">
      <div className="form-fields">{IDENTITY_RUN_1.map(renderField)}</div>
      <LogoControl slug={slug} hasLogo={detail.has_logo} onSaved={onSaved} />
      <CoverGroundField
        slug={slug}
        value={coverTint}
        followed={coverTintOf({ ...detail, cover_tint: null })}
        hasPhoto={hasCoverPhoto}
        onChange={(value) => {
          setCoverTint(value);
          setDirty(true);
        }}
        onPhotoStored={() => {
          setHasCoverPhoto(true);
          setCoverTint("photo");
          setDirty(true);
        }}
        onPhotoRemoved={() => {
          setHasCoverPhoto(false);
          // the server returned a cover that wore the photo to following the
          // logo; an unsaved choice of the photo goes back to what is stored
          if (coverTint === "photo") {
            setCoverTint(detail.cover_tint === "photo" ? null : detail.cover_tint);
          }
        }}
      />
      <ShortCodeField
        value={shortCodeValue}
        error={validation.errors.short_code}
        inputRef={(el) => {
          fieldRefs.current.short_code = el;
        }}
        onChange={(value) => {
          setShortCode(value);
          setDirty(true);
          validation.clearIfValid("short_code", () => shortCodeCheck(value));
        }}
        onBlur={(value) => validation.touch("short_code", () => shortCodeCheck(value))}
      />
      <div className="form-fields">{IDENTITY_RUN_2.map(renderField)}</div>
      <div className="form-field qualification-control">
        <span>{t("setup.identity.qualification")}</span>
        <label className="qualification-option">
          <input
            type="radio"
            name={`${slug}-qualification`}
            checked={qualificationOpen}
            onChange={() => {
              setQualificationOpen(true);
              setDirty(true);
            }}
          />
          {t("setup.identity.qualificationOpen")}
        </label>
        <label className="qualification-option">
          <input
            type="radio"
            name={`${slug}-qualification`}
            checked={!qualificationOpen}
            onChange={() => {
              setQualificationOpen(false);
              setDirty(true);
            }}
          />
          {t("setup.identity.qualificationRequired")}
        </label>
        {!qualificationOpen && (
          <label className="form-field">
            <span>
              {t("setup.identity.qualificationCriteria")}
              {/* where the disciplines carry conditions of their own, the
                  statement says so and points to them (spec tournament-admin) */}
              <HelpHint
                text={
                  detail.feature_qualification
                    ? `${t("setup.identity.qualificationCriteriaHint")} ${t("setup.identity.qualificationCriteriaHintByDiscipline")}`
                    : t("setup.identity.qualificationCriteriaHint")
                }
              />
            </span>
            <input
              ref={(el) => {
                fieldRefs.current.qualification_criteria = el;
              }}
              value={qualificationCriteria}
              onChange={(event) => {
                setQualificationCriteria(event.target.value);
                setDirty(true);
                validation.clearIfValid("qualification_criteria", qualificationCriteriaCheck);
              }}
              onBlur={() => validation.touch("qualification_criteria", qualificationCriteriaCheck)}
              {...invalidProps("qualification_criteria", validation.errors.qualification_criteria)}
            />
            <FieldError
              field="qualification_criteria"
              error={validation.errors.qualification_criteria}
            />
          </label>
        )}
      </div>
      <div className="form-fields">
        {/* The external address leads a fencer somewhere only where the
            organizer keeps the registrations; on a tournament Squire keeps it
            is shown to no one, so it is not offered. Its stored value still
            rides in the patch unchanged, and returns with the field when a
            draft is switched to manual (spec setup-navigation). */}
        {IDENTITY_RUN_3.filter(
          (field) =>
            field.key !== "external_registration_url" ||
            detail.registrations_kept_by === "organizer",
        ).map(renderField)}
      </div>
    </section>
  );
}

export function VsSeriesSection({ detail }: { detail: TournamentDetail }) {
  const { t } = useTranslation();

  return (
    <section className="rail-card">
      <h2>{t("setup.vsSeries.title")}</h2>
      <p className="rail-hint">{t("setup.vsSeries.prefix", { prefix: detail.vs_prefix })}</p>
    </section>
  );
}
