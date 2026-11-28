const COLORS = ["var(--c1)", "var(--c2)"];

export const bestSoFar = values => {
  let top = -Infinity;
  return values.map(v => (top = Math.max(top, v)));
};

/** series: [{ name, values, dots }] */
export default function Chart({ series }) {
  const all = series.flatMap(s => s.values);
  const min = Math.min(...all), max = Math.max(...all);
  const n = Math.max(...series.map(s => s.values.length));
  const x = i => 55 + (i * 725) / (n - 1);
  const y = v => 270 - ((v - min) * 250) / (max - min || 1);

  return (
    <>
      <div className="legend">
        {series.map((s, k) => <span key={s.name}><i style={{ background: COLORS[k] }} />{s.name}</span>)}
      </div>
      <svg viewBox="0 0 800 310" role="img" aria-label="Profit by experiment number">
        {[0, 1, 2, 3, 4].map(g => {
          const v = min + ((max - min) * g) / 4;
          return (
            <g key={g}>
              <line x1="55" x2="780" y1={y(v)} y2={y(v)} className="gridline" />
              <text x="45" y={y(v) + 4} textAnchor="end">{v.toFixed(0)}</text>
            </g>
          );
        })}
        {series.map((s, k) => s.dots
          ? s.values.map((v, i) => (
              <circle key={`${k}-${i}`} cx={x(i)} cy={y(v)} r="4" style={{ fill: COLORS[k] }}>
                <title>{`Experiment ${i + 1}: ${v.toFixed(2)}`}</title>
              </circle>))
          : <polyline key={k} fill="none" strokeWidth="3" style={{ stroke: COLORS[k] }}
              points={s.values.map((v, i) => `${x(i)},${y(v)}`).join(" ")} />)}
        <text x="55" y="290">1</text>
        <text x="780" y="290" textAnchor="end">{n}</text>
        <text x="418" y="307" textAnchor="middle">Experiment number</text>
      </svg>
    </>
  );
}
