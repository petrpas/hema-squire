import type { DrawMember } from "../../floorApi";
import { type Category, markLook } from "./marks";

export interface Highlight {
  category: Category;
  marks: Map<string, number>;
}

/** One fencer of the draw: the name and the seed, the team in a team
 *  discipline, then the nationality and the club (spec floor-draw, A fencer
 *  is a tile). A compact tile states its first line alone. A highlighted value they share with others marks the whole
 *  frame. With swaps on the tile is a button. */
export function FencerTile({
  member,
  name,
  highlight,
  compact,
  swaps,
  picked,
  onPick,
}: {
  member: DrawMember;
  name: string;
  highlight: Highlight | null;
  compact: boolean;
  swaps: boolean;
  picked: boolean;
  onPick: () => void;
}) {
  const shared = highlight === null ? null : member[highlight.category];
  const mark = shared ? highlight?.marks.get(shared) : undefined;
  const look = mark === undefined ? null : markLook(mark);
  const tile =
    look === null
      ? "floor-tile"
      : `floor-tile floor-mark floor-mark-${look.hue} floor-mark-${look.style}`;

  const value = (category: Category) => {
    const text = member[category];
    if (!text) return null;
    const marked = look !== null && highlight?.category === category;
    return (
      <span
        className={`floor-tile-value floor-tile-${category}${marked ? " floor-tile-marked" : ""}`}
        title={text}
      >
        {text}
      </span>
    );
  };

  const body = (
    <>
      <span className="floor-tile-line floor-tile-head">
        <span className="floor-tile-value" title={name}>
          {name}
        </span>
        <span className="floor-tile-seed">{member.seed}.</span>
      </span>
      {!compact && member.team && <span className="floor-tile-line">{value("team")}</span>}
      {!compact && (member.nationality || member.club) && (
        <span className="floor-tile-line">
          {value("nationality")}
          {member.nationality && member.club && <span className="floor-tile-dot"> · </span>}
          {value("club")}
        </span>
      )}
    </>
  );

  if (!swaps) return <div className={tile}>{body}</div>;
  return (
    <button
      type="button"
      className={`${tile} floor-tile-open${picked ? " floor-picked" : ""}`}
      aria-pressed={picked}
      onClick={onPick}
    >
      {body}
    </button>
  );
}
