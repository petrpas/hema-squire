import { useEffect, useId, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";

import { type Country, countries, pickerSections } from "../countries";
import Flag from "../entrants/Flag";

/** One choosable row of the list: a country, or the entry stating none. */
type Entry = Country | null;

/** The open picker's content: a filter field and the countries beneath it,
 *  the empty entry first, then the leading five, a rule, and the rest (spec
 *  fencer-accounts, Nationality is chosen from a list of flags). The same
 *  content sits in a popup on a wide screen and on a step of its own on a
 *  narrow one; where it sits is the picker's business, not this list's.
 *
 *  Focus stays in the filter field; the active row is named by
 *  `aria-activedescendant`, as in the suggestion lists. */
export default function NationalityList({
  value,
  autoFocus,
  onChoose,
  onClose,
}: {
  /** the code currently held, marked as selected */
  value: string | null;
  /** focus the filter on arrival — on a wide screen only, where no on-screen
   *  keyboard rises over the list */
  autoFocus: boolean;
  onChoose: (code: string | null) => void;
  onClose: () => void;
}) {
  const { t, i18n } = useTranslation();
  const listId = useId();
  const [typed, setTyped] = useState("");
  const [active, setActive] = useState(-1);
  const all = useMemo(() => countries(i18n.language), [i18n.language]);
  const { leading, rest } = pickerSections(all, typed);
  const filtering = typed.trim() !== "";
  // the order arrows move through, the empty entry heading it unfiltered
  const entries: Entry[] = filtering ? rest : [null, ...leading, ...rest];

  useEffect(() => {
    if (active < 0) return;
    document.getElementById(`${listId}-${active}`)?.scrollIntoView?.({ block: "nearest" });
  }, [active, listId]);

  function onKeyDown(event: React.KeyboardEvent<HTMLInputElement>) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (entries.length === 0) return;
      const next = active + (event.key === "ArrowDown" ? 1 : -1);
      setActive(next < 0 ? entries.length - 1 : next >= entries.length ? 0 : next);
    } else if (event.key === "Enter") {
      // the form around the list must not submit on a choice
      event.preventDefault();
      const entry = entries[active];
      if (entry !== undefined) onChoose(entry?.code ?? null);
    } else if (event.key === "Escape") {
      // the list closes before anything it sits in does
      event.stopPropagation();
      onClose();
    }
  }

  function option(entry: Entry, index: number, { ruled = false } = {}) {
    const code = entry?.code ?? null;
    const classes = ["nat-option"];
    if (index === active) classes.push("is-active");
    // the rule between the leading five and the rest is drawn on the first of
    // the rest: a listbox holds options, and a separator is not one
    if (ruled) classes.push("nat-ruled");
    return (
      // biome-ignore lint/a11y/useFocusableInteractive: focus stays in the filter; the active option is named by aria-activedescendant
      <li
        key={code ?? "none"}
        id={`${listId}-${index}`}
        // biome-ignore lint/a11y/noNoninteractiveElementToInteractiveRole: li/option is the ARIA authoring practices' listbox
        role="option"
        aria-selected={code === value}
        className={classes.join(" ")}
        // cancelled so the click lands before the filter's blur closes the list
        onMouseDown={(event) => {
          event.preventDefault();
          onChoose(code);
        }}
      >
        {entry ? (
          <>
            <Flag country={entry.code} name={entry.name} />
            <span className="nat-option-name">{entry.name}</span>
          </>
        ) : (
          <span className="nat-option-none">{t("nationality.none")}</span>
        )}
      </li>
    );
  }

  return (
    <div className="nat-list">
      <input
        className="nat-filter"
        type="text"
        role="combobox"
        aria-expanded
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={active >= 0 ? `${listId}-${active}` : undefined}
        aria-label={t("nationality.filter")}
        placeholder={t("nationality.filter")}
        autoComplete="off"
        autoCapitalize="none"
        autoCorrect="off"
        spellCheck={false}
        value={typed}
        onChange={(event) => {
          setTyped(event.target.value);
          // a new filter starts the walk from its first match again
          setActive(event.target.value.trim() === "" ? -1 : 0);
        }}
        onKeyDown={onKeyDown}
        autoFocus={autoFocus}
      />
      {/* biome-ignore lint/a11y/noNoninteractiveElementToInteractiveRole: ul/listbox is the ARIA authoring practices' listbox */}
      <ul className="nat-options" id={listId} role="listbox" aria-label={t("nationality.label")}>
        {filtering ? (
          rest.map((entry, index) => option(entry, index))
        ) : (
          <>
            {option(null, 0)}
            {leading.map((entry, index) => option(entry, index + 1))}
            {rest.map((entry, index) =>
              option(entry, index + 1 + leading.length, { ruled: index === 0 }),
            )}
          </>
        )}
      </ul>
      {filtering && rest.length === 0 && <p className="nat-empty">{t("nationality.noMatch")}</p>}
    </div>
  );
}
