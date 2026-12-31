import type { TFunction } from "i18next";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { ApiError } from "../../api";
import PrivacyNotice from "../../PrivacyNotice";
import { prepared } from "./photo";
import { type SheetPool, sheetApi } from "./sheetApi";

/** Why the photo was not taken in, and what to do about it. */
function refusal(t: TFunction, error: unknown, pool: SheetPool): string {
  const text = (code: string, values: Record<string, unknown> = {}) =>
    t(`floor.sheet.refusals.${code}`, {
      defaultValue: t("floor.sheet.refusals.failed"),
      ...values,
    });
  if (!(error instanceof ApiError)) return text("failed");
  const { detail } = error;
  if (typeof detail === "string") return text(detail);
  if (error.status === 429) return text("too_often");
  if (typeof detail === "object" && detail !== null && "reason" in detail && "items" in detail) {
    const shown = detail.items as { discipline?: string; pool?: number };
    return text(String(detail.reason), {
      discipline: shown.discipline,
      shown: shown.pool,
      pool: pool.pool,
    });
  }
  return text("failed");
}

/** Take a photo or choose one: it is sent at once, checked while the paper is
 *  still in hand, and read later without the volunteer (spec
 *  floor-sheet-photo, The volunteer sends the photo and is done). */
export function SendPhoto({
  sheetKey,
  pool,
  onClosed,
  onInvalid,
}: {
  sheetKey: string;
  pool: SheetPool;
  onClosed: () => void;
  onInvalid: () => void;
}) {
  const { t } = useTranslation();
  const camera = useRef<HTMLInputElement>(null);
  const album = useRef<HTMLInputElement>(null);
  const [state, setState] = useState<"asking" | "sending" | "sent">("asking");
  const [refused, setRefused] = useState<string | null>(null);

  async function send(file: File) {
    setRefused(null);
    setState("sending");
    try {
      const photo = await prepared(file);
      if (photo === null) throw new ApiError(409, "photo_not_an_image");
      await sheetApi.send(sheetKey, photo);
      setState("sent");
    } catch (error) {
      if (error instanceof ApiError && error.detail === "pools_closed") return onClosed();
      if (error instanceof ApiError && error.status === 410) return onInvalid();
      setRefused(refusal(t, error, pool));
      setState("asking");
    }
  }

  if (state === "sent") {
    return (
      <>
        <p role="status" className="sheet-photo-sent">
          {t("floor.sheet.sent")}
        </p>
        <button type="button" className="secondary" onClick={() => setState("asking")}>
          {t("floor.sheet.again")}
        </button>
      </>
    );
  }

  const picker = (ref: typeof camera, capture?: "environment") => (
    <input
      ref={ref}
      type="file"
      accept="image/*"
      capture={capture}
      hidden
      onChange={(event) => {
        const file = event.target.files?.[0];
        event.target.value = "";
        if (file) void send(file);
      }}
    />
  );

  return (
    <>
      <p>{t("floor.sheet.howTo")}</p>
      {refused !== null && (
        <p className="floor-missing" role="alert">
          {refused}
        </p>
      )}
      {/* two, since a phone offers its camera or its album, seldom both */}
      {picker(camera, "environment")}
      {picker(album)}
      <button
        type="button"
        className="btn-primary"
        disabled={state === "sending"}
        onClick={() => camera.current?.click()}
      >
        {t(state === "sending" ? "floor.sheet.sending" : "floor.sheet.take")}
      </button>
      <button
        type="button"
        className="secondary"
        disabled={state === "sending"}
        onClick={() => album.current?.click()}
      >
        {t("floor.sheet.choose")}
      </button>
      <PrivacyNotice />
    </>
  );
}
