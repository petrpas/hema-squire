import { flagUrl, GREYSCALE_FLAGS } from "./flags";

/** The country's name in the given language, or its code where the runtime
 *  knows no name for it. */
export function countryName(country: string, language: string): string {
  try {
    return new Intl.DisplayNames([language], { type: "region" }).of(country) ?? country;
  } catch {
    return country;
  }
}

/** One national flag, named for hover and screen readers. The one drawing the
 *  roster, the results and the nationality picker share, so the three places
 *  the design system admits a flag draw the same thing (spec public-entrants,
 *  Nationality is stated as a flag). Nothing where Squire has no flag for
  the code, so the caller states it some other way. */
export default function Flag({ country, name }: { country: string; name: string }) {
  const url = flagUrl(country);
  if (!url) return null;
  const className = GREYSCALE_FLAGS.has(country.toUpperCase())
    ? "entrant-flag entrant-flag-mono"
    : "entrant-flag";
  return <img className={className} src={url} alt={name} title={name} />;
}
