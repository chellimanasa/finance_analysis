import React from "react";
import axios from "axios";
import { Link } from "react-router-dom";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  Tooltip,
  XAxis,
  YAxis,
  CartesianGrid,
  Cell,
} from "recharts";
export const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_URL ||
    (import.meta.env.DEV ? "http://127.0.0.1:8000" : window.location.origin),
});
api.interceptors.request.use((c) => {
  if (sessionStorage.token)
    c.headers.Authorization = "Bearer " + sessionStorage.token;
  return c;
});
export const money = (v) =>
  Number(v).toLocaleString("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
    minimumFractionDigits: 0,
  });
export const colors = [
  "#087f70",
  "#7962ce",
  "#ed9856",
  "#388dc8",
  "#c45e87",
  "#a3b64c",
];
export function Chart({
  values,
  bar = false,
  color = colors[0],
  multi = false,
  unit = true,
}) {
  const data = Object.entries(values || {}).map(([name, value]) => ({
    name,
    value,
  }));
  if (!data.length) return <p>No records yet</p>;
  const Frame = bar ? BarChart : AreaChart;
  return (
    <ResponsiveContainer width="100%" height={225}>
      <Frame data={data} margin={{ top: 16, right: 15, left: 0, bottom: 0 }}>
        <CartesianGrid vertical={false} strokeDasharray="4 5" />
        <XAxis
          dataKey="name"
          tickFormatter={(s) => s.split("/")[0].slice(0, 12)}
          tickLine={false}
          axisLine={false}
        />
        <YAxis
          width={56}
          tickFormatter={(s) => (s >= 1000 ? (s / 1000).toFixed(1) + "k" : s)}
          axisLine={false}
          tickLine={false}
        />
        <Tooltip formatter={(v) => (unit ? money(v) : v)} />
        {bar ? (
          <Bar dataKey="value" radius={[5, 5, 0, 0]} maxBarSize={44}>
            {data.map((d, i) => (
              <Cell key={i} fill={multi ? colors[i % 6] : color} />
            ))}
          </Bar>
        ) : (
          <Area
            type="monotone"
            dataKey="value"
            stroke={color}
            strokeWidth={3}
            fill={color}
            fillOpacity={0.09}
            dot={{ r: 3, fill: color }}
          />
        )}
      </Frame>
    </ResponsiveContainer>
  );
}
export function Rows({ rows, edit, remove }) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {[
              "Merchant",
              "Date",
              "Category",
              "Amount",
              "Status",
              ...(edit ? ["Manage"] : []),
            ].map((k) => (
              <th key={k}>{k}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((t) => (
            <tr key={t.id}>
              <td>
                <strong>{t.merchant}</strong>
                <small>
                  {t.payment} · #{t.id} {t.location}
                </small>
              </td>
              <td>{t.date}</td>
              <td>{t.category}</td>
              <td>{money(t.amount)}</td>
              <td>
                {t.unusual ? (
                  <Link className="warn" to={"/alerts/" + t.id}>
                    Unusual ↗
                  </Link>
                ) : t.unusual === null ? (
                  "Baseline"
                ) : (
                  <span className="tag">Normal</span>
                )}
                <small>{t.score?.toFixed(4)}</small>
              </td>
              {edit && (
                <td>
                  <button className="link" onClick={() => edit(t)}>
                    Edit
                  </button>{" "}
                  <button className="link danger" onClick={() => remove(t.id)}>
                    Delete
                  </button>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <p>No matching transactions.</p>}
    </div>
  );
}
export function Grid({ records }) {
  if (!records.length) return <p>No data yet.</p>;
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {Object.keys(records[0]).map((k) => (
              <th key={k}>{k}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {records.map((r, i) => (
            <tr key={i}>
              {Object.values(r).map((v, j) => (
                <td key={j}>{v}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
