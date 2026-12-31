import { request } from "../../api";

/** What a sheet's code tells: the pool, and never who fences in it (spec
 *  floor-sheet-photo, The code takes photos in and nothing else). */
export interface SheetPool {
  tournament: string;
  /** The tournament's communication language. */
  language: string;
  discipline: string;
  pool: number;
  /** The discipline's pools are closed, and no photo is taken in. */
  closed: boolean;
}

/** The key travels in a header: in the address it would land in access logs. */
const holding = (key: string) => ({ "X-Floor-Sheet-Key": key });

export const sheetApi = {
  pool: (key: string) => request<SheetPool>("/api/floor/sheet", { headers: holding(key) }),
  send: (key: string, photo: Blob) =>
    request<void>("/api/floor/sheet", {
      method: "POST",
      headers: { ...holding(key), "Content-Type": "image/jpeg" },
      body: photo,
    }),
};
