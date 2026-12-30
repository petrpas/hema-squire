import type { CSSProperties } from "react";
import { useTranslation } from "react-i18next";

import type { DrawPool } from "../../floorApi";
import { useNarrow } from "../../useNarrow";
import { DrawPoolCard, type PoolContext } from "./DrawPoolCard";
import { pistesOf, type Wave, wavesOf } from "./places";

/** The draw's pools: waves in columns and pistes in rows; below the canonical
 *  breakpoint wave under wave; and without a schedule a plain list (spec
 *  floor-draw, The draw is laid out by waves and pistes). */
export function DrawGrid({
  pools,
  pistes,
  context,
}: {
  pools: DrawPool[];
  pistes: Map<number, string>;
  context: PoolContext;
}) {
  const { t, i18n } = useTranslation();
  const narrow = useNarrow();

  if (!context.placed) {
    return (
      <div className="floor-draw-list">
        {[...pools]
          .sort((a, b) => a.number - b.number)
          .map((pool) => (
            <DrawPoolCard key={pool.number} pool={pool} context={context} />
          ))}
      </div>
    );
  }

  const waves = wavesOf(pools);
  const rows = pistesOf(pools, pistes);
  const waveHead = (wave: Wave) => {
    const label = t("floor.pools.waveHead", { wave: wave.number });
    if (wave.start === null) return label;
    const time = new Date(wave.start).toLocaleTimeString(i18n.language, {
      hour: "2-digit",
      minute: "2-digit",
    });
    return `${label} · ${time}`;
  };

  if (narrow) {
    return (
      <>
        {waves.map((wave) => (
          <section key={wave.number} className="floor-draw-wave">
            <h3>{waveHead(wave)}</h3>
            {rows.flatMap((piste) =>
              wave.pools
                .filter((pool) => pool.piste_id === piste.id)
                .map((pool) => (
                  <DrawPoolCard
                    key={pool.number}
                    pool={pool}
                    context={context}
                    piste={piste.name}
                    heading="h4"
                  />
                )),
            )}
          </section>
        ))}
      </>
    );
  }

  return (
    <div className="floor-draw-scroll">
      <table className="floor-draw-grid" style={{ "--waves": waves.length } as CSSProperties}>
        <thead>
          <tr>
            <th scope="col">{t("floor.pools.pisteHead")}</th>
            {waves.map((wave) => (
              <th key={wave.number} scope="col">
                {waveHead(wave)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((piste) => (
            <tr key={piste.id}>
              <th scope="row">{piste.name}</th>
              {waves.map((wave) => (
                <td key={wave.number}>
                  {wave.pools
                    .filter((pool) => pool.piste_id === piste.id)
                    .map((pool) => (
                      <DrawPoolCard key={pool.number} pool={pool} context={context} />
                    ))}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
