import type { ReactNode } from "react";

/** One checkbox row of the registration checklist: name, price, and whatever
 *  detail lines and controls the row carries. */
export default function ChecklistRow({
  name,
  price,
  checked,
  onToggle,
  disabled = false,
  children,
}: {
  name: string;
  price: string;
  checked: boolean;
  onToggle: () => void;
  disabled?: boolean;
  children?: ReactNode;
}) {
  return (
    <label className="checklist-row">
      <input type="checkbox" checked={checked} disabled={disabled} onChange={onToggle} />
      <span className="checklist-name">{name}</span>
      <span className="checklist-price">{price}</span>
      {children && <span className="checklist-detail">{children}</span>}
    </label>
  );
}
