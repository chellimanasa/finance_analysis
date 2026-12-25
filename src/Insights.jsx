import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { PieChart, Pie, Cell, Tooltip } from "recharts";
import { api, money, Rows, Chart, Grid, colors } from "./shared";
const counts = (xs) =>
  xs.reduce((a, k) => {
    a[k] = (a[k] || 0) + 1;
    return a;
  }, {});
export function Overview({ p, rows, alerts }) {
  const months = Object.keys(p.monthly || {}).sort(),
    m = months.at(-1);
  if (!m)
    return (
      <section>
        <h2>Start your spending history</h2>
        <p>
          Import the sample to explore a complete profile, or add your own
          purchases.
        </p>
        <Link to="/import" className="btn">
          Import transactions
        </Link>
      </section>
    );
  const amount = p.monthly[m],
    prev = new Date(m + "-01T00:00Z");
  prev.setUTCMonth(prev.getUTCMonth() - 1);
  const prior = p.monthly[prev.toISOString().slice(0, 7)];
  const dist = [
    {
      name: "Normal",
      value: Math.max(0, rows.length - p.minimum - alerts.length),
    },
    { name: "Unusual", value: alerts.length },
    { name: "Baseline", value: Math.min(rows.length, p.minimum) },
  ];
  return (
    <>
      <div className="stats">
        <section className="hero">
          Expenses · {m}
          <b>{money(amount)}</b>
          {prior
            ? ((amount / prior - 1) * 100).toFixed(1) + "% vs previous month"
            : "Latest recorded month"}
        </section>
        <section>
          All transactions<b>{p.count}</b>
          <small>Average {money(p.mean)}</small>
        </section>
        <section>
          Unusual expenses<b>{alerts.length}</b>
          <Link to="/alerts">Review alerts →</Link>
        </section>
      </div>
      <div className="pair">
        <section>
          <h2>Monthly spending</h2>
          <Chart
            values={Object.fromEntries(months.map((k) => [k, p.monthly[k]]))}
          />
        </section>
        <section>
          <h2>Detection summary</h2>
          <div className="flex flex-wrap items-center justify-center">
            <PieChart width={183} height={190}>
              <Pie
                data={dist}
                dataKey="value"
                innerRadius={57}
                outerRadius={82}
                paddingAngle={3}
              >
                {[colors[0], colors[2], "#dbe4ec"].map((c) => (
                  <Cell key={c} fill={c} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
            <div>
              {dist.map((d, i) => (
                <p key={i}>
                  <span style={{ color: [colors[0], colors[2], "#b1bfce"][i] }}>
                    ●{" "}
                  </span>
                  {d.name} · {d.value}
                </p>
              ))}
            </div>
          </div>
        </section>
      </div>
      <div className="pair">
        <section>
          <h2>Spending by category</h2>
          <Chart
            bar
            multi
            values={Object.fromEntries(
              Object.entries(p.categories).map(([k, v]) => [k, v.sum]),
            )}
          />
        </section>
        <section>
          <h2>Latest alerts</h2>
          {alerts.slice(0, 4).map((t) => (
            <Link className="item" to={"/alerts/" + t.id} key={t.id}>
              <span>
                {t.merchant}
                <small>
                  {t.date} · {t.category}
                </small>
              </span>
              {money(t.amount)} ↗
            </Link>
          ))}
          {!alerts.length && <p>No unusual expenses detected.</p>}
        </section>
      </div>
      <section>
        <h2>Recent transactions</h2>
        <Rows rows={rows.slice(0, 5)} />
      </section>
    </>
  );
}
export function Analytics({ p, alerts }) {
  if (!p.count) return <p>Add transactions to see your spending patterns.</p>;
  const months = Object.keys(p.history).sort();
  return (
    <>
      <section>
        <h2>Spending profile</h2>
        <p>
          {p.per_week} transactions per week · Average {money(p.mean)} ·
          Standard deviation {money(p.std)}
        </p>
        <Grid
          records={Object.entries(p.categories).map(([category, d]) => ({
            category,
            ...d,
          }))}
        />
      </section>
      <section>
        <h2>Weekly expenses · last 12 active weeks</h2>
        <Chart
          values={Object.fromEntries(
            Object.entries(p.weekly).sort().slice(-12),
          )}
        />
      </section>
      <section>
        <h2>Monthly totals by category · INR</h2>
        <Grid
          records={months.map((month) => ({ month, ...p.history[month] }))}
        />
      </section>
      <div className="pair">
        <section>
          <h2>Alert timeline</h2>
          <Chart
            unit={false}
            bar
            color={colors[2]}
            values={{
              ...Object.fromEntries(months.map((m) => [m, 0])),
              ...counts(alerts.map((t) => t.date.slice(0, 7))),
            }}
          />
        </section>
        <section>
          <h2>Alerts by category</h2>
          <Chart
            unit={false}
            bar
            multi
            values={counts(alerts.map((t) => t.category))}
          />
        </section>
      </div>
      <section>
        <h2>Largest deviations</h2>
        <p>
          Amount divided by prior category average, using the overall mean for a
          new category.
        </p>
        <Grid records={p.deviations || []} />
      </section>
    </>
  );
}
export function Detail({ rows, p, run, feedback, reload }) {
  const { id } = useParams(),
    [data, set] = useState(null),
    t = rows.find((v) => v.id == id);
  useEffect(() => {
    run(async () => set((await api.get("/ml/explanation/" + id)).data));
  }, [id]);
  if (!data || !t) return <Link to="/alerts">Back to alerts</Link>;
  const max = Math.max(
    ...data.factors.map((f) => Math.abs(f.impact)),
    0.000001,
  );
  let sum = data.base;
  const steps = data.factors.map((f) => {
    let start = sum;
    sum += f.impact;
    return { ...f, start, stop: sum };
  });
  const lo = Math.min(data.base, ...steps.map((f) => f.stop)),
    hi = Math.max(data.base, ...steps.map((f) => f.stop)),
    scale = (v) => (100 * (v - lo)) / (hi - lo || 1);
  return (
    <>
      <Link to="/alerts">← All alerts</Link>
      <section>
        <h2>
          {t.merchant} · {money(t.amount)}
        </h2>
        {t.date} · {t.model} · Score {t.score.toFixed(4)} / threshold{" "}
        {p.threshold.toFixed(4)}
        <small>Detected {t.detected}</small>
        <p>{data.message}</p>
        <p>This is an unusual pattern, not a fraud finding.</p>
        <div className="flex flex-wrap gap-2">
          {["Expected", "Unexpected", "Incorrect detection"].map((v) => (
            <button
              key={v}
              className="secondary"
              onClick={() =>
                run(async () => {
                  await api.post("/feedback", {
                    transaction_id: +id,
                    verdict: v,
                  });
                  await reload();
                })
              }
            >
              {v}
            </button>
          ))}
        </div>
        <small>
          Latest review ·{" "}
          {feedback.find((f) => f.transaction_id == id)?.verdict ||
            "Awaiting review"}
        </small>
      </section>
      <section>
        <h2>SHAP contributions & waterfall</h2>
        <p>
          Orange pushes toward unusual. Green pushes toward normal. The right
          column adds each effect to the previous total, from{" "}
          {data.base.toFixed(3)} to {data.end.toFixed(3)} in negative
          path-length units.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Feature</th>
                <th>Value</th>
                <th>Impact</th>
                <th>Magnitude</th>
                <th>Waterfall</th>
              </tr>
            </thead>
            <tbody>
              {steps.map((f) => {
                const background = f.impact > 0 ? colors[2] : colors[0];
                return (
                  <tr key={f.feature}>
                    <td>{f.feature}</td>
                    <td>{+f.value.toFixed(4)}</td>
                    <td>{f.impact.toFixed(4)}</td>
                    <td>
                      <div className="track">
                        <div
                          style={{
                            background,
                            width: (100 * Math.abs(f.impact)) / max + "%",
                          }}
                        />
                      </div>
                    </td>
                    <td>
                      <div className="track">
                        <div
                          style={{
                            background,
                            marginLeft: scale(Math.min(f.start, f.stop)) + "%",
                            width:
                              Math.abs(scale(f.stop) - scale(f.start)) + "%",
                          }}
                        />
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
export function Research({ run }) {
  const [data, set] = useState(null);
  useEffect(() => {
    run(async () => set((await api.get("/ml/model-comparison")).data));
  }, []);
  if (!data) return null;
  return (
    <>
      <section>
        <h2>Held-out synthetic transactions</h2>
        <p>
          Eight simulated users · First 60 purchases for personal training, next
          30 for calibration, later records for testing. Times are batch scoring
          milliseconds per record.
        </p>
        <Grid records={data.results} />
        <p>
          FPR measures false alerts among routine purchases. Compare it with
          recall to see what a quieter alert feed misses.
        </p>
      </section>
      <section>
        <h2>F1 by model and training method</h2>
        <Chart
          bar
          unit={false}
          multi
          values={Object.fromEntries(
            data.results.map((r) => [
              (r.mode === "Adaptive" ? "" : r.mode + " ") + r.model,
              r.f1,
            ]),
          )}
        />
      </section>
      <section>
        <h2>Mean absolute SHAP impact</h2>
        <p>
          The top feature matched across two forest seeds on{" "}
          {(100 * data.agreement).toFixed(1)}% of {data.alerts} alerts. This
          measures stability only.
        </p>
        <Grid
          records={Object.entries(data.importance).map(([feature, v]) => ({
            feature,
            impact: v.toFixed(5),
          }))}
        />
      </section>
      <section>
        <h2>UCI Online Retail · unlabeled check</h2>
        <p>
          Positive invoice totals in GBP. Alert counts cannot establish
          accuracy.
        </p>
        <Grid records={data.retail} />
      </section>
    </>
  );
}
