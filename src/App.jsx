import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  HashRouter,
  Link,
  NavLink,
  Routes,
  Route,
  useNavigate,
  useLocation,
  Navigate,
} from "react-router-dom";
import {
  ScanLine,
  LayoutDashboard,
  ArrowLeftRight,
  Bell,
  ChartColumn,
  FlaskConical,
  User,
  LogOut,
  Upload,
  Plus,
} from "lucide-react";
import { api, Rows, Grid } from "./shared";
import { Overview, Analytics, Detail, Research } from "./Insights";
import "./style.css";
const nav = [
  ["/", "Overview", LayoutDashboard],
  ["/history", "Transactions", ArrowLeftRight],
  ["/alerts", "Alerts", Bell],
  ["/analytics", "Analytics", ChartColumn],
  ["/research", "Research", FlaskConical],
  ["/profile", "Profile", User],
];
const logo = (
  <div className="brand">
    <ScanLine size={32} /> SpendLens
  </div>
);
const fields = {
  date: "Date",
  amount: "Amount (₹)",
  merchant: "Merchant or description",
  category: "Category",
  payment: "Payment method",
  location: "Location (optional)",
};
function Form({ names, onSave, button, initial = {} }) {
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        onSave(Object.fromEntries(new FormData(e.currentTarget)));
      }}
    >
      {names.map((k) => (
        <label key={k}>
          {fields[k] || k}
          <input
            name={k}
            defaultValue={initial[k] ?? ""}
            type={
              k === "amount"
                ? "number"
                : ["date", "email", "password"].includes(k)
                  ? k
                  : "text"
            }
            required={k !== "location"}
            step={k === "amount" ? ".01" : undefined}
            min={k === "amount" ? ".01" : undefined}
            minLength={k === "password" ? 8 : 1}
            placeholder={k === "password" ? "At least 8 characters" : ""}
          />
        </label>
      ))}
      <button>{button}</button>
    </form>
  );
}
function History({ rows, edit, remove }) {
  const [filter, set] = useState({});
  const filtered = rows.filter(
    (t) =>
      (!filter.q ||
        (t.merchant + " " + t.category)
          .toLowerCase()
          .includes(filter.q.toLowerCase())) &&
      (!filter.category || t.category === filter.category) &&
      (!filter.from || t.date >= filter.from) &&
      (!filter.to || t.date <= filter.to) &&
      (!filter.min || +t.amount >= +filter.min) &&
      (!filter.max || +t.amount <= +filter.max),
  );
  return (
    <section>
      <div className="filters">
        {Object.entries({
          q: "Search",
          from: "From",
          to: "To",
          min: "Min ₹",
          max: "Max ₹",
          category: "Category",
        }).map(([k, v]) => {
          const props = {
            value: filter[k] || "",
            onChange: (e) => set({ ...filter, [k]: e.target.value }),
          };
          return (
            <label key={k}>
              {v}
              {k === "category" ? (
                <select {...props}>
                  <option value="">All</option>
                  {[...new Set(rows.map((t) => t.category))].map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
              ) : (
                <input
                  type={
                    k === "q"
                      ? "text"
                      : ["from", "to"].includes(k)
                        ? "date"
                        : "number"
                  }
                  {...props}
                />
              )}
            </label>
          );
        })}
      </div>
      <button className="link" onClick={() => set({})}>
        Reset filters
      </button>{" "}
      · {filtered.length} records
      <Rows rows={filtered} edit={edit} remove={remove} />
    </section>
  );
}
function App() {
  const go = useNavigate(),
    path = useLocation().pathname;
  const [user, U] = useState(null),
    [rows, R] = useState([]),
    [p, P] = useState({}),
    [feedback, F] = useState([]),
    [error, E] = useState(""),
    [busy, B] = useState(false),
    [editing, T] = useState(null),
    [notice, N] = useState("");
  const alerts = rows.filter((t) => t.unusual);
  function logout() {
    sessionStorage.removeItem("token");
    U(null);
    T(null);
    R([]);
    P({});
    F([]);
    go("/login");
  }
  async function run(fn) {
    E("");
    N("");
    B(true);
    try {
      await fn();
    } catch (e) {
      if ([401, 403].includes(e.response?.status)) logout();
      E(
        e.response?.data?.detail ||
          "Unable to complete this action. Check the API connection.",
      );
    } finally {
      B(false);
    }
  }
  async function reload() {
    const [user, rows, p, f] = await Promise.all(
      [
        "/auth/profile",
        "/transactions",
        "/analytics/dashboard",
        "/feedback/history",
      ].map((k) => api.get(k).then((r) => r.data)),
    );
    U(user);
    R(rows);
    P(p);
    F(f);
  }
  useEffect(() => {
    if (sessionStorage.token) run(reload);
  }, []);
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [path]);
  const reg = path === "/register";
  const status = (
    <>
      {busy && <div className="busy">Processing…</div>}
      {error && (
        <div role="alert" className="error">
          {error}
        </div>
      )}
      {notice && <div className="note">{notice}</div>}
    </>
  );
  if (!user)
    return (
      <div className="login">
        <section>
          {logo}
          <h1>{reg ? "Create your account" : "Welcome back"}</h1>
          <p>Understand unusual expenses in your own spending history.</p>
          {status}
          <Form
            key={String(reg)}
            names={reg ? ["name", "email", "password"] : ["email", "password"]}
            button={reg ? "Create account" : "Sign in"}
            onSave={(body) =>
              run(async () => {
                if (reg) await api.post("/auth/register", body);
                const { email, password } = body;
                sessionStorage.token = (
                  await api.post("/auth/login", { email, password })
                ).data.token;
                await reload();
                go("/");
              })
            }
          />
          <Link to={reg ? "/login" : "/register"} onClick={() => E("")}>
            {reg ? "Already registered? Sign in" : "Create account →"}
          </Link>
        </section>
      </div>
    );
  const props = { p, rows, alerts, feedback, run, reload };
  function mutate(fn, target, msg) {
    run(async () => {
      await fn();
      await reload();
      go(target);
      N(msg);
    });
  }
  return (
    <div className="shell">
      <aside>
        {logo}
        <nav>
          {nav.map(([href, label, Icon]) => (
            <NavLink
              key={href}
              to={href}
              end={href === "/"}
              onClick={() => {
                N("");
                E("");
              }}
            >
              <Icon size={19} />
              {label}
              {label === "Alerts" && <em>{alerts.length}</em>}
            </NavLink>
          ))}
        </nav>
        <button className="logout" onClick={logout}>
          <LogOut size={17} /> Sign out
        </button>
      </aside>
      <main>
        <header>
          <div>
            <small>PERSONAL FINANCE &nbsp; / &nbsp; {user.name}</small>
            <h1>
              {nav.find((n) => n[0] === path)?.[1] ||
                {
                  "/add": "Add transaction",
                  "/edit": "Edit transaction",
                  "/import": "Import CSV",
                }[path] ||
                "Alert details"}
            </h1>
          </div>
          <div className="flex gap-2">
            <Link className="btn secondary" to="/import">
              <Upload size={16} /> Import CSV
            </Link>
            <Link className="btn" to="/add">
              <Plus size={16} /> Add expense
            </Link>
          </div>
        </header>
        {status}
        {p.count <= p.minimum && (
          <div className="note">
            Building your baseline · {p.count} of {p.minimum} records. Totals
            are available immediately. Detection starts on purchase 91.
          </div>
        )}
        <Routes>
          <Route path="/" element={<Overview {...props} />} />
          <Route
            path="/history"
            element={
              <History
                rows={rows}
                edit={(t) => {
                  T(t);
                  go("/edit");
                }}
                remove={(id) => {
                  if (confirm("Delete this expense and its reviews?"))
                    mutate(
                      () => api.delete("/transactions/" + id),
                      "/history",
                      "Expense deleted",
                    );
                }}
              />
            }
          />
          {["/add", "/edit"].map((k) => (
            <Route
              key={k}
              path={k}
              element={
                k === "/edit" && !editing ? (
                  <Navigate to="/history" />
                ) : (
                  <section className="narrow">
                    <Form
                      key={k}
                      initial={
                        k === "/edit"
                          ? editing
                          : { date: new Date().toLocaleDateString("sv-SE") }
                      }
                      names={Object.keys(fields)}
                      button="Save expense"
                      onSave={(body) =>
                        mutate(
                          () =>
                            k === "/edit"
                              ? api.put("/transactions/" + editing.id, body)
                              : api.post("/transactions", body),
                          "/history",
                          "Expense saved and profile refreshed",
                        )
                      }
                    />
                  </section>
                )
              }
            />
          ))}
          <Route
            path="/import"
            element={
              <section className="narrow">
                <h2>Import your purchases</h2>
                <p>
                  UTF-8 CSV · up to 2 MB and 2,000 rows. Use YYYY-MM-DD dates
                  and positive INR amounts. Each import appends rows, including
                  duplicates. Use a fresh account for the demo.
                </p>
                <div className="flex gap-4">
                  <a href={api.defaults.baseURL + "/transactions/template"}>
                    Template ↓
                  </a>
                  <a
                    href={
                      api.defaults.baseURL + "/transactions/template?demo=true"
                    }
                  >
                    Demo CSV ↓
                  </a>
                </div>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    const body = new FormData(e.currentTarget);
                    mutate(
                      () => api.post("/transactions/upload", body),
                      "/",
                      "CSV imported and detection complete",
                    );
                  }}
                >
                  <input type="file" name="file" required accept=".csv" />
                  <button>Import and analyze</button>
                </form>
              </section>
            }
          />
          <Route
            path="/alerts"
            element={
              <>
                <section>
                  <h2>Isolation Forest</h2>
                  <p>
                    Scores above{" "}
                    {p.threshold?.toFixed(4) ?? "the personal cutoff"} trigger a
                    review. Scores are not probabilities. Scanning rebuilds the
                    chronological baseline without using feedback.
                  </p>
                  <button
                    onClick={() =>
                      mutate(
                        () => api.post("/ml/detect"),
                        path,
                        "Scan complete",
                      )
                    }
                  >
                    Run detection
                  </button>
                  <Rows rows={alerts} />
                </section>
                <section>
                  <h2>Review history</h2>
                  <Grid
                    records={feedback.map((f) => ({
                      transaction: f.transaction_id,
                      review: f.verdict,
                      recorded: f.created,
                    }))}
                  />
                </section>
              </>
            }
          />
          <Route path="/alerts/:id" element={<Detail {...props} />} />
          <Route path="/analytics" element={<Analytics {...props} />} />
          <Route path="/research" element={<Research run={run} />} />
          <Route
            path="/profile"
            element={
              <section className="narrow">
                <h2>{user.email}</h2>
                <Form
                  names={["name"]}
                  initial={user}
                  button="Update profile"
                  onSave={(body) =>
                    mutate(
                      () => api.put("/auth/profile", body),
                      path,
                      "Profile updated",
                    )
                  }
                />
              </section>
            }
          />
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")).render(
  <HashRouter>
    <App />
  </HashRouter>,
);
