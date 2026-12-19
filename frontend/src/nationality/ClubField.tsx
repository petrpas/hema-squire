import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { api } from "../api";
import SuggestionAnchor from "../SuggestionAnchor";
import SuggestionList from "../SuggestionList";
import { foldedSubstring, plainEntries } from "../suggestions";
import { useSuggestions } from "../useSuggestions";

/** Asked once per country for the life of the page: the list does not change
 *  between two fencers filling in the form, and a fencer switching countries
 *  back and forth should not ask again. */
const clubsByCountry = new Map<string, Promise<string[]>>();

function clubsOf(country: string): Promise<string[]> {
  let clubs = clubsByCountry.get(country);
  if (!clubs) {
    // a failed answer is no offer, and is asked again next time
    clubs = api.hrClubs(country).catch(() => {
      clubsByCountry.delete(country);
      return [];
    });
    clubsByCountry.set(country, clubs);
  }
  return clubs;
}

/** Forgets every asked list; for tests, which each stub their own answer. */
export function forgetClubs(): void {
  clubsByCountry.clear();
}

/** How many clubs are offered at once (spec fencer-accounts, The club field
 *  offers the clubs of the chosen country). */
const OFFERED = 8;

/** The club field of the account form and the Profile page: free text that,
 *  once a country is chosen, offers that country's clubs as the HEMA Ratings
 *  index spells them. A club the index does not know is kept as typed; the
 *  offer never corrects, completes or refuses. With no country, or none of its
 *  clubs in the index, it is a plain field. */
export default function ClubField({
  id,
  country,
  value,
  onChange,
}: {
  id: string;
  /** the alpha-2 code chosen beside it, or null */
  country: string | null;
  value: string;
  onChange: (club: string) => void;
}) {
  const { t } = useTranslation();
  const [clubs, setClubs] = useState<string[]>([]);

  useEffect(() => {
    setClubs([]);
    if (country === null) return;
    let current = true;
    void clubsOf(country).then((answer) => {
      // a country changed again before the answer came is not this field's
      if (current) setClubs(answer);
    });
    return () => {
      current = false;
    };
  }, [country]);

  const suggestions = useSuggestions(plainEntries(clubs), value, (entry) => onChange(entry.value), {
    match: foldedSubstring,
    limit: OFFERED,
  });

  return (
    <SuggestionAnchor active>
      <input
        id={id}
        name="club"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        onBlur={suggestions.close}
        {...suggestions.inputProps}
      />
      <SuggestionList suggestions={suggestions} label={t("club.offered")} />
    </SuggestionAnchor>
  );
}
