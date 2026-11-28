type Translate = (key: string, params?: Record<string, unknown>) => string;

/** The server's own refusals of a hand entry, in the organizer's words. A
 *  detail this does not know is reported as a plain refusal rather than as its
 *  own wire text.
 *
 *  An entry naming nothing is refused with the registration form's own reason,
 *  `nothing_selected` (design add-hand-entered-teams D2). Only the fencer's
 *  dialog can send one — a team entry always names its team — so it reads as
 *  the discipline that dialog asks for. */
export function refusalText(t: Translate, error: unknown): string {
  const detail = (error as { detail?: unknown })?.detail;
  if (detail === "nothing_selected") return t("manualEntry.refusal.no_disciplines");
  if (typeof detail === "string") {
    return t(`manualEntry.refusal.${detail}`, { defaultValue: t("manualEntry.refusal.failed") });
  }
  if (detail && typeof detail === "object") {
    const [reason] = Object.keys(detail as Record<string, unknown>);
    // the one refusal that names somebody: the fencer this address already
    // belongs to, registered here, so the organizer can find them
    if (reason === "already_registered") {
      const holder = (detail as { already_registered: { name: string; vs: number | null } })
        .already_registered;
      return t("manualEntry.refusal.already_registered", {
        name: holder.name,
        vs: holder.vs ?? "—",
      });
    }
    if (reason) {
      return t(`manualEntry.refusal.${reason}`, {
        defaultValue: t("manualEntry.refusal.failed"),
      });
    }
  }
  return t("manualEntry.refusal.failed");
}
