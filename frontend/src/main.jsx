import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";
import pageBackground from "./index.jpg";
import pokeballIcon from "./icon.png";
import hdzAvatar from "./Members/hdz/hdz.jpg";
import ljhAvatar from "./Members/ljh/ljh.jpg";
import oycAvatar from "./Members/oyc/oyc.jpg";
import peterAvatar from "./Members/jyt/jyt.jpg";
import zxeAvatar from "./Members/zxe/zxe.jpg";
import zzxAvatar from "./Members/zzx/zzx.jpg";

const api = {
  meta: "/api/meta",
  summary: "/api/insights/summary",
  scatter: (x, y) => `/api/insights/scatter?x=${encodeURIComponent(x)}&y=${encodeURIComponent(y)}`,
  pokemon: (params) => `/api/pokemon?${new URLSearchParams(params)}`,
  evaluate: "/api/evaluate",
  evaluations: "/api/evaluations",
  favorites: "/api/favorites",
  favorite: (id) => `/api/favorites/${id}`,
  login: "/api/auth/login",
  register: "/api/auth/register",
  me: "/api/auth/me",
  logout: "/api/auth/logout",
};

const statKeys = ["hp", "attack", "defense", "sp_attack", "sp_defense", "speed"];
const statLabels = {
  hp: "HP",
  attack: "Attack",
  defense: "Defense",
  sp_attack: "Sp. Atk",
  sp_defense: "Sp. Def",
  speed: "Speed",
  base_total: "Base Total",
  height_m: "Height",
  weight_kg: "Weight",
  capture_rate: "Capture Rate",
  generation: "Generation",
};
const statColors = {
  hp: "#ef4444",
  attack: "#f97316",
  defense: "#22c55e",
  sp_attack: "#8b5cf6",
  sp_defense: "#14b8a6",
  speed: "#2563eb",
};
const typeNames = {
  bug: "Bug",
  dark: "Dark",
  dragon: "Dragon",
  electric: "Electric",
  fairy: "Fairy",
  fighting: "Fighting",
  fight: "Fighting",
  fire: "Fire",
  flying: "Flying",
  ghost: "Ghost",
  grass: "Grass",
  ground: "Ground",
  ice: "Ice",
  normal: "Normal",
  poison: "Poison",
  psychic: "Psychic",
  rock: "Rock",
  steel: "Steel",
  water: "Water",
};
const typeColors = {
  bug: "#719f3f",
  dark: "#4c3f3a",
  dragon: "#6f35fc",
  electric: "#f3c22f",
  fairy: "#d685ad",
  fighting: "#c84c31",
  fight: "#c84c31",
  fire: "#e56b2f",
  flying: "#7aa7d9",
  ghost: "#5d4b85",
  grass: "#4d9b45",
  ground: "#ba8f4a",
  ice: "#63bfc4",
  normal: "#8f8f79",
  poison: "#8e44ad",
  psychic: "#e25484",
  rock: "#a38c43",
  steel: "#7f9aa6",
  water: "#367dc3",
};

function label(key) {
  return statLabels[key] || typeNames[key] || key.replaceAll("_", " ");
}

function typeLabel(type) {
  return typeNames[type] || type || "Unknown";
}

