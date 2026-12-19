import { useTranslation } from "react-i18next";

import Flag, { countryName } from "./Flag";
import { flagUrl } from "./flags";

/** A roster's Nat. cell: a country the server could read is drawn as its
 *  flag, named in the page's language for hover and screen readers; a
 *  nationality no country is read from is stated as written (spec
 *  public-entrants, Nationality is stated as a flag). */
export default function NationalityCell({
  nationality,
  country,
}: {
  nationality: string | null;
  country: string | null;
}) {
  const { i18n } = useTranslation();
  if (!country || !flagUrl(country)) return <td className="col-nat">{nationality}</td>;
  return (
    <td className="col-nat">
      <Flag country={country} name={countryName(country, i18n.language)} />
    </td>
  );
}
