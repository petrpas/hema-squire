import type { Icon } from "@tabler/icons-react";
import type { KeyboardEvent, MouseEvent } from "react";

/** An action on one row, drawn as the office's fencer table draws its own: an
 *  outline icon whose name is its hint and its accessible name (spec
 *  floor-console, A tab's operations stand in a panel on the right). Several
 *  stand together in a `.row-actions`. */
export default function RowAction({
  icon: Glyph,
  label,
  tabIndex,
  pressed,
  onClick,
  onKeyDown,
}: {
  icon: Icon;
  label: string;
  /** -1 where Tab passes it by, the action being offered elsewhere as well. */
  tabIndex?: number;
  /** Where the action is also a mark of what holds. */
  pressed?: boolean;
  onClick: (event: MouseEvent<HTMLButtonElement>) => void;
  onKeyDown?: (event: KeyboardEvent<HTMLButtonElement>) => void;
}) {
  return (
    <button
      type="button"
      className="row-action"
      title={label}
      tabIndex={tabIndex}
      aria-pressed={pressed}
      onClick={onClick}
      onKeyDown={onKeyDown}
    >
      <Glyph size={16} stroke={1.5} aria-hidden />
      <span className="visually-hidden">{label}</span>
    </button>
  );
}
