// @vitest-environment jsdom
import { act } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { type Account, ApiError, api, setToken } from "../../api";
import i18n from "../../i18n";
import { detailApi, mount, mounted, settle } from "../../publicDetailFixture";
import { sheetPhoto } from "../../routes";
import { signOut } from "../../session";
import * as photo from "./photo";
import { type SheetPool, sheetApi } from "./sheetApi";

// What a pool sheet's code opens (spec floor-sheet-photo, The volunteer sends
// the photo and is done).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT("en");
const KEY = "12.abc";
const POOL: SheetPool = {
  tournament: "Cup",
  language: "en",
  discipline: "Sabre",
  pool: 3,
  closed: false,
};
const SCALED = new Blob(["scaled"], { type: "image/jpeg" });

beforeEach(() => {
  vi.restoreAllMocks();
  detailApi();
  vi.spyOn(photo, "prepared").mockResolvedValue(SCALED);
});

afterEach(() => {
  mounted.host?.remove();
  mounted.host = null;
});

async function scan(answer: SheetPool | Error = POOL): Promise<HTMLElement> {
  const read = vi.spyOn(sheetApi, "pool");
  if (answer instanceof Error) read.mockRejectedValue(answer);
  else read.mockResolvedValue(answer);
  const host = mount(sheetPhoto(KEY));
  await settle();
  return host;
}

const pickers = (host: HTMLElement) => [
  ...host.querySelectorAll<HTMLInputElement>('.sheet-photo input[type="file"]'),
];

async function send(host: HTMLElement, picker = 0) {
  const input = pickers(host)[picker];
  if (!input) throw new Error("no photo is offered");
  Object.defineProperty(input, "files", { value: [new File(["x"], "a.jpg")], configurable: true });
  await act(async () => {
    input.dispatchEvent(new Event("change", { bubbles: true }));
  });
  await settle();
}

const alert = (host: HTMLElement) => host.querySelector("[role=alert]")?.textContent;

describe("a scanned sheet", () => {
  it("names its pool and offers the camera and the album, without an account", async () => {
    const host = await scan();

    expect(host.querySelector(".sheet-photo")?.textContent).toContain("Cup");
    expect(host.querySelector(".sheet-photo h2")?.textContent).toBe(
      `Sabre · ${t("floor.pools.pool", { number: 3 })}`,
    );
    expect(pickers(host).map((input) => input.getAttribute("capture"))).toEqual([
      "environment",
      null,
    ]);
  });

  it("offers no photo once the pools are closed", async () => {
    const host = await scan({ ...POOL, closed: true });

    expect(host.textContent).toContain(t("floor.sheet.closed"));
    expect(pickers(host)).toEqual([]);
  });

  it("is told apart as no longer valid from a page that did not load", async () => {
    const dead = await scan(new ApiError(410, "sheet_not_valid"));
    expect(dead.textContent).toContain(t("floor.sheet.invalid"));
    dead.remove();

    const offline = await scan(new TypeError("offline"));
    expect(offline.textContent).toContain(t("floor.sheet.failed"));
  });
});

describe("the page's language", () => {
  const cs = i18n.getFixedT("cs");
  const title = (host: HTMLElement) => host.querySelector(".sheet-photo h2")?.textContent;

  afterEach(async () => {
    setToken(null);
    await i18n.changeLanguage("en");
  });

  it("is the tournament's without an account, and English again elsewhere", async () => {
    const host = await scan({ ...POOL, language: "cs" });
    expect(title(host)).toBe(`Sabre · ${cs("floor.pools.pool", { number: 3 })}`);

    await act(async () => host.querySelector<HTMLAnchorElement>('a[href="/"]')?.click());
    await settle();

    expect(host.querySelector(".sheet-photo")).toBeNull();
    expect(i18n.language).toBe("en");
  });

  it("is the account's own for one who is signed in", async () => {
    setToken("held");
    vi.spyOn(api, "account").mockResolvedValue({ language: "cs" } as Account);
    vi.spyOn(api, "myTournaments").mockResolvedValue([]);

    const host = await scan({ ...POOL, language: "en" });

    expect(title(host)).toBe(`Sabre · ${cs("floor.pools.pool", { number: 3 })}`);
  });

  it("is the tournament's where the held credential turns out refused", async () => {
    setToken("stale");
    vi.spyOn(api, "account").mockImplementation(async () => {
      signOut();
      throw new ApiError(401, "x");
    });

    const host = await scan({ ...POOL, language: "cs" });

    expect(title(host)).toBe(`Sabre · ${cs("floor.pools.pool", { number: 3 })}`);
  });
});

describe("sending the photo", () => {
  it("sends the prepared photo and asks for the paper, with nothing to wait for", async () => {
    const sent = vi.spyOn(sheetApi, "send").mockResolvedValue(undefined);
    const host = await scan();

    await send(host, 1);

    expect(sent).toHaveBeenCalledWith(KEY, SCALED);
    expect(host.querySelector("[role=status]")?.textContent).toBe(t("floor.sheet.sent"));
    expect(pickers(host)).toEqual([]);
  });

  it.each([
    [new ApiError(409, "photo_no_code"), "photo_no_code"],
    [new ApiError(409, "photo_other_sheet"), "photo_other_sheet"],
    [new ApiError(409, "photo_too_large"), "photo_too_large"],
    [new ApiError(429, "photo_day_limit"), "photo_day_limit"],
    // the address's limit answers without a detail
    [new ApiError(429, undefined), "too_often"],
    [new TypeError("offline"), "failed"],
    [new ApiError(500, null), "failed"],
  ])("says what to do about a refusal, and lets another be sent: %s", async (error, code) => {
    vi.spyOn(sheetApi, "send").mockRejectedValue(error);
    const host = await scan();

    await send(host);

    expect(i18n.exists(`floor.sheet.refusals.${code}`)).toBe(true);
    expect(alert(host)).toBe(t(`floor.sheet.refusals.${code}`));
    expect(pickers(host)).toHaveLength(2);
  });

  it("names both pools where the photo shows another one's sheet", async () => {
    vi.spyOn(sheetApi, "send").mockRejectedValue(
      new ApiError(409, { reason: "photo_other_pool", items: { discipline: "Sabre", pool: 4 } }),
    );
    const host = await scan();

    await send(host);

    expect(alert(host)).toBe(
      t("floor.sheet.refusals.photo_other_pool", { discipline: "Sabre", shown: 4, pool: 3 }),
    );
  });

  it("refuses a file that is no picture without sending it", async () => {
    vi.spyOn(photo, "prepared").mockResolvedValue(null);
    const sent = vi.spyOn(sheetApi, "send");
    const host = await scan();

    await send(host);

    expect(alert(host)).toBe(t("floor.sheet.refusals.photo_not_an_image"));
    expect(sent).not.toHaveBeenCalled();
  });

  it("follows the pools closing, or the draw reopening, while the page was open", async () => {
    const refuse = vi.spyOn(sheetApi, "send").mockRejectedValue(new ApiError(409, "pools_closed"));
    const host = await scan();
    await send(host);
    expect(host.textContent).toContain(t("floor.sheet.closed"));
    host.remove();

    refuse.mockRejectedValue(new ApiError(410, "sheet_not_valid"));
    const other = await scan();
    await send(other);
    expect(other.textContent).toContain(t("floor.sheet.invalid"));
  });
});

it("a photo is scaled down to what is read from it, and never up", () => {
  expect(photo.sentSize(3000, 4000)).toEqual([1932, photo.MAX_EDGE]);
  expect(photo.sentSize(900, 1200)).toEqual([900, 1200]);
});
