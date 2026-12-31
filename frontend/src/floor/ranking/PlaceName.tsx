import { useId } from "react";

/** One of the places a team's figure averages; whose it is opens over it on
 *  hover, on focus and on a tap (spec floor-pools, The ranking tab lists who
 *  has finished). */
export function PlaceName({ place, name }: { place: number; name: string }) {
  const id = useId();
  return (
    <span className="floor-place">
      {/* biome-ignore lint/a11y/noNoninteractiveTabindex: a tooltip trigger must be focusable to be read, and activates nothing */}
      <span className="floor-place-number" tabIndex={0} aria-describedby={id}>
        {place}
      </span>
      <span role="tooltip" id={id} className="help-hint-box">
        {name}
      </span>
    </span>
  );
}
