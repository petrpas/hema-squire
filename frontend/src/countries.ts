import { foldName, nameMatches } from "./nameSearch";

/** Every country of ISO 3166-1, by its alpha-2 code: the list the nationality
 *  picker offers and the server accepts (`app.hr_index.iso_alpha2`, which reads
 *  pycountry's copy of the same standard). Names are not kept here; the
 *  runtime supplies them in whatever language the form is in. */
export const COUNTRY_CODES: readonly string[] = [
  "AD",
  "AE",
  "AF",
  "AG",
  "AI",
  "AL",
  "AM",
  "AO",
  "AQ",
  "AR",
  "AS",
  "AT",
  "AU",
  "AW",
  "AX",
  "AZ",
  "BA",
  "BB",
  "BD",
  "BE",
  "BF",
  "BG",
  "BH",
  "BI",
  "BJ",
  "BL",
  "BM",
  "BN",
  "BO",
  "BQ",
  "BR",
  "BS",
  "BT",
  "BV",
  "BW",
  "BY",
  "BZ",
  "CA",
  "CC",
  "CD",
  "CF",
  "CG",
  "CH",
  "CI",
  "CK",
  "CL",
  "CM",
  "CN",
  "CO",
  "CR",
  "CU",
  "CV",
  "CW",
  "CX",
  "CY",
  "CZ",
  "DE",
  "DJ",
  "DK",
  "DM",
  "DO",
  "DZ",
  "EC",
  "EE",
  "EG",
  "EH",
  "ER",
  "ES",
  "ET",
  "FI",
  "FJ",
  "FK",
  "FM",
  "FO",
  "FR",
  "GA",
  "GB",
  "GD",
  "GE",
  "GF",
  "GG",
  "GH",
  "GI",
  "GL",
  "GM",
  "GN",
  "GP",
  "GQ",
  "GR",
  "GS",
  "GT",
  "GU",
  "GW",
  "GY",
  "HK",
  "HM",
  "HN",
  "HR",
  "HT",
  "HU",
  "ID",
  "IE",
  "IL",
  "IM",
  "IN",
  "IO",
  "IQ",
  "IR",
  "IS",
  "IT",
  "JE",
  "JM",
  "JO",
  "JP",
  "KE",
  "KG",
  "KH",
  "KI",
  "KM",
  "KN",
  "KP",
  "KR",
  "KW",
  "KY",
  "KZ",
  "LA",
  "LB",
  "LC",
  "LI",
  "LK",
  "LR",
  "LS",
  "LT",
  "LU",
  "LV",
  "LY",
  "MA",
  "MC",
  "MD",
  "ME",
  "MF",
  "MG",
  "MH",
  "MK",
  "ML",
  "MM",
  "MN",
  "MO",
  "MP",
  "MQ",
  "MR",
  "MS",
  "MT",
  "MU",
  "MV",
  "MW",
  "MX",
  "MY",
  "MZ",
  "NA",
  "NC",
  "NE",
  "NF",
  "NG",
  "NI",
  "NL",
  "NO",
  "NP",
  "NR",
  "NU",
  "NZ",
  "OM",
  "PA",
  "PE",
  "PF",
  "PG",
  "PH",
  "PK",
  "PL",
  "PM",
  "PN",
  "PR",
  "PS",
  "PT",
  "PW",
  "PY",
  "QA",
  "RE",
  "RO",
  "RS",
  "RU",
  "RW",
  "SA",
  "SB",
  "SC",
  "SD",
  "SE",
  "SG",
  "SH",
  "SI",
  "SJ",
  "SK",
  "SL",
  "SM",
  "SN",
  "SO",
  "SR",
  "SS",
  "ST",
  "SV",
  "SX",
  "SY",
  "SZ",
  "TC",
  "TD",
  "TF",
  "TG",
  "TH",
  "TJ",
  "TK",
  "TL",
  "TM",
  "TN",
  "TO",
  "TR",
  "TT",
  "TV",
  "TW",
  "TZ",
  "UA",
  "UG",
  "UM",
  "US",
  "UY",
  "UZ",
  "VA",
  "VC",
  "VE",
  "VG",
  "VI",
  "VN",
  "VU",
  "WF",
  "WS",
  "YE",
  "YT",
  "ZA",
  "ZM",
  "ZW",
];

/** The countries listed first, above a rule, in this order: where most of
 *  Squire's fencers come from (spec fencer-accounts, Nationality is chosen from
 *  a list of flags). */
export const LEADING_COUNTRIES: readonly string[] = ["CZ", "SK", "DE", "PL", "AT"];

/** A region's name in one language, or the code where the runtime knows none. */
function regionName(code: string, language: string): string {
  try {
    return new Intl.DisplayNames([language], { type: "region" }).of(code) ?? code;
  } catch {
    return code;
  }
}

export interface Country {
  code: string;
  /** in the form's language */
  name: string;
  /** in English, so a fencer may type the name they know from elsewhere */
  englishName: string;
}

/** Every country, named in `language`, ordered by that language's collation. */
export function countries(language: string): Country[] {
  const collator = new Intl.Collator(language);
  return COUNTRY_CODES.map((code) => ({
    code,
    name: regionName(code, language),
    englishName: regionName(code, "en"),
  })).sort((a, b) => collator.compare(a.name, b.name));
}

/** Whether a country answers what was typed into the picker's filter: the
 *  start of a word of its name, in the form's language or in English, or its
 *  code — case and diacritics disregarded. */
export function countryMatches(country: Country, typed: string): boolean {
  const needle = typed.trim();
  if (needle === "") return true;
  return (
    country.code.toLowerCase() === needle.toLowerCase() ||
    nameMatches(country.name, needle) ||
    nameMatches(country.englishName, needle)
  );
}

/** How closely a match answers the typed text: its code exactly, then a name
 *  that begins with it, then a later word of a name. "pol" is Poland before it
 *  is French Polynesia. */
function closeness(country: Country, typed: string): number {
  const needle = foldName(typed.trim());
  if (country.code.toLowerCase() === needle) return 0;
  if (foldName(country.name).startsWith(needle) || foldName(country.englishName).startsWith(needle))
    return 1;
  return 2;
}

/** The list as the picker shows it. Unfiltered: the leading five, then the
 *  rest. Filtered: one list of what matches, the rule gone — the closest
 *  first, alphabetical within each degree. */
export function pickerSections(
  all: Country[],
  typed: string,
): { leading: Country[]; rest: Country[] } {
  if (typed.trim() !== "") {
    const matches = all.filter((country) => countryMatches(country, typed));
    // a stable sort keeps the language's alphabetical order within each degree
    return {
      leading: [],
      rest: matches.sort((a, b) => closeness(a, typed) - closeness(b, typed)),
    };
  }
  const byCode = new Map(all.map((country) => [country.code, country]));
  const leading = LEADING_COUNTRIES.flatMap((code) => {
    const country = byCode.get(code);
    return country ? [country] : [];
  });
  return { leading, rest: all.filter((country) => !LEADING_COUNTRIES.includes(country.code)) };
}