function authHeaders() {
  const token = window.localStorage.getItem("pokebattle_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function getJson(url, options = {}) {
  const headers = { ...authHeaders(), ...(options.headers || {}) };
  const response = await fetch(url, { ...options, headers });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

function scaled(value, min, max, start, end) {
  if (max === min) return (start + end) / 2;
  return start + ((value - min) / (max - min)) * (end - start);
}

function drawAxes(ctx, width, height, margin) {
  ctx.strokeStyle = "#d7e0ea";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(margin.left, margin.top);
  ctx.lineTo(margin.left, height - margin.bottom);
  ctx.lineTo(width - margin.right, height - margin.bottom);
  ctx.stroke();
}

function useCanvas(draw, deps) {
  const ref = useRef(null);
  useEffect(() => {
    if (ref.current) draw(ref.current);
  }, deps);
  return ref;
}

function Header({ activeView, setActiveView, user, isGuest, setUser, setGuest }) {
  const views = [
    ["insights", "Insights"],
    ["evaluator", "Evaluator"],
    ["pokedex", "Pokedex"],
    ["compare", "Compare"],
    ["workflow", "Workflow"],
    ["about", "About Us"],
  ];
  return (
    <header className="topbar app-shell">
      <a className="brand" href="#" aria-label="PokeBattle Insight">
        <img className="brand-mark" src={pokeballIcon} alt="" aria-hidden="true" />
        <span>
          <strong>PokeBattle Insight</strong>
          <small>Data Arena</small>
        </span>
      </a>
      <nav className="tabs" aria-label="Main sections">
        {views.map(([view, title]) => (
          <button
            className={`tab ${activeView === view ? "is-active" : ""}`}
            key={view}
            onClick={() => setActiveView(view)}
          >
            {title}
          </button>
        ))}
      </nav>
      <div className="top-actions">
        <span className="status-dot"></span>
        <span>{user?.username || (isGuest ? "Guest Mode" : "Not Logged In")}</span>
        <button
          className="top-login-button"
          onClick={async () => {
            if (user) {
              await getJson(api.logout, { method: "POST" }).catch(() => null);
              window.localStorage.removeItem("pokebattle_token");
              setUser(null);
            }
            setGuest(false);
          }}
        >
          {user || isGuest ? "Switch" : "Login"}
        </button>
      </div>
    </header>
  );
}

function AppMasthead() {
  return (
    <section className="site-masthead">
      <span className="masthead-spark">*</span>
      <div>
        <h1>PokeBattle Insight</h1>
        <p>Data analytics / Battle evaluation / Pokemon index</p>
      </div>
      <span className="masthead-spark">*</span>
    </section>
  );
}

function PageHero({ kind, kicker, title, subtitle, count, imageItem }) {
  return (
    <section className={`page-hero hero-${kind}`}>
      <div>
        <span className="section-kicker">{kicker}</span>
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </div>
      {kind === "insights" && (
        <div className="hero-orb" aria-hidden="true">
          <span className="spark spark-one"></span>
          <span className="spark spark-two"></span>
          <PokemonImage item={imageItem} className="hero-pokemon" decorative />
        </div>
      )}
      {kind === "pokedex" && (
        <div className="hero-pokedex-side" aria-hidden="true">
          <PokemonImage item={imageItem} className="hero-pokemon" decorative />
          <div className="dex-counter">
            <span>{count}</span>
            <small>Matched</small>
          </div>
        </div>
      )}
    </section>
  );
}

function CardHead({ kicker, title, children }) {
  return (
    <div className="card-head">
      <div>
        <span className="section-kicker">{kicker}</span>
        <h2>{title}</h2>
      </div>
      {children}
    </div>
  );
}

function LoginPage({ setUser, setGuest }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");

  async function submit(event) {
    event.preventDefault();
    setMessage("");
    try {
      const data = await getJson(mode === "login" ? api.login : api.register, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      window.localStorage.setItem("pokebattle_token", data.token);
      setUser(data.user);
      setGuest(false);
      setPassword("");
    } catch {
      setMessage(mode === "login" ? "Incorrect username or password. Please try again." : "Registration failed. Length(Username: 3-32; password: 4-128).");
      setPassword("");
    }
  }

  function continueAsGuest() {
    window.localStorage.removeItem("pokebattle_token");
    setUser(null);
    setGuest(true);
  }

  return (
    <main className="login-page">
      <header className="login-topbar">
        <div className="login-brand">
          <img className="brand-mark" src={pokeballIcon} alt="" aria-hidden="true" />
          <strong>PokeBattle Insight</strong>
        </div>
        <button className="language-button" type="button">English</button>
      </header>
      <section className="login-shell">
        <form className="login-card" onSubmit={submit}>
          <div className="login-title">
            <img className="mini-ball" src={pokeballIcon} alt="" aria-hidden="true" />
            <h1>{mode === "login" ? "Welcome back" : "Create account"}</h1>
            <p>{mode === "login" ? "Sign in to continue your battle analytics journey" : "Register to save your archives and favorite Pokemon"}</p>
          </div>
          <div className="login-tabs" role="tablist" aria-label="Login mode">
            <button className={mode === "login" ? "is-active" : ""} type="button" onClick={() => setMode("login")}>Login</button>
            <button className={mode === "register" ? "is-active" : ""} type="button" onClick={() => setMode("register")}>Register</button>
          </div>
          <label>Username
            <span className="login-input-wrap">
              <span aria-hidden="true">ID</span>
              <input value={username} onChange={(event) => setUsername(event.target.value)} placeholder="Enter your username" />
            </span>
          </label>
          <label>Password
            <span className="login-input-wrap">
              <span aria-hidden="true">PW</span>
              <input value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Enter your password" type="password" />
            </span>
          </label>
          <div className="login-options">
            <label className="remember-option"><input type="checkbox" defaultChecked /> Remember me</label>
            <button type="button">Forgot password?</button>
          </div>
          <button className="login-submit" type="submit">{mode === "login" ? "Login" : "Register"}</button>
          <div className="login-divider"><span>OR</span></div>
          <button className="guest-button" type="button" onClick={continueAsGuest}>Continue as Guest</button>
          <p className="switch-auth">
            {mode === "login" ? "Don't have an account?" : "Already have an account?"}
            <button type="button" onClick={() => setMode(mode === "login" ? "register" : "login")}>
              {mode === "login" ? "Register" : "Login"}
            </button>
          </p>
          {message && <span className="auth-message">{message}</span>}
        </form>
      </section>
    </main>
  );
}

function PokemonImage({ item, className = "", decorative = false }) {
  if (!item?.image_url) {
    return (
      <span
        className={`pokemon-image pokemon-image-fallback ${className}`}
        style={{ "--avatar-color": typeColors[item?.type1] || "#2563eb" }}
        aria-hidden={decorative}
      ></span>
    );
  }
  return (
    <span className={`pokemon-image ${className}`}>
      <img src={item.image_url} alt={decorative ? "" : item.name} loading="lazy" />
    </span>
  );
}

function SimilarPokemonCard({ item }) {
  return (
    <section className="card similar-template-card">
      <CardHead kicker="Template" title="Similar Pokemon Template" />
      <div className="similar-template-body">
        <PokemonImage item={item} className="similar-template-image" />
        <div className="similar-template-info">
          <span>Closest real Pokemon match</span>
          <strong>{item?.name || "Matching"}</strong>
          <small>{item ? `${item.similarity}% similar Base total ${item.base_total}` : "Adjust the stats to match a real Pokemon in real time"}</small>
          {item && <TypePills item={item} />}
        </div>
      </div>
    </section>
  );
}

function MetricGrid({ cards }) {
  const config = [
    ["pokemon", "Pokemon Count", "Pokemon included in the dataset", "/pokemon-images/0001_bulbasaur.png", "#22c55e"],
    ["legendary", "Legendary Pokemon", "Rare and high-power Pokemon", "/pokemon-images/0150_mewtwo.png", "#8b5cf6"],
    ["types", "Type Count", "Primary type coverage", "/pokemon-images/0133_eevee.png", "#f97316"],
    ["average_base_total", "Average Base Total", "Overall battle baseline", "/pokemon-images/0025_pikachu.png", "#facc15"],
  ];
  return (
    <div className="metric-grid">
      {config.map(([key, title, desc, imageUrl, color]) => (
        <article className="metric" key={key}>
          <span className="metric-icon" style={{ "--metric-color": color }}>
            <img src={imageUrl} alt="" loading="lazy" />
          </span>
          <div>
            <span>{title}</span>
            <strong>{cards?.[key] ?? "-"}</strong>
            <p>{desc}</p>
          </div>
        </article>
      ))}
    </div>
  );
}

function GenerationChart({ items }) {
  const ref = useCanvas((canvas) => {
    const ctx = canvas.getContext("2d");
    const width = canvas.width;
    const height = canvas.height;
    const margin = { top: 22, right: 24, bottom: 46, left: 48 };
    ctx.clearRect(0, 0, width, height);
    drawAxes(ctx, width, height, margin);
    if (!items.length) return;
    const maxValue = Math.max(...items.map((item) => item.count), 1);
    const innerWidth = width - margin.left - margin.right;
    const gap = innerWidth / items.length;
    const barWidth = gap * 0.62;
    items.forEach((item, index) => {
      const x = margin.left + index * gap + (gap - barWidth) / 2;
      const y = scaled(item.count, 0, maxValue, height - margin.bottom, margin.top);
      const barHeight = height - margin.bottom - y;
      const gradient = ctx.createLinearGradient(0, y, 0, height - margin.bottom);
      gradient.addColorStop(0, "#2563eb");
      gradient.addColorStop(1, "#14b8a6");
      ctx.fillStyle = gradient;
      ctx.beginPath();
      ctx.roundRect(x, y, barWidth, barHeight, 8);
      ctx.fill();
      ctx.fillStyle = "#64748b";
      ctx.font = "700 12px Segoe UI";
      ctx.textAlign = "center";
      ctx.fillText(`Gen ${item.generation}`, x + barWidth / 2, height - 20);
      ctx.fillText(String(item.count), x + barWidth / 2, y - 8);
    });
    ctx.textAlign = "left";
  }, [items]);
  return <canvas ref={ref} width="680" height="300"></canvas>;
}

function scatterStats(data) {
  if (!data?.items?.length) return null;
  const xs = data.items.map((item) => item.x);
  const ys = data.items.map((item) => item.y);
  const avgX = xs.reduce((sum, value) => sum + value, 0) / xs.length;
  const avgY = ys.reduce((sum, value) => sum + value, 0) / ys.length;
  const covariance = data.items.reduce((sum, item) => sum + (item.x - avgX) * (item.y - avgY), 0);
  const varianceX = data.items.reduce((sum, item) => sum + (item.x - avgX) ** 2, 0);
  const varianceY = data.items.reduce((sum, item) => sum + (item.y - avgY) ** 2, 0);
  const slope = varianceX ? covariance / varianceX : 0;
  const intercept = avgY - slope * avgX;
  const correlation = varianceX && varianceY ? covariance / Math.sqrt(varianceX * varianceY) : 0;
  const strength = Math.abs(correlation) >= 0.65 ? "high" : Math.abs(correlation) >= 0.35 ? "medium" : "low";
  return { correlation, slope, intercept, strength };
}

function ScatterTips({ data }) {
  const stats = scatterStats(data);
  if (!stats) return null;
  const direction = stats.correlation > 0.08 ? "positive" : stats.correlation < -0.08 ? "negative" : "weak";
  const xLabel = label(data.x);
  const yLabel = label(data.y);
  const relationship =
    direction === "positive"
      ? `${yLabel} tends to increase as ${xLabel} increases.`
      : direction === "negative"
        ? `${yLabel} tends to decrease as ${xLabel} increases.`
        : `${xLabel} and ${yLabel} do not show a strong linear pattern.`;
  const knownTip = data.x === "weight_kg" && data.y === "hp"
    ? "In this dataset, heavier Pokemon often have higher HP, showing a roughly positive relationship between weight and durability."
    : null;
  return (
    <div className="scatter-tips">
      <strong>Quick Tips</strong>
      <ul>
        <li>{relationship}</li>
        <li>The current correlation is {stats.strength} ({stats.correlation.toFixed(2)}), so the trend line should be read as a guide rather than a strict rule.</li>
        {knownTip && <li>{knownTip}</li>}
      </ul>
    </div>
  );
}

function ScatterChart({ data }) {
  const ref = useCanvas((canvas) => {
    const ctx = canvas.getContext("2d");
    const width = canvas.width;
    const height = canvas.height;
    const margin = { top: 30, right: 28, bottom: 56, left: 62 };
    ctx.clearRect(0, 0, width, height);
    drawAxes(ctx, width, height, margin);
    if (!data?.items?.length) return;
    const xs = data.items.map((item) => item.x);
    const ys = data.items.map((item) => item.y);
    const minX = Math.min(...xs);
    const maxX = Math.max(...xs);
    const minY = Math.min(...ys);
    const maxY = Math.max(...ys);
    const stats = scatterStats(data);
    const { slope, intercept, correlation } = stats;
    const trendY1 = slope * minX + intercept;
    const trendY2 = slope * maxX + intercept;
    const trendStartX = scaled(minX, minX, maxX, margin.left + 10, width - margin.right - 10);
    const trendEndX = scaled(maxX, minX, maxX, margin.left + 10, width - margin.right - 10);
    const trendStartY = scaled(trendY1, minY, maxY, height - margin.bottom - 10, margin.top + 10);
    const trendEndY = scaled(trendY2, minY, maxY, height - margin.bottom - 10, margin.top + 10);
    ctx.fillStyle = "#64748b";
    ctx.font = "700 13px Segoe UI";
    ctx.fillText(label(data.y), 14, margin.top + 4);
    ctx.fillText(label(data.x), width - 120, height - 14);
    data.items.forEach((item) => {
      const x = scaled(item.x, minX, maxX, margin.left + 10, width - margin.right - 10);
      const y = scaled(item.y, minY, maxY, height - margin.bottom - 10, margin.top + 10);
      ctx.beginPath();
      ctx.fillStyle = item.legendary ? "#ef4444" : (typeColors[item.type] || "#2563eb");
      ctx.globalAlpha = item.legendary ? 0.9 : 0.62;
      ctx.arc(x, y, item.legendary ? 5.5 : 3.8, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.globalAlpha = 1;
    ctx.strokeStyle = "#111827";
    ctx.lineWidth = 3;
    ctx.setLineDash([8, 7]);
    ctx.beginPath();
    ctx.moveTo(trendStartX, trendStartY);
    ctx.lineTo(trendEndX, trendEndY);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = "rgba(17, 24, 39, 0.86)";
    ctx.fillRect(margin.left + 8, margin.top + 8, 232, 42);
    ctx.fillStyle = "#ffffff";
    ctx.font = "800 14px Segoe UI";
    const strength = stats.strength[0].toUpperCase() + stats.strength.slice(1);
    ctx.fillText(`Correlation: ${strength} (${correlation.toFixed(2)})`, margin.left + 20, margin.top + 34);
  }, [data]);
  return <canvas className="fixed-ratio-canvas" ref={ref} width="980" height="520"></canvas>;
}

function TypeRanking({ items }) {
  const maxValue = Math.max(...items.map((item) => item.average_base_total), 1);
  return (
    <div className="type-ranking">
      {items.map((item) => {
        const color = typeColors[item.type] || "#2563eb";
        const width = Math.max(8, item.average_base_total / maxValue * 100);
        return (
          <div className="type-row-item" key={item.type} style={{ "--type-color": color, "--type-width": `${width}%` }}>
            <span className="type-label" style={{ background: color }}>{typeLabel(item.type)}</span>
            <span className="progress-track">
              <span className="progress-fill"></span>
            </span>
            <span className="type-score">{item.average_base_total.toFixed(1)}</span>
          </div>
        );
      })}
    </div>
  );
}

function Heatmap() {
  const matrix = [
    [1, 0.42, 0.58, 0.38, 0.53, 0.28],
    [0.42, 1, 0.35, 0.47, 0.31, 0.62],
    [0.58, 0.35, 1, 0.29, 0.68, 0.18],
    [0.38, 0.47, 0.29, 1, 0.46, 0.52],
    [0.53, 0.31, 0.68, 0.46, 1, 0.25],
    [0.28, 0.62, 0.18, 0.52, 0.25, 1],
  ];
  return (
    <div className="heatmap-grid">
      <span className="heat-label"></span>
      {statKeys.map((key) => <span className="heat-label" key={key}>{label(key)}</span>)}
      {statKeys.map((rowKey, rowIndex) => (
        <React.Fragment key={rowKey}>
          <span className="heat-label">{label(rowKey)}</span>
          {statKeys.map((colKey, colIndex) => {
            const value = matrix[rowIndex][colIndex];
            return (
              <span
                className="heat-cell"
                key={`${rowKey}-${colKey}`}
                style={{ background: `rgba(37,99,235,${0.26 + value * 0.74})` }}
              >
                {value.toFixed(2)}
              </span>
            );
          })}
        </React.Fragment>
      ))}
    </div>
  );
}

function TopPokemon({ items }) {
  return (
    <div className="rank-list">
      {items.map((item, index) => (
        <div className="rank-item" key={item.name}>
          <span className="rank-number">{index + 1}</span>
          <PokemonImage item={item} className="rank-image" />
          <div>
            <strong>{item.name}</strong>
          </div>
          <strong>{item.base_total}</strong>
        </div>
      ))}
    </div>
  );
}

function InsightsPage({ meta, summary }) {
  const [xAxis, setXAxis] = useState("weight_kg");
  const [yAxis, setYAxis] = useState("hp");
  const [scatter, setScatter] = useState(null);

  useEffect(() => {
    getJson(api.scatter(xAxis, yAxis)).then(setScatter).catch(console.error);
  }, [xAxis, yAxis]);

  return (
    <section className="view is-active">
      <PageHero
        kind="insights"
        kicker="Insights"
        title="Data Insights"
        subtitle="Start with type strength, generation spread, and top Pokemon, then explore deeper stat relationships."
        imageItem={summary?.top_pokemon?.[0]}
      />
      <div className="insight-priority-layout">
        <section className="card ranking-card type-showcase">
          <CardHead kicker="Type Power" title="Type Strength Ranking" />
          <TypeRanking items={summary?.top_types || []} />
        </section>
        <section className="card chart-card">
          <CardHead kicker="Generation" title="Generation Distribution" />
          <GenerationChart items={summary?.generation_counts || []} />
        </section>
        <section className="card top-pokemon-card">
          <CardHead kicker="Ranking" title="Strongest Pokemon" />
          <TopPokemon items={summary?.top_pokemon || []} />
        </section>
        <section className="card chart-card scatter-card">
          <CardHead kicker="Explorer" title="Stat Correlation Scatterplot">
            <div className="axis-controls">
              <label>X Axis
                <select value={xAxis} onChange={(event) => setXAxis(event.target.value)}>
                  {(meta?.scatter_columns || []).map((key) => <option value={key} key={key}>{label(key)}</option>)}
                </select>
              </label>
              <label>Y Axis
                <select value={yAxis} onChange={(event) => setYAxis(event.target.value)}>
                  {(meta?.scatter_columns || []).map((key) => <option value={key} key={key}>{label(key)}</option>)}
                </select>
              </label>
            </div>
          </CardHead>
          <ScatterChart data={scatter} />
          <ScatterTips data={scatter} />
        </section>
        <section className="card heatmap-card insight-bottom-card">
          <CardHead kicker="Correlation" title="Six-Stat Heatmap" />
          <Heatmap />
        </section>
      </div>
    </section>
  );
}

function scoreFromStats(values) {
  const total = statKeys.reduce((sum, key) => sum + Number(values[key] || 0), 0);
  const profiles = {
    "Physical Sweeper": values.attack * 0.42 + values.speed * 0.38 + values.hp * 0.08 + values.defense * 0.06 + values.sp_defense * 0.06,
    "Special Sweeper": values.sp_attack * 0.42 + values.speed * 0.38 + values.hp * 0.08 + values.defense * 0.06 + values.sp_defense * 0.06,
    Wall: values.hp * 0.32 + values.defense * 0.28 + values.sp_defense * 0.28 + Math.max(values.attack, values.sp_attack) * 0.07 + values.speed * 0.05,
    "Bulky Attacker": Math.max(values.attack, values.sp_attack) * 0.32 + values.hp * 0.22 + Math.max(values.defense, values.sp_defense) * 0.2 + values.speed * 0.16 + Math.min(values.defense, values.sp_defense) * 0.1,
    Balanced: total / statKeys.length,
  };
  const [scoreProfile, rawScore] = Object.entries(profiles).sort((a, b) => b[1] - a[1])[0];
  return { total, score: Math.round(Math.max(0, Math.min(rawScore / 255 * 100, 100))), scoreProfile };
}

function tierFromScore(score) {
  if (score >= 85) return { label: "S Elite Power", color: "#ef4444" };
  if (score >= 70) return { label: "A Excellent Power", color: "#f97316" };
  if (score >= 55) return { label: "B Reliable Power", color: "#2563eb" };
  if (score >= 40) return { label: "C Standard Power", color: "#22c55e" };
  return { label: "D Needs Investment", color: "#64748b" };
}

function roleFromStats(values) {
  const roles = [];
  const attackPower = Math.max(values.attack, values.sp_attack);
  const defensePower = Math.max(values.defense, values.sp_defense);
  const average = statKeys.reduce((sum, key) => sum + values[key], 0) / statKeys.length;
  const variance = statKeys.reduce((sum, key) => sum + Math.abs(values[key] - average), 0) / statKeys.length;
  if (attackPower >= 140) roles.push("Offense");
  if (defensePower >= 130 || (values.hp >= 140 && defensePower >= 110)) roles.push("Defense");
  if (values.speed >= 135) roles.push("Speed");
  if (variance <= 24) roles.push("Balanced");
  if (!roles.length) roles.push(attackPower >= defensePower ? "Offensive Build" : "Bulk Build");
  return roles;
}

function profileLabel(profile) {
  const labels = {
    "Physical Sweeper": "Physical Sweeper",
    "Special Sweeper": "Special Sweeper",
    Wall: "Defensive Core",
    "Bulky Attacker": "Bulky Attacker",
    Balanced: "Balanced Teammate",
  };
  return labels[profile] || profile;
}

function buildEvaluationAdvice(name, stats, score, roles, strongest, weakest, profile) {
  const displayName = name || "This Pokemon";
  const roleName = profileLabel(profile);
  const lead = `${displayName} is best suited as a ${roleName}, with an overall score of ${score}.`;

  const profileAdvice = {
    "Physical Sweeper": "Build around Attack and Speed so it can pressure first, clean weakened targets, and break fragile opponents.",
    "Special Sweeper": "Build around Sp. Atk and Speed so it can act as a fast ranged damage source.",
    Wall: "Use it as a defensive pivot that can switch into hits, slow down key threats, and protect damage dealers.",
    "Bulky Attacker": "Use a bulky offense setup so it can take some damage while steadily pressuring the opponent.",
    Balanced: "Use it as a flexible teammate that can shift between offense, bulk, and utility depending on team needs.",
  };

  const weaknessAdvice = {
    hp: "Because HP is low, avoid repeated defensive switch-ins unless it has protection or recovery support.",
    attack: "Because Attack is low, avoid making it the main physical attacker; lean on special damage or utility instead.",
    defense: "Because Defense is low, be careful against strong physical attackers and reduce direct hits with speed or teammate support.",
    sp_attack: "Because Sp. Atk is low, avoid making it the main special attacker; consider physical pressure or utility.",
    sp_defense: "Because Sp. Def is low, avoid taking strong special attacks directly and pair it with a teammate that can absorb them.",
    speed: "Because Speed is low, it fits better as a slower bulky presence than as a fast cleaner.",
  };

  return `${lead} Its strongest stat is ${label(strongest)}, while ${label(weakest)} is the main limitation. ${profileAdvice[profile] || profileAdvice.Balanced} ${weaknessAdvice[weakest]}`;
}

function RadarChart({ values }) {
  const ref = useCanvas((canvas) => {
    const ctx = canvas.getContext("2d");
    const width = canvas.width;
    const height = canvas.height;
    const centerX = width / 2;
    const centerY = height / 2 + 14;
    const radius = Math.min(width, height) * 0.34;
    ctx.clearRect(0, 0, width, height);

    for (let ring = 1; ring <= 5; ring += 1) {
      ctx.beginPath();
      statKeys.forEach((key, index) => {
        const angle = -Math.PI / 2 + index * Math.PI * 2 / statKeys.length;
        const r = radius * ring / 5;
        const x = centerX + Math.cos(angle) * r;
        const y = centerY + Math.sin(angle) * r;
        if (index === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.closePath();
      ctx.strokeStyle = ring === 5 ? "#b7c3d0" : "#dce5ee";
      ctx.stroke();
    }

    statKeys.forEach((key, index) => {
      const angle = -Math.PI / 2 + index * Math.PI * 2 / statKeys.length;
      const x = centerX + Math.cos(angle) * radius;
      const y = centerY + Math.sin(angle) * radius;
      ctx.beginPath();
      ctx.moveTo(centerX, centerY);
      ctx.lineTo(x, y);
      ctx.strokeStyle = "#e2e8f0";
      ctx.stroke();
      ctx.fillStyle = statColors[key];
      ctx.font = "800 13px Segoe UI";
      ctx.textAlign = "center";
      ctx.fillText(label(key), centerX + Math.cos(angle) * (radius + 38), centerY + Math.sin(angle) * (radius + 28));
    });

    ctx.beginPath();
    statKeys.forEach((key, index) => {
      const angle = -Math.PI / 2 + index * Math.PI * 2 / statKeys.length;
      const r = radius * Math.min(values[key] || 0, 255) / 255;
      const x = centerX + Math.cos(angle) * r;
      const y = centerY + Math.sin(angle) * r;
      if (index === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.closePath();
    ctx.fillStyle = "rgba(37, 99, 235, 0.2)";
    ctx.strokeStyle = "#2563eb";
    ctx.lineWidth = 3;
    ctx.fill();
    ctx.stroke();
    ctx.lineWidth = 1;
  }, [values]);
  return <canvas ref={ref} width="560" height="450"></canvas>;
}

function EvaluatorPage({ user }) {
  const [name, setName] = useState("Thunder Hound");
  const [stats, setStats] = useState({ hp: 164, attack: 140, defense: 120, sp_attack: 150, sp_defense: 125, speed: 135 });
  const [saved, setSaved] = useState([]);
  const [openedSavedId, setOpenedSavedId] = useState(null);
  const [backendResult, setBackendResult] = useState(null);
  const [isPredicting, setIsPredicting] = useState(false);
  const { total, score, scoreProfile } = useMemo(() => scoreFromStats(stats), [stats]);
  const tier = tierFromScore(score);
  const roles = roleFromStats(stats);
  const strongest = statKeys.reduce((best, key) => stats[key] > stats[best] ? key : best, statKeys[0]);
  const weakest = statKeys.reduce((low, key) => stats[key] < stats[low] ? key : low, statKeys[0]);
  const legendaryPercent = backendResult ? Math.round(backendResult.legendary_probability * 100) : null;
  const activeProfile = backendResult?.score_profile || scoreProfile;

  async function loadSaved() {
    if (!user) {
      setSaved([]);
      return;
    }
    const data = await getJson(api.evaluations);
    setSaved(data.items);
  }

  useEffect(() => {
    loadSaved().catch(console.error);
  }, [user]);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      setIsPredicting(true);
      getJson(api.evaluate, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ custom_name: name || "Unnamed Pokemon", ...stats, save: false }),
        signal: controller.signal,
      })
        .then(setBackendResult)
        .catch((error) => {
          if (error.name !== "AbortError") console.error(error);
        })
        .finally(() => setIsPredicting(false));
    }, 300);

    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [name, stats]);

  async function saveEvaluation() {
    if (!user) {
      window.alert("Guest mode cannot save evaluations. Please log in or register first.");
      return;
    }
    const result = await getJson(api.evaluate, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ custom_name: name || "Unnamed Pokemon", ...stats, save: true }),
    });
    setBackendResult(result);
    await loadSaved();
    setOpenedSavedId(result.eval_id ?? null);
  }

  async function openSaved(item) {
    if (openedSavedId === item.eval_id) {
      setOpenedSavedId(null);
      return;
    }
    const loadedStats = Object.fromEntries(statKeys.map((key) => [key, item[key]]));
    setOpenedSavedId(item.eval_id);
    setName(item.custom_name);
    setStats(loadedStats);
    const result = await getJson(api.evaluate, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ custom_name: item.custom_name, ...loadedStats, save: false }),
    });
    setBackendResult({ ...result, eval_id: item.eval_id, created_at: item.created_at });
  }

  return (
    <section className="view is-active">
      <PageHero
        kind="evaluator"
        kicker="Evaluator"
        title="Battle Evaluation"
        subtitle="Adjust the six core stats to generate scores, tiers, roles, and battle recommendations in real time."
      />
      <div className="evaluator-layout">
        <div className="evaluator-column evaluator-input-column">
          <section className="card input-card">
            <CardHead kicker="Custom Build" title="Six-Stat Input" />
            <label className="field">
              Pokemon Name
              <input value={name} onChange={(event) => setName(event.target.value)} type="text" maxLength="50" />
            </label>
            <div className="slider-grid">
              {statKeys.map((key) => (
                <label className="slider-row" key={key}>
                  <span>{label(key)}</span>
                  <input
                    type="range"
                    min="0"
                    max="255"
                    value={stats[key]}
                    style={{ "--slider-color": statColors[key], "--slider-percent": `${stats[key] / 255 * 100}%` }}
                    onChange={(event) => setStats((current) => ({ ...current, [key]: Number(event.target.value) }))}
                  />
                  <strong className="slider-value">{stats[key]} / 255</strong>
                </label>
              ))}
            </div>
            <button className="primary-button" onClick={saveEvaluation}>Save Evaluation</button>
          </section>
        </div>
        <div className="evaluator-column evaluator-result-column">
          <SimilarPokemonCard item={backendResult?.similar_pokemon} />
          <section className="card radar-card">
            <CardHead kicker="Radar" title="Stat Radar" />
            <RadarChart values={stats} />
          </section>
          <section className="card score-card">
            <CardHead kicker="Result" title="Overall Evaluation" />
            <div className="result-box">
              <div className="score-ring" style={{ "--score": score, "--score-color": tier.color }}>
                <div><strong>{score}</strong><span>/ 100</span></div>
              </div>
              <span className="tier-badge" style={{ background: tier.color }}>{tier.label}</span>
              <div className="legendary-panel" style={{ "--legendary-score": legendaryPercent ?? 0 }}>
                <div>
                  <span>Legendary Prediction</span>
                  <strong>{legendaryPercent === null ? (isPredicting ? "Calculating" : "--") : `${legendaryPercent}%`}</strong>
                </div>
                <div className="legendary-track">
                  <span style={{ width: `${legendaryPercent ?? 0}%` }}></span>
                </div>
                <p>{backendResult ? backendResult.predicted_tier : "The system is estimating legendary potential from the current stats."}</p>
              </div>
              <div className="role-tags">{roles.map((role) => <span key={role}>{role}</span>)}</div>
              <p className="conclusion">
                {buildEvaluationAdvice(name, stats, backendResult?.battle_score || score, roles, strongest, weakest, activeProfile)}
              </p>
              <div className="detail-meta">
                <div className="detail-meta-row"><span>Base Total</span><strong>{total}</strong></div>
                <div className="detail-meta-row"><span>Recommended Role</span><strong>{profileLabel(activeProfile)}</strong></div>
                {backendResult && <div className="detail-meta-row"><span>Predicted Tier</span><strong>{backendResult.predicted_tier}</strong></div>}
                {backendResult && <div className="detail-meta-row"><span>Legendary Potential</span><strong>{legendaryPercent}%</strong></div>}
              </div>
            </div>
          </section>
          <section className="card saved-card">
            <CardHead kicker="Archive" title="Saved Evaluations" />
            <div className="saved-list">
              {!user && <p className="muted">Log in to save and reopen evaluations from your archive.</p>}
              {user && saved.length ? saved.map((item) => (
                <article className={`saved-item saved-record ${openedSavedId === item.eval_id ? "is-open" : ""}`} key={item.eval_id}>
                  <button className="saved-record-head" onClick={() => openSaved(item)}>
                    <div>
                      <strong>{item.custom_name}</strong>
                      <span className="muted">{item.predicted_tier} / {item.battle_role} / {item.created_at}</span>
                    </div>
                    <span className="saved-total">
                      <small>Total</small>
                      <strong>{item.base_total}</strong>
                    </span>
                    <span className="saved-open-label">{openedSavedId === item.eval_id ? "Close" : "Open"}</span>
                  </button>
                  <div className="saved-stat-chips" aria-label={`${item.custom_name} saved stats`}>
                    {statKeys.map((key) => <span key={key}>{label(key)} <strong>{item[key]}</strong></span>)}
                  </div>
                  {openedSavedId === item.eval_id && (
                    <div className="saved-expanded">
                      <div className="saved-expanded-grid">
                        {statKeys.map((key) => (
                          <div className="saved-expanded-stat" key={key}>
                            <span>{label(key)}</span>
                            <span className="detail-stat-bar"><span style={{ width: `${Math.min(item[key], 255) / 255 * 100}%`, background: statColors[key] }}></span></span>
                            <strong>{item[key]}</strong>
                          </div>
                        ))}
                      </div>
                      <div className="saved-expanded-meta">
                        <div><span>Tier</span><strong>{item.predicted_tier}</strong></div>
                        <div><span>Role</span><strong>{item.battle_role}</strong></div>
                        <div><span>Legendary</span><strong>{Math.round(item.legendary_probability * 100)}%</strong></div>
                      </div>
                      <button className="saved-close-button" onClick={() => setOpenedSavedId(null)}>Close Card</button>
                    </div>
                  )}
                </article>
              )) : user && <p className="muted">No saved evaluations yet.</p>}
            </div>
          </section>
        </div>
      </div>
    </section>
  );
}

