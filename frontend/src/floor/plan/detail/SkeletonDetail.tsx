import { IconArrowLeft, IconArrowRight, IconTrash } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";

import type { FloorDiscipline, FloorPiste, FloorSegment } from "../../floorApi";
import { FieldNote, useKeyList } from "../../setup/shared";
import { settledLength, withLane, withoutLane } from "../skeleton/skeleton";
import { LaneCard } from "./LaneCard";
import { LengthWindow } from "./LengthWindow";

/** The selected segment's detail on the Kostra tab (spec floor-plan, The
 *  skeleton is edited on the Kostra tab): its name, its place in the order,
 *  its length and window, and its lanes as cards. */
export function SkeletonDetail({
  segment,
  number,
  count,
  disciplines,
  takesFrom,
  pistes,
  tone,
  errorAt,
  onChange,
  onMove,
  onRemove,
}: {
  segment: FloorSegment;
  number: number;
  count: number;
  disciplines: FloorDiscipline[];
  takesFrom: Map<number, number | null>;
  pistes: FloorPiste[];
  tone: (discipline: number) => string;
  /** a field's error, relative to the segment */
  errorAt: (field: string) => string | null;
  onChange: (segment: FloorSegment) => void;
  onMove: (by: -1 | 1) => void;
  onRemove: () => void;
}) {
  const { t } = useTranslation();
  const keys = useKeyList(segment.lanes.length);
  const split = segment.lanes.length > 1;
  const laneName = (n: number) => t("floor.plan.skeleton.laneNumber", { number: n });

  // a piste one lane uses is named in the others
  function elsewhere(index: number): Map<number, string> {
    const out = new Map<number, string>();
    segment.lanes.forEach((lane, i) => {
      if (i === index) return;
      for (const p of lane.pistes) out.set(p.piste_id, lane.name ?? "");
    });
    return out;
  }

  return (
    <section className="floor-detail" aria-label={t("floor.plan.detail.title")}>
      <div className="floor-detail-head">
        <span className="floor-detail-label">
          {t("floor.plan.detail.number", { number, count })}
        </span>
        <input
          className="floor-detail-name"
          aria-label={t("floor.plan.skeleton.name")}
          value={segment.name}
          maxLength={80}
          aria-invalid={errorAt("name") !== null}
          onChange={(event) => onChange({ ...segment, name: event.target.value })}
        />
        <div className="row-actions">
          <button
            type="button"
            className="row-action"
            title={t("floor.plan.detail.earlier")}
            disabled={number === 1}
            onClick={() => onMove(-1)}
          >
            <IconArrowLeft size={16} stroke={1.5} aria-hidden="true" />
            <span className="visually-hidden">{t("floor.plan.detail.earlier")}</span>
          </button>
          <button
            type="button"
            className="row-action"
            title={t("floor.plan.detail.later")}
            disabled={number === count}
            onClick={() => onMove(1)}
          >
            <IconArrowRight size={16} stroke={1.5} aria-hidden="true" />
            <span className="visually-hidden">{t("floor.plan.detail.later")}</span>
          </button>
          <button
            type="button"
            className="row-action"
            title={t("floor.plan.skeleton.remove")}
            onClick={onRemove}
          >
            <IconTrash size={16} stroke={1.5} aria-hidden="true" />
            <span className="visually-hidden">{t("floor.plan.skeleton.remove")}</span>
          </button>
        </div>
      </div>
      <FieldNote text={errorAt("name")} />
      <LengthWindow segment={segment} errorAt={errorAt} onChange={onChange} />
      <div className="floor-lane-cards">
        {segment.lanes.map((lane, k) => (
          <LaneCard
            key={keys.keys[k]}
            lane={lane}
            split={split}
            disciplines={disciplines}
            takesFrom={takesFrom}
            pistes={pistes}
            elsewhere={elsewhere(k)}
            order={tone}
            errorAt={(field) => errorAt(`lanes.${k}.${field}`)}
            onChange={(next) =>
              onChange(
                settledLength(segment, {
                  ...segment,
                  lanes: segment.lanes.map((l, i) => (i === k ? next : l)),
                }),
              )
            }
            onRemove={() => {
              keys.remove(k);
              onChange(settledLength(segment, withoutLane(segment, k)));
            }}
          />
        ))}
        <button
          type="button"
          className="floor-lane-card-add"
          onClick={() => {
            keys.add();
            onChange(withLane(segment, laneName));
          }}
        >
          {segment.lanes.length === 0
            ? t("floor.plan.skeleton.addFencing")
            : t("floor.plan.skeleton.addLane")}
        </button>
      </div>
    </section>
  );
}
