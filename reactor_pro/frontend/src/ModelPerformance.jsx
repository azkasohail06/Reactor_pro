import { useEffect, useState } from "react";
import { api } from "./api.js";

function Parity({ measured, predicted, std }) {
  const all = [...measured, ...predicted];
  const min = Math.min(...all), max = Math.max(...all);
  const x = v => 60 + ((v - min) * 710) / (max - min);
  const y = v => 330 - ((v - min) * 310) / (max - min);
  return (
    <svg viewBox="0 0 800 380" role="img" aria-label="Predicted versus measured profit">
      <line x1={x(min)} y1={y(min)} x2={x(max)} y2={y(max)} style={{ stroke: "var(--muted)" }} strokeDasharray="5" />
      {measured.map((m, i) => (
        <g key={i}>
          <line x1={x(m)} x2={x(m)} y1={y(predicted[i] - 1.96 * std[i])} y2={y(predicted[i] + 1.96 * std[i])}
            style={{ stroke: "var(--c2)" }} strokeWidth="2" />
          <circle cx={x(m)} cy={y(predicted[i])} r="4" style={{ fill: "var(--c1)" }}>
            <title>{`Measured ${m.toFixed(2)}, predicted ${predicted[i].toFixed(2)}`}</title>
          </circle>
        </g>
      ))}
      <text x="50" y={y(max) + 4} textAnchor="end">{max.toFixed(0)}</text>
      <text x="50" y={y(min) + 4} textAnchor="end">{min.toFixed(0)}</text>
      <text x={x(min)} y="350">{min.toFixed(0)}</text>
      <text x={x(max)} y="350" textAnchor="end">{max.toFixed(0)}</text>
      <text x="415" y="372" textAnchor="middle">Measured profit</text>
      <text transform="translate(16 175) rotate(-90)" textAnchor="middle">Predicted profit</text>
    </svg>
  );
}

export default function ModelPerformance() {
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/model").then(setReport).catch(e => setError(e.message));
  }, []);

  return (
    <section id="model">
      <h2>Model performance</h2>
      {error && <p className="error" role="alert">{error}</p>}
      {!report && !error && <p>Training and testing the models...</p>}
      {report && (
        <>
          <p className="note">
            Separate offline test on simulated data: {report.train} training and {report.test} unseen
            test samples, noise {report.noise}. It does not change with the run settings.
          </p>
          <div className="scroll">
            <table>
              <thead><tr><th>Model</th><th>MAE</th><th>MSE</th><th>RMSE</th><th>R²</th><th>95% coverage</th></tr></thead>
              <tbody>
                {report.models.map(m => (
                  <tr key={m.name}>
                    <td>{m.name}</td>
                    <td>{m.MAE.toFixed(2)}</td><td>{m.MSE.toFixed(2)}</td>
                    <td>{m.RMSE.toFixed(2)}</td><td>{m.R2.toFixed(3)}</td>
                    <td>{m.coverage === null ? "n/a" : `${(100 * m.coverage).toFixed(0)}%`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="note">Lower MAE, MSE and RMSE are better. R² close to 1 is better.</p>
          <h2>GPR with engineered features: predicted vs measured</h2>
          <p className="note">Points near the dashed line are good. Vertical bars show the 95% range.</p>
          <Parity {...report.parity} />
        </>
      )}
    </section>
  );
}