function TypePills({ item }) {
  return (
    <span className="type-pills">
      {[item.type1, item.type2].filter(Boolean).map((type) => (
        <span className="type-pill" style={{ background: typeColors[type] || "#2563eb" }} key={type}>{typeLabel(type)}</span>
      ))}
    </span>
  );
}

function PokemonDetail({ item, isFavorite, onToggleFavorite, user }) {
  if (!item) return <p className="muted">Select a Pokemon to view details.</p>;
  return (
    <>
      <PokemonImage item={item} className="detail-avatar" />
      <div className="detail-title">
        <span className="pokemon-id">#{String(item.pokedex_number).padStart(3, "0")}</span>
        <h2>{item.name}</h2>
        <TypePills item={item} />
        <button className={`favorite-button ${isFavorite ? "is-active" : ""}`} onClick={() => onToggleFavorite(item)}>
          {isFavorite ? "Saved Favorite" : "Add Favorite"}
        </button>
      </div>
      <div className="detail-meta">
        <div className="detail-meta-row"><span>Classification</span><strong>{item.classification || "Pokemon"}</strong></div>
        <div className="detail-meta-row"><span>Generation</span><strong>Gen {item.generation}</strong></div>
        <div className="detail-meta-row"><span>Height</span><strong>{item.height_m ?? "N/A"} m</strong></div>
        <div className="detail-meta-row"><span>Weight</span><strong>{item.weight_kg ?? "N/A"} kg</strong></div>
        <div className="detail-meta-row"><span>Capture Rate</span><strong>{item.capture_rate ?? "N/A"}</strong></div>
        <div className="detail-meta-row"><span>Legendary Status</span><strong>{item.is_legendary ? "Legendary" : "Non-Legendary"}</strong></div>
        <div className="detail-meta-row"><span>Base Total</span><strong>{item.base_total}</strong></div>
      </div>
      <div className="detail-stat-list">
        {statKeys.map((key) => (
          <div className="detail-stat" key={key}>
            <span>{label(key)}</span>
            <span className="detail-stat-bar"><span style={{ width: `${Math.min(item[key], 255) / 255 * 100}%`, background: statColors[key] }}></span></span>
            <strong>{item[key]}</strong>
          </div>
        ))}
      </div>
    </>
  );
}

