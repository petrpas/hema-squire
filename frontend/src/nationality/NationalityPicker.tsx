import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { COUNTRY_CODES } from "../countries";
import Flag, { countryName } from "../entrants/Flag";
import ScreenStep from "../ScreenStep";
import { useWideViewport } from "../useWideViewport";
import NationalityList from "./NationalityList";

/** The nationality field of the account form and the Profile page: a country
 *  chosen from a list drawn with flags, never typed (spec fencer-accounts,
 *  Nationality is chosen from a list of flags). A native `<select>` cannot
 *  draw a picture in an option, so this is a button opening a listbox.
 *
 *  Closed it shows the flag and the code, which is what fits beside the club
 *  on one row of a 22rem card. A value no country is read from — an older
 *  spelling stored before the picker — is stated as written and kept until
 *  something is chosen. Open, the list hangs beneath the button on a wide
 *  screen and takes a step of its own on a narrow one, as the HR search
 *  does. */
export default function NationalityPicker({
  id,
  label,
  value,
  onChange,
}: {
  /** the button's id, for the `<label htmlFor>` beside it */
  id: string;
  /** the field's name, which the button's accessible name leads with */
  label: string;
  /** an alpha-2 code, a spelling no country is read from, or nothing */
  value: string | null;
  onChange: (code: string | null) => void;
}) {
  const { t, i18n } = useTranslation();
  const wide = useWideViewport();
  const [open, setOpen] = useState(false);
  const trigger = useRef<HTMLButtonElement>(null);
  const code = value !== null && COUNTRY_CODES.includes(value) ? value : null;
  const name = code ? countryName(code, i18n.language) : null;

  function close() {
    setOpen(false);
    trigger.current?.focus();
  }

  function choose(chosen: string | null) {
    onChange(chosen);
    close();
  }

  const list = <NationalityList value={code} autoFocus={wide} onChoose={choose} onClose={close} />;

  return (
    // biome-ignore lint/a11y/noStaticElementInteractions: the keydown catches Escape bubbling from the open list's own controls, so it closes the list before the form
    <div
      className="nat-picker"
      onKeyDown={(event) => {
        if (open && event.key === "Escape") {
          event.stopPropagation();
          close();
        }
      }}
      onBlur={(event) => {
        // a click outside closes the popup; a move within it does not
        if (wide && open && !event.currentTarget.contains(event.relatedTarget)) setOpen(false);
      }}
    >
      <button
        id={id}
        ref={trigger}
        type="button"
        className="nat-trigger"
        aria-haspopup="listbox"
        aria-expanded={open}
        // the field and what it holds, as a select would announce them
        aria-label={`${label}: ${name ?? value ?? t("nationality.none")}`}
        onClick={() => setOpen(!open)}
      >
        {code && name ? (
          <>
            <Flag country={code} name={name} />
            <span className="nat-trigger-code">{code}</span>
          </>
        ) : (
          <span className="nat-trigger-text">{value ?? "—"}</span>
        )}
      </button>
      {open &&
        (wide ? (
          <div className="nat-popup">{list}</div>
        ) : (
          <ScreenStep
            title={t("nationality.label")}
            backLabel={t("signup.hr.stepBack")}
            onBack={close}
          >
            {list}
          </ScreenStep>
        ))}
    </div>
  );
}
