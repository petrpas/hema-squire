import { useCallback, useEffect, useState } from "react";

import { ApiError } from "../../api";
import {
  planApi,
  type Skeleton,
  type SkeletonDay,
  type SkeletonDayIn,
  type Variant,
  type Variants,
} from "../floorApi";
import { type FieldErrors, fieldErrors } from "../setup/shared";
import type { VariantsState } from "./VariantsSection";

export interface WorkbenchState extends VariantsState {
  /** the skeleton as stored, or the offered default; null while loading */
  stored: Skeleton | null;
  /** every day's skeleton as edited */
  draft: SkeletonDay[];
  setDay: (index: number, day: SkeletonDay) => void;
  /** stores the draft without planning; false where the save was refused,
   *  its reasons then standing at the fields */
  save: () => Promise<boolean>;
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

function sent(days: SkeletonDay[]): SkeletonDayIn[] {
  return days.map((day) => ({ date: day.date, segments: day.segments }));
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
  const [stored, setStored] = useState<Skeleton | null>(null);
  const [draft, setDraft] = useState<SkeletonDay[]>([]);
  const [found, setFound] = useState<Variants | null>(null);
  const [askedFrom, setAskedFrom] = useState<string | null>(null);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [refusal, setRefusal] = useState<WorkbenchState["refusal"]>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  const load = useCallback(async (): Promise<SkeletonDay[]> => {
    const loaded = await planApi.skeleton(slug);
    setStored(loaded);
    setDraft(loaded.days);
    return loaded.days;
  }, [slug]);

  useEffect(() => {
    if (planSchedule) load().catch(() => setFailed(true));
  }, [planSchedule, load]);

  const shown = JSON.stringify(sent(draft));
  const dirty = stored !== null && shown !== JSON.stringify(sent(stored.days));
  useEffect(() => onDirty(dirty), [dirty, onDirty]);
  // the tab leaving the page holds no unsaved change any more
  useEffect(() => () => onDirty(false), [onDirty]);

  async function ask() {
    setBusy(true);
    setFailed(false);
    setRefusal(null);
    try {
      const answer = await planApi.variants(slug, planSchedule ? sent(draft) : undefined);
      setFound(answer);
      setErrors({});
      // the save gave new segments their ids, which the variants name
      if (planSchedule) setAskedFrom(JSON.stringify(sent(await load())));
      onSaved();
      onAsked?.();
    } catch (error) {
      const fields = fieldErrors(error);
      if (fields !== null) {
        // nothing stored, nothing planned; the variants drawn stay
        setErrors(fields);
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

  async function save(): Promise<boolean> {
    setBusy(true);
    setFailed(false);
    setRefusal(null);
    try {
      await planApi.saveSkeleton(slug, sent(draft));
      setErrors({});
      await load();
      onSaved();
      return true;
    } catch (error) {
      const fields = fieldErrors(error);
      if (fields !== null) {
        setErrors(fields);
        setRefusal("refusedSave");
      } else {
        setFailed(true);
      }
      return false;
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
    dirty,
    errors,
    stale: found !== null && askedFrom !== null && askedFrom !== shown,
    refusal,
  };
}
