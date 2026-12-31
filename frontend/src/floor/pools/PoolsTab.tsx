import { AnnouncedView } from "./AnnouncedView";
import { DrawGate } from "./DrawGate";
import { DrawPanel } from "./draw/DrawPanel";
import { DrawView } from "./draw/DrawView";
import { useDrawChoices } from "./draw/useDrawChoices";
import { PoolsFrame } from "./PoolsFrame";
import { PrintSheets } from "./PrintSheets";
import { SpreadWarning } from "./SpreadWarning";
import { usePoolsView } from "./usePoolsView";

/** Skupiny: the draw, and once it is announced its pools and their sheets
 *  (spec floor-pools). Results and the ranking have tabs of their own. */
export default function PoolsTab({
  slug,
  discipline,
  fallback,
}: {
  slug: string;
  discipline?: string;
  fallback?: string;
}) {
  const pools = usePoolsView(slug, discipline, fallback);
  const choices = useDrawChoices(pools?.selected.id);

  return (
    <PoolsFrame
      slug={slug}
      tab="pools"
      pools={pools}
      work={(props) => {
        const { state, draw } = props.view;
        return (
          <>
            {/* the warning stands until the pools are closed (spec floor-draw) */}
            {state !== "closed" && draw?.spread && <SpreadWarning spread={draw.spread} />}
            {state === "waiting" ? (
              <DrawView {...props} choices={choices} />
            ) : (
              <AnnouncedView {...props} />
            )}
          </>
        );
      }}
      rail={(props) =>
        props.view.state === "waiting" ? (
          <DrawPanel {...props} choices={choices} teams={pools?.selected.kind === "team"} />
        ) : (
          <>
            <PrintSheets slug={slug} discipline={props.discipline} />
            <DrawGate {...props} />
          </>
        )
      }
    />
  );
}
