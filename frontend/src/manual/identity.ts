import { checkNumeric, checkString } from "../validation";

/** Who the hand entry names, as typed: the person who registered. */
export interface Identity {
  name: string;
  nationality: string;
  club: string;
  hrId: string;
  email: string;
  /** The registration moment, as a `datetime-local` value in the tournament's
   *  own zone. */
  registeredAt: string;
}

/** The checks the client can make on the typed identity, by field: they only
 *  spare a round trip, the server deciding acceptance (design D5). */
export function identityChecks(identity: Identity) {
  return {
    name: () => checkString("name", "ManualEntryIn.name", identity.name, { required: true }),
    nationality: () =>
      checkString("nationality", "ManualEntryIn.nationality", identity.nationality),
    club: () => checkString("club", "ManualEntryIn.club", identity.club),
    hr_id: () => checkNumeric("hr_id", "ManualEntryIn.hr_id", identity.hrId),
  };
}
