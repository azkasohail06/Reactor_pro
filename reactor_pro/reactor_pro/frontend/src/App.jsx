import { useEffect, useState } from "react";
import { api } from "./api.js";
import Chart, { bestSoFar } from "./Chart.jsx";
import ModelPerformance from "./ModelPerformance.jsx";

const LABELS = {
  temperature_K: "Temperature (K)", residence_time_min: "Time (min)",
  feed_conc_molL: "Concentration (mol/L)", catalyst_gL: "Catalyst (g/L)",
};
const STRATEGIES = { ucb: "UCB (balanced)", ei: "Expected Improvement", greedy: "Greedy (exploit)", explore: "Explore only", random: "Random" };
const THEMES = ["aurora", "daylight", "emerald", "sunset"];
const FIELDS = { iterations: "New experiments (1-60)", noise: "Noise (0-10)", kappa: "Kappa, UCB only (0-10)", seed: "Random seed" };

const Card = ({ label, value }) => <div className="card"><small>{label}</small><b>{value}</b></div>;

function savedTheme() {
  try {
    const t = localStorage.getItem("theme");
    return THEMES.includes(t) ? t : "aurora";
  } catch { return "aurora"; }
}

function download(run, keys) {
  const rows = [[...keys, "profit"], ...run.X.map((row, i) => [...row, run.y[i]])];
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([rows.map(r => r.join(",")).join("\n")], { type: "text/csv" }));
  link.download = `run-${run.id}.csv`;
  link.click();
}

