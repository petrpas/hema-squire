import type { Icon } from "@tabler/icons-react";
import type { KeyboardEvent } from "react";

/** A console's tabs as a rail of outline icons down the left edge (spec
 *  board-console, Three tabs in a rail of icons; floor-console likewise). A
 *  tab's name is its hint, shown on hover and focus, and its accessible name;
 *  a badge and the unsaved mark sit on the icon and are said in words. Up and
 *  down move between tabs. Taken from the floor branch's `FloorRail` and made
 *  generic over the tab, so both consoles draw one rail. */
export function IconRail<T extends string>({
  tabs,
  tab,
  icons,
  names,
  label,
  idPrefix,
  badges = {},
  dirty = null,
  onSelect,
}: {
  tabs: readonly T[];
  tab: T;
  icons: Record<T, Icon>;
  /** A tab's name, in the page's language. */
  names: (tab: T) => string;
  /** The tab list's accessible name. */
  label: string;
  /** Prefix of the tab and panel ids, which tie each tab to its panel. */
  idPrefix: string;
  /** Per tab, its name with what waits there said in words, where something does. */
  badges?: Partial<Record<T, string>>;
  /** The tab holding unsaved changes and how that is said, if one does. */
  dirty?: { tab: T; words: string } | null;
  onSelect: (tab: T) => void;
}) {
  function onKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    const step = event.key === "ArrowDown" ? 1 : event.key === "ArrowUp" ? -1 : 0;
    if (step === 0) return;
    event.preventDefault();
    const next = tabs[(index + step + tabs.length) % tabs.length];
    if (next !== undefined) onSelect(next);
  }

  return (
    <nav className="icon-rail">
      {/* the list is its own element: a `nav` may not take the tablist role */}
      <div className="icon-rail-list" role="tablist" aria-orientation="vertical" aria-label={label}>
        {tabs.map((id, index) => {
          const TabIcon: Icon = icons[id];
          const waiting = badges[id];
          const unsaved = dirty !== null && dirty.tab === id ? dirty.words : undefined;
          const name = [names(id), waiting, unsaved].filter((part) => part).join(", ");
          return (
            <button
              key={id}
              type="button"
              role="tab"
              id={`${idPrefix}-tab-${id}`}
              aria-selected={tab === id}
              aria-controls={`${idPrefix}-tabpanel-${id}`}
              aria-label={name}
              tabIndex={tab === id ? 0 : -1}
              className={tab === id ? "active" : ""}
              onClick={() => onSelect(id)}
              onKeyDown={(event) => onKeyDown(event, index)}
            >
              <TabIcon size={22} stroke={1.5} aria-hidden="true" />
              {waiting && <span className="icon-rail-badge" />}
              {unsaved && <span className="tab-dirty-mark" />}
              <span className="icon-rail-hint" aria-hidden="true">
                {name}
              </span>
            </button>
          );
        })}
      </div>
    </nav>
  );
}