function PokedexPage({ meta, user }) {
  const [filters, setFilters] = useState({ search: "", type_name: "", generation: "", legendary: "" });
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [selected, setSelected] = useState(null);
  const [favoriteIds, setFavoriteIds] = useState([]);
  const [favoriteItems, setFavoriteItems] = useState([]);

  useEffect(() => {
    const params = { ...filters, limit: "100" };
    Object.keys(params).forEach((key) => params[key] === "" && delete params[key]);
    getJson(api.pokemon(params)).then((data) => {
      setItems(data.items);
      setTotal(data.total);
      setSelected((current) => data.items.find((item) => item.pokedex_number === current?.pokedex_number) || data.items[0] || null);
    }).catch(console.error);
  }, [filters]);

  async function loadFavorites() {
    if (!user) {
      setFavoriteIds([]);
      setFavoriteItems([]);
      return;
    }
    const data = await getJson(api.favorites);
    setFavoriteIds(data.favorite_ids);
    setFavoriteItems(data.items || []);
  }

  useEffect(() => {
    loadFavorites().catch(console.error);
  }, [user]);

  async function toggleFavorite(item) {
    if (!item) return;
    if (!user) {
      window.alert("Guest mode cannot save favorites. Please log in or register first.");
      return;
    }
    const isFavorite = favoriteIds.includes(item.pokedex_number);
    await getJson(api.favorite(item.pokedex_number), { method: isFavorite ? "DELETE" : "POST" });
    await loadFavorites();
  }

  function updateFilter(key, value) {
    setFilters((current) => ({ ...current, [key]: value }));
  }

  return (
    <section className="view is-active">
      <PageHero
        kind="pokedex"
        kicker="Pokedex"
        title="Pokedex Browser"
        subtitle="Search and filter Pokemon by type, generation, stats, and detailed profile data."
        count={total}
        imageItem={selected || items[0]}
      />
      <section className="card filter-card">
        <div className="filters">
          <label className="search-field">Search
            <input value={filters.search} onChange={(event) => updateFilter("search", event.target.value)} type="search" placeholder="Search by name or number..." />
          </label>
          <label>Type
            <select value={filters.type_name} onChange={(event) => updateFilter("type_name", event.target.value)}>
              <option value="">All Types</option>
              {(meta?.types || []).map((type) => <option value={type} key={type}>{typeLabel(type)}</option>)}
            </select>
          </label>
          <label>Generation
            <select value={filters.generation} onChange={(event) => updateFilter("generation", event.target.value)}>
              <option value="">All Generations</option>
              {(meta?.generations || []).map((gen) => <option value={gen} key={gen}>Gen {gen}</option>)}
            </select>
          </label>
          <label>Legendary Status
            <select value={filters.legendary} onChange={(event) => updateFilter("legendary", event.target.value)}>
              <option value="">All</option>
              <option value="true">Legendary</option>
              <option value="false">Non-Legendary</option>
            </select>
          </label>
        </div>
      </section>
      <section className="card favorites-card">
        <CardHead kicker="User Favorites" title="My Favorites">
          <span className="favorites-count">{user ? `${favoriteItems.length} saved` : "Login required"}</span>
        </CardHead>
        {!user && <p className="muted">Log in to keep a personal Pokemon favorites list.</p>}
        {user && favoriteItems.length === 0 && <p className="muted">No favorite Pokemon yet. Use the star button in the Pokedex to save one.</p>}
        {user && favoriteItems.length > 0 && (
          <div className="favorites-list">
            {favoriteItems.map((item) => (
              <button className="favorite-card" key={item.pokedex_number} onClick={() => setSelected(item)}>
                <PokemonImage item={item} className="favorite-card-image" />
                <span>
                  <strong>{item.name}</strong>
                  <small>#{String(item.pokedex_number).padStart(3, "0")} / Gen {item.generation}</small>
                </span>
                <TypePills item={item} />
                <b>{item.base_total}</b>
              </button>
            ))}
          </div>
        )}
      </section>
      <div className="pokedex-layout">
        <section className="card table-card">
          <div className="pokemon-list">
            {items.length ? items.map((item) => (
              <article
                className={`pokemon-row ${selected?.pokedex_number === item.pokedex_number ? "is-selected" : ""}`}
                key={item.pokedex_number}
                onClick={() => setSelected(item)}
              >
                <PokemonImage item={item} className="pokemon-row-image" />
                <span className="pokemon-id">#{String(item.pokedex_number).padStart(3, "0")}</span>
                <span className="pokemon-name">
                  <strong>{item.name}</strong>
                  <span className="muted">{item.classification || "Pokemon"}</span>
                </span>
                <button
                  className={`favorite-dot ${favoriteIds.includes(item.pokedex_number) ? "is-active" : ""}`}
                  onClick={(event) => {
                    event.stopPropagation();
                    toggleFavorite(item);
                  }}
                  title={user ? "Toggle favorite" : "Log in to favorite"}
                >
                  ★
                </button>
                <TypePills item={item} />
                <span className="muted">Gen {item.generation}</span>
                <span className="total-pill">{item.base_total}</span>
              </article>
            )) : <p className="muted">No Pokemon match the current filters.</p>}
          </div>
        </section>
        <aside className="card detail-card">
          <PokemonDetail
            item={selected}
            user={user}
            isFavorite={favoriteIds.includes(selected?.pokedex_number)}
            onToggleFavorite={toggleFavorite}
          />
        </aside>
      </div>
    </section>
  );
}