export default function App() {
  const [theme, setTheme] = useState(savedTheme);
  const [bounds, setBounds] = useState(null);
  const [form, setForm] = useState({ strategy: "ucb", iterations: 40, noise: 1, kappa: 2, seed: 0 });
  const [run, setRun] = useState(null);
  const [other, setOther] = useState(null);
  const [history, setHistory] = useState([]);
  const [x, setX] = useState([]);
  const [prediction, setPrediction] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const guard = async action => {
    setError("");
    try { await action(); } catch (e) { setError(e.message); }
  };
  const loadHistory = async () => setHistory(await api("/api/runs"));

  useEffect(() => {
    guard(async () => { setBounds(await api("/api/config")); await loadHistory(); });
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem("theme", theme); } catch { /* storage unavailable */ }
  }, [theme]);

  const show = next => {
    setRun(next);
    setOther(null);
    setPrediction(null);
    setX(next.X[next.best].map(v => v.toFixed(2)));
  };

  const start = async e => {
    e.preventDefault();
    setBusy(true);
    await guard(async () => {
      const numbers = Object.fromEntries(Object.keys(FIELDS).map(k => [k, Number(form[k])]));
      show(await api("/api/runs", { strategy: form.strategy, ...numbers }));
      await loadHistory();
    });
    setBusy(false);
  };

  const keys = bounds ? Object.keys(bounds) : [];

  return (
    <div className="app">
      <aside>
        <div className="brand">⚗️ <span>ReactorOptimizer</span></div>
        <form onSubmit={start}>
          <label>Strategy
            <select value={form.strategy} onChange={e => setForm({ ...form, strategy: e.target.value })}>
              {Object.entries(STRATEGIES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          {Object.entries(FIELDS).map(([k, label]) => (
            <label key={k}>{label}
              <input name={k} type="number" step="any" required value={form[k]}
                onChange={e => setForm({ ...form, [k]: e.target.value })} />
            </label>
          ))}
          <button className="primary" disabled={busy}>{busy ? "Optimizing..." : "▶ Run optimization"}</button>
        </form>
        {error && <p className="error" role="alert">{error}</p>}
        <label>Theme
          <select name="theme" value={theme} onChange={e => setTheme(e.target.value)}>
            {THEMES.map(t => <option key={t} value={t}>{t[0].toUpperCase() + t.slice(1)}</option>)}
          </select>
        </label>
      </aside>

      <main>
        <header className="hero">
          <h1>Optimization Dashboard</h1>
          <p>Find better operating conditions with fewer experiments.</p>
          <small>React · FastAPI · SQLite · Simulated data</small>
        </header>

        {!run && <section>Run an optimization, or open a saved run below.</section>}

        {run && bounds && (
          <>
            <div className="grid kpis">
              <Card label="Best measured profit" value={run.y[run.best].toFixed(2)} />
              <Card label="True profit (simulator)" value={run.true_best.toFixed(2)} />
              <Card label="Experiments run" value={run.y.length} />
              <Card label="Found at experiment" value={run.best + 1} />
            </div>
            <section>
              <h2>Progress of run {run.id}</h2>
              <Chart series={[
                { name: "Measured profit", values: run.y, dots: true },
                { name: "Best so far", values: bestSoFar(run.y) },
              ]} />
            </section>
            <section>
              <h2>Best operating conditions</h2>
              <div className="grid">
                {keys.map((k, i) => <Card key={k} label={LABELS[k]} value={run.X[run.best][i].toFixed(2)} />)}
              </div>
            </section>
            <section>
              <h2>What-if analysis</h2>
              <form onSubmit={e => {
                e.preventDefault();
                guard(async () => setPrediction(await api(`/api/runs/${run.id}/predict`, { x: x.map(Number) })));
              }}>
                <div className="grid">
                  {keys.map((k, i) => (
                    <label key={k}>{LABELS[k]}
                      <input type="number" step="any" required min={bounds[k][0]} max={bounds[k][1]} value={x[i]}
                        onChange={e => { setX(x.map((v, j) => (j === i ? e.target.value : v))); setPrediction(null); }} />
                    </label>
                  ))}
                </div>
                <button className="primary">Predict profit</button>
              </form>
              {prediction && (
                <div className="grid" id="prediction">
                  <Card label="Model prediction" value={prediction.mean.toFixed(2)} />
                  <Card label="Uncertainty (95%)" value={`± ${(1.96 * prediction.std).toFixed(2)}`} />
                  <Card label="Simulator true value" value={prediction.true.toFixed(2)} />
                </div>
              )}
            </section>
            <section>
              <div className="row">
                <h2>Experiment log</h2>
                <button onClick={() => download(run, keys)}>⬇ Download CSV</button>
              </div>
              <div className="scroll">
                <table>
                  <thead><tr><th>#</th>{keys.map(k => <th key={k}>{LABELS[k]}</th>)}<th>Profit</th></tr></thead>
                  <tbody>
                    {run.X.map((row, i) => (
                      <tr key={i} className={i === run.best ? "best" : ""}>
                        <td>{i + 1}</td>
                        {row.map((v, j) => <td key={j}>{v.toFixed(2)}</td>)}
                        <td>{run.y[i].toFixed(2)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}

        <ModelPerformance />

        <section id="history">
          <h2>Run history</h2>
          <div className="scroll">
            <table>
              <thead><tr><th>Run</th><th>Strategy</th><th>Experiments</th><th>Measured</th><th>True</th><th>Actions</th></tr></thead>
              <tbody>
                {history.map(h => (
                  <tr key={h.id}>
                    <td>{h.id}</td><td>{h.strategy.toUpperCase()}</td><td>{h.experiments}</td>
                    <td>{h.best.toFixed(2)}</td><td>{h.true_best.toFixed(2)}</td>
                    <td>
                      <button onClick={() => guard(async () => show(await api(`/api/runs/${h.id}`)))}>Open</button>{" "}
                      <button disabled={!run} onClick={() => guard(async () => setOther(await api(`/api/runs/${h.id}`)))}>Compare</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {run && other && (
            <div id="compare">
              <Chart series={[run, other].map(r => ({ name: `Run ${r.id}: ${r.strategy.toUpperCase()}`, values: bestSoFar(r.y) }))} />
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
