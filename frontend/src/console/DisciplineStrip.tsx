import { type KeyboardEvent, useRef } from "react";
import { useNavigate } from "react-router-dom";

/** A tab's disciplines as a strip of tabs at the head of the work, in the
 *  tournament's order, never a drop-down (spec board-console; floor-console
 *  likewise). Left and right move along it; it scrolls sideways within itself
 *  where the names do not fit. Taken from the floor branch, the address each
 *  discipline leads to given by the caller. */
export function DisciplineStrip({
  disciplines,
  current,
  pathFor,
  label,
}: {
  disciplines: { slug: string; name: string }[];
  current: string | null;
  pathFor: (slug: string) => string;
  /** The strip's accessible name. */
  label: string;
}) {
  const navigate = useNavigate();
  const list = useRef<HTMLDivElement>(null);

  function onKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    const step = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (step === 0) return;
    event.preventDefault();
    const nextIndex = (index + step + disciplines.length) % disciplines.length;
    const next = disciplines[nextIndex];
    if (next === undefined) return;
    navigate(pathFor(next.slug));
    list.current?.querySelectorAll<HTMLButtonElement>("button")[nextIndex]?.focus();
  }

  return (
    <div
      ref={list}
      className="discipline-strip"
      role="tablist"
      aria-orientation="horizontal"
      aria-label={label}
    >
      {disciplines.map((item, index) => {
        const selected = item.slug === current;
        return (
          <button
            key={item.slug}
            type="button"
            role="tab"
            aria-selected={selected}
            tabIndex={selected ? 0 : -1}
            className={selected ? "active" : ""}
            onClick={() => navigate(pathFor(item.slug))}
            onKeyDown={(event) => onKeyDown(event, index)}
          >
            {item.name}
          </button>
        );
      })}
    </div>
  );
}
