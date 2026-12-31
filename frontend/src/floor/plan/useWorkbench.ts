import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { ApiError } from "../../api";
import {
  type PinnedK,
  planApi,
  type Skeleton,
  type SkeletonDay,
  type SkeletonIn,
  type Variant,
  type Variants,
} from "../floorApi";
import { type FieldErrors, fieldErrors } from "../setup/shared";
import { refusalTexts, skeletonErrors } from "./refusals";
import type { VariantsState } from "./VariantsSection";

/** How a save of the skeleton ended (design fix-plan-leave-dialog D2):
 *  "refused" with each reason as a sentence, "failed" without any. */
export type SaveOutcome = { kind: "stored" | "failed" } | { kind: "refused"; reasons: string[] };

export interface WorkbenchState extends VariantsState {
  /** the skeleton as stored, or the offered default; null while loading */
  stored: Skeleton | null;
  /** every day's skeleton as edited */
  draft: SkeletonDay[];
  setDay: (index: number, day: SkeletonDay) => void;
  /** the draft's pinned pool counts, part of it as the skeleton is (spec
   *  floor-plan, Decisions are pinned and unpinned) */
  k: PinnedK;
  /** pins a discipline's pool count, or leaves it to the planner with null */
  setK: (discipline: number, k: number | null) => void;
  /** stores the draft without planning; a refusal's reasons also stand at
   *  the fields */
  save: () => Promise<SaveOutcome>;
  /** re-planning from the published version (spec floor-plan, Re-planning
   *  is asked for and never automatic) */
  replan: () => Promise<void>;
  dirty: boolean;
  /** the last refused save's field errors, by `<day>.segments.…` */
  errors: FieldErrors;
  /** the drawn variants were computed from an earlier skeleton */
  stale: boolean;
  /** the last ask or save was refused: "refused" an ask's save,
   *  "refusedSave" a save alone, "incomplete" the skeleton */
  refusal: "refused" | "refusedSave" | "incomplete" | null;
}

function sent(days: SkeletonDay[], k: PinnedK): SkeletonIn {
  const ordered = Object.fromEntries(Object.entries(k).sort(([a], [b]) => Number(a) - Number(b)));
  return { days: days.map((day) => ({ date: day.date, segments: day.segments })), k: ordered };
}

/** Whether asking was refused because the stored skeleton is incomplete;
 *  its codes come back with the plan state, which is read again. */
function incomplete(error: unknown): boolean {
  if (!(error instanceof ApiError) || error.status !== 409) return false;
  const detail = error.detail;
  return (
    typeof detail === "object" &&
    detail !== null &&
    "reason" in detail &&
    detail.reason === "skeleton_incomplete"
  );
}

/** The Plan tab's work on the skeleton and its variants (design
 *  add-plan-workbench D5): the skeleton loaded and held as a draft, its
 *  dirtiness reported to the console's leave guard, and asking, which sends
 *  the draft so it is saved before anything is planned (D2). Without a
 *  schedule there is no skeleton, and asking sends none. */
export function useWorkbench({
  slug,
  planSchedule,
  onDirty,
  onSaved,
  onAsked,
}: {
  slug: string;
  planSchedule: boolean;
  onDirty: (dirty: boolean) => void;
  /** something was stored: the plan state and the badges are read again */
  onSaved: () => void;
  /** variants came back: the tab row shows the first */
  onAsked?: () => void;
}): WorkbenchState {
  const { t } = useTranslation();
  const [stored, setStored] = useState<Skeleton | null>(null);
  const [draft, setDraft] = useState<SkeletonDay[]>([]);
  const [draftK, setDraftK] = useState<PinnedK>({});
  const [found, setFound] = useState<Variants | null>(null);
  const [askedFrom, setAskedFrom] = useState<string | null>(null);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [refusal, setRefusal] = useState<WorkbenchState["refusal"]>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  const load = useCallback(async (): Promise<Skeleton> => {
    const loaded = await planApi.skeleton(slug);
    setStored(loaded);
    setDraft(loaded.days);
    setDraftK(loaded.k);
    return loaded;
  }, [slug]);

  useEffect(() => {
    if (planSchedule) load().catch(() => setFailed(true));
  }, [planSchedule, load]);

  const shown = JSON.stringify(sent(draft, draftK));
  const dirty = stored !== null && shown !== JSON.stringify(sent(stored.days, stored.k));
  useEffect(() => onDirty(dirty), [dirty, onDirty]);
  // the tab leaving the page holds no unsaved change any more
  useEffect(() => () => onDirty(false), [onDirty]);

  async function ask() {
    setBusy(true);
    setFailed(false);
    setRefusal(null);
    try {
      const answer = await planApi.variants(slug, planSchedule ? sent(draft, draftK) : undefined);
      setFound(answer);
      setErrors({});
      // the save gave new segments their ids, which the variants name
      if (planSchedule) {
        const loaded = await load();
        setAskedFrom(JSON.stringify(sent(loaded.days, loaded.k)));
      }
      onSaved();
      onAsked?.();
    } catch (error) {
      const fields = fieldErrors(error);
      if (fields !== null) {
        // nothing stored, nothing planned; the variants drawn stay
        setErrors(skeletonErrors(fields));
        setRefusal("refused");
      } else if (incomplete(error)) {
        // the skeleton was stored and is incomplete: named beside its rows
        setErrors({});
        setRefusal("incomplete");
        await load();
        onSaved();
      } else {
        setFailed(true);
      }
    } finally {
      setBusy(false);
    }
  }

  async function save(): Promise<SaveOutcome> {
    setBusy(true);
    setFailed(false);
    setRefusal(null);
    try {
      await planApi.saveSkeleton(slug, sent(draft, draftK));
      setErrors({});
      // stored from here on: where reading it back fails, the draft is what
      // the server holds, new segments only lacking their ids until the next
      // load
      await load().catch(() =>
        setStored((was) => was && { ...was, stored: true, days: draft, k: draftK }),
      );
      onSaved();
      return { kind: "stored" };
    } catch (error) {
      const fields = fieldErrors(error);
      if (fields === null) {
        setFailed(true);
        return { kind: "failed" };
      }
      const refused = skeletonErrors(fields);
      setErrors(refused);
      setRefusal("refusedSave");
      return { kind: "refused", reasons: refusalTexts(t, refused, draft) };
    } finally {
      setBusy(false);
    }
  }

  async function replan() {
    setBusy(true);
    setFailed(false);
    try {
      setFound(await planApi.replan(slug));
      setAskedFrom(shown);
      onSaved();
      onAsked?.();
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  async function choose(variant: Variant) {
    setBusy(true);
    try {
      await planApi.choose(slug, variant.key);
      onSaved();
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return {
    found,
    busy,
    failed,
    ask,
    save,
    replan,
    choose,
    stored,
    draft,
    setDay: (index, day) => setDraft(draft.map((d, i) => (i === index ? day : d))),
    k: draftK,
    setK: (discipline, k) => {
      const { [String(discipline)]: _, ...rest } = draftK;
      setDraftK(k === null ? rest : { ...rest, [String(discipline)]: k });
    },
    dirty,
    errors,
    stale: found !== null && askedFrom !== null && askedFrom !== shown,
    refusal,
  };
}
