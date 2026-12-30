import type { Icon } from "@tabler/icons-react";

/** An action on one row, drawn as the office's fencer table draws its own: an
 *  outline icon whose name is its hint and its accessible name (spec
 *  floor-console, A tab's operations stand in a panel on the right). Several
 *  stand together in a `.row-actions`. */
export default function RowAction({
  icon: Glyph,
  label,
  onClick,
}: {
  icon: Icon;
  label: string;
  onClick: () => void;
}) {
  return (
    <button type="button" className="row-action" title={label} onClick={onClick}>
      <Glyph size={16} stroke={1.5} aria-hidden />
      <span className="visually-hidden">{label}</span>
    </button>
  );
}