function abilityList(value) {
  if (!value) return [];
  return String(value).replaceAll("[", "").replaceAll("]", "").replaceAll("'", "").split(",").map((item) => item.trim()).filter(Boolean);
}

function CompareSearch({ labelText, pokemon, setPokemon }) {
  const [query, setQuery] = useState(pokemon?.name || "");
  const [results, setResults] = useState([]);

  useEffect(() => {
    if (!query.trim()) {
      setResults([]);
      return;
    }
    const timer = window.setTimeout(() => {
      getJson(api.pokemon({ search: query, limit: "8" })).then((data) => setResults(data.items)).catch(console.error);
    }, 220);
    return () => window.clearTimeout(timer);
  }, [query]);

  return (
    <div className="compare-picker">
      <label>{labelText}
        <input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search Pokemon..." />
      </label>
      {results.length > 0 && (
        <div className="compare-results">
          {results.map((item) => (
            <button key={item.pokedex_number} onClick={() => { setPokemon(item); setQuery(item.name); setResults([]); }}>
              <PokemonImage item={item} className="compare-result-image" />
              <span>{item.name}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function ComparePokemonCard({ item, tone, setPokemon }) {
  return (
    <section className={`compare-profile compare-${tone}`}>
      <CompareSearch labelText={tone === "a" ? "Pokemon A" : "Pokemon B"} pokemon={item} setPokemon={setPokemon} />
      {item && (
        <div className="compare-profile-body">
          <PokemonImage item={item} className="compare-avatar" />
          <div>
            <span className="pokemon-id">#{String(item.pokedex_number).padStart(3, "0")}</span>
            <h2>{item.name}</h2>
            <TypePills item={item} />
            <small>Weight {item.weight_kg ?? "N/A"}kg</small>
          </div>
          <div className="compare-abilities">
            <span>Abilities</span>
            {abilityList(item.abilities).slice(0, 3).map((ability) => <strong key={ability}>{ability}</strong>)}
          </div>
        </div>
      )}
    </section>
  );
}

function TypeMatchup({ item }) {
  const rows = Object.entries(item || {})
    .filter(([key, value]) => key.startsWith("against_") && Number(value) !== 1)
    .sort((a, b) => Number(b[1]) - Number(a[1]));
  return (
    <div className="matchup-block">
      <strong>{item?.name}</strong>
      {rows.slice(0, 10).map(([key, value]) => {
        const type = key.replace("against_", "");
        return <span className="matchup-pill" key={key} style={{ background: Number(value) > 1 ? "#ffedd5" : "#e0f2fe" }}>x {value} <b style={{ background: typeColors[type] || "#64748b" }}>{typeLabel(type)}</b></span>;
      })}
    </div>
  );
}

function ComparePage() {
  const [pokemonA, setPokemonA] = useState(null);
  const [pokemonB, setPokemonB] = useState(null);

  useEffect(() => {
    Promise.all([
      getJson(api.pokemon({ search: "Charmeleon", limit: "1" })),
      getJson(api.pokemon({ search: "Wartortle", limit: "1" })),
    ]).then(([a, b]) => {
      setPokemonA(a.items[0]);
      setPokemonB(b.items[0]);
    }).catch(console.error);
  }, []);

  const maxStat = Math.max(...statKeys.flatMap((key) => [pokemonA?.[key] || 0, pokemonB?.[key] || 0]), 1);
  return (
    <section className="view is-active">
      <PageHero kind="compare" kicker="Compare" title="Pokemon Stats Comparison" subtitle="Pick two Pokemon and compare base stats, total strength, abilities, and type matchups side by side." />
      <div className="compare-layout">
        <ComparePokemonCard item={pokemonA} tone="a" setPokemon={setPokemonA} />
        <ComparePokemonCard item={pokemonB} tone="b" setPokemon={setPokemonB} />
        <section className="card compare-stats-card">
          <CardHead kicker="Base Stats" title="Stacked Comparison" />
          <div className="compare-stat-list">
            {statKeys.map((key) => {
              const a = pokemonA?.[key] || 0;
              const b = pokemonB?.[key] || 0;
              return (
                <div className="compare-stat-row" key={key}>
                  <span>{label(key)}</span>
                  <strong className="compare-a-value">{a}</strong>
                  <span className="compare-track"><span className="compare-bar-a" style={{ width: `${a / maxStat * 100}%` }}></span></span>
                  <strong className="compare-b-value">{b}</strong>
                  <span className="compare-track"><span className="compare-bar-b" style={{ width: `${b / maxStat * 100}%` }}></span></span>
                  <b>{a - b > 0 ? `+${a - b}` : a - b}</b>
                </div>
              );
            })}
            <div className="compare-total-row">
              <span>Total</span>
              <strong>{pokemonA?.base_total || 0}</strong>
              <strong>{pokemonB?.base_total || 0}</strong>
              <b>{(pokemonA?.base_total || 0) - (pokemonB?.base_total || 0)}</b>
            </div>
          </div>
        </section>
        <section className="card matchup-card">
          <CardHead kicker="Type Matchup" title="Damage Multiplier Summary" />
          <div className="matchup-grid">
            <TypeMatchup item={pokemonA} />
            <TypeMatchup item={pokemonB} />
          </div>
        </section>
      </div>
    </section>
  );
}

function WorkflowPage() {
  const steps = [
    ["Collect Pokemon", "Players explore the Pokedex, search Pokemon by name, type, generation, and legendary status, then save favorites to their own account."],
    ["Understand Types", "Type tags and matchup multipliers help players learn which Pokemon are stronger or weaker against different battle types."],
    ["Build A Team", "Base stats, roles, and favorites support team planning, so users can choose attackers, tanks, sweepers, or balanced Pokemon."],
    ["Evaluate Growth", "The Evaluator lets players create a custom Pokemon build, adjust six stats, and estimate role, tier, and legendary potential."],
    ["Compare Battles", "The Compare page places two Pokemon side by side to inspect stat advantages, total differences, abilities, and matchup pressure."],
    ["Save Results", "Logged-in users can store evaluation archives and Pokedex favorites, then reopen them later for continued strategy planning."],
  ];
  return (
    <section className="view is-active">
      <PageHero kind="workflow" kicker="Workflow" title="Pokemon Gameplay Workflow" subtitle="From collecting Pokemon and understanding types to evaluating builds, comparing battles, and saving strategy results." />
      <section className="card workflow-card">
        <div className="workflow-steps">
          {steps.map(([title, text], index) => (
            <article className="workflow-step" key={title}>
              <span>{index + 1}</span>
              <h2>{title}</h2>
              <p>{text}</p>
            </article>
          ))}
        </div>
      </section>
    </section>
  );
}

function AboutPage() {
  const members = [
    {
      name: "Peter Jiang",
      studentId: "2430026079",
      job: "Project Management & Data Insight",
      avatar: peterAvatar
    },
    {
      name: "Hu Dongzhi",
      studentId: "243026063",
      job: "Led database architecture design and environment deployment, implemented data integration through efficient ETL workflows, and completed normalized storage modeling.",
      avatar: hdzAvatar
    },
    {
      name: "Li Junhong",
      studentId: "2430026098",
      job: "Created the ER diagram and assisted with database setup.",
      avatar: ljhAvatar
    },
    {
      name: "Ou Yichen",
      studentId: "2430026159",
      job: "Participated in diagram design and functional testing.",
      avatar: oycAvatar
    },
    {
      name: "Zou Xueer",
      studentId: "2430028308",
      job: "Participated in the web UI design workflow and conducted web functional testing.",
      avatar: zxeAvatar
    },
    {
      name: "Xavier Zhang",
      studentId: "2430026285",
      job: "Designed and implemented algorithms, and contributed to frontend design and implementation.",
      avatar: zzxAvatar
    }
  ];
  return (
    <section className="view is-active">
      <PageHero kind="about" kicker="About Us" title="Team Members" subtitle="Meet the project group behind PokeBattle Insight." />
      <section className="card about-grid">
        {members.map((member, index) => (
          <article className="about-member" key={index}>
            <span className="member-avatar">
              <img src={member.avatar} alt={`${member.name} avatar`} loading="lazy" />
            </span>
            <h2>{member.name}</h2>
            <p><strong>Student ID</strong>{member.studentId}</p>
            <p><strong>Job</strong>{member.job}</p>
          </article>
        ))}
      </section>
    </section>
  );
}

function App() {
  const [activeView, setActiveView] = useState("insights");
  const [meta, setMeta] = useState(null);
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");
  const [user, setUser] = useState(null);
  const [isGuest, setGuest] = useState(false);

  useEffect(() => {
    Promise.all([getJson(api.meta), getJson(api.summary)])
      .then(([metaData, summaryData]) => {
        setMeta(metaData);
        setSummary(summaryData);
      })
      .catch((err) => setError(err.message || String(err)));
  }, []);

  useEffect(() => {
    if (!window.localStorage.getItem("pokebattle_token")) return;
    getJson(api.me).then((data) => setUser(data.user)).catch(() => window.localStorage.removeItem("pokebattle_token"));
  }, []);

  if (!user && !isGuest) {
    return <LoginPage setUser={setUser} setGuest={setGuest} />;
  }

  return (
    <>
      <AppMasthead />
      <Header
        activeView={activeView}
        setActiveView={setActiveView}
        user={user}
        isGuest={isGuest}
        setUser={setUser}
        setGuest={setGuest}
      />
      <main>
        {error && <section className="card error-card">{error}</section>}
        {activeView === "insights" && <InsightsPage meta={meta} summary={summary} />}
        {activeView === "evaluator" && <EvaluatorPage user={user} />}
        {activeView === "pokedex" && <PokedexPage meta={meta} user={user} />}
        {activeView === "compare" && <ComparePage />}
        {activeView === "workflow" && <WorkflowPage />}
        {activeView === "about" && <AboutPage />}
      </main>
    </>
  );
}

document.documentElement.style.setProperty("--page-bg-image", `url(${pageBackground})`);
createRoot(document.getElementById("root")).render(<App />);
