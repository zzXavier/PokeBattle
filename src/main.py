from __future__ import annotations

import math
import os
import hashlib
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "4")

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi import Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DATA_PATH = PROJECT_DIR / "database" / "pokemon.csv"
DB_PATH = PROJECT_DIR / "database" / "pokebattle_app.sqlite3"
STATIC_DIR = BASE_DIR / "static"
POKEMON_IMAGE_DIR = PROJECT_DIR / "database" / "pokemon_data" / "images"

STAT_COLUMNS = ["hp", "attack", "defense", "sp_attack", "sp_defense", "speed"]
EVALUATION_FEATURES = STAT_COLUMNS + ["base_total"]
SCATTER_COLUMNS = [
    "hp",
    "attack",
    "defense",
    "sp_attack",
    "sp_defense",
    "speed",
    "base_total",
    "height_m",
    "weight_kg",
    "capture_rate",
    "generation",
]


class EvaluationRequest(BaseModel):
    custom_name: str = Field(min_length=1, max_length=50)
    hp: int = Field(ge=0, le=255)
    attack: int = Field(ge=0, le=255)
    defense: int = Field(ge=0, le=255)
    sp_attack: int = Field(ge=0, le=255)
    sp_defense: int = Field(ge=0, le=255)
    speed: int = Field(ge=0, le=255)
    save: bool = False


class AuthRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=4, max_length=128)


def clean_optional_number(value: Any) -> float | None:
    if pd.isna(value):
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(numeric):
        return None
    return numeric


def load_pokemon_data() -> pd.DataFrame:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Pokemon dataset not found: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH, encoding="utf-8")
    if "classfication" in df.columns:
        df = df.rename(columns={"classfication": "classification"})

    # The bundled CSV has a few rows where japanese_name and name are merged,
    # causing later columns to shift. This mirrors the database setup script.
    types = {
        "bug",
        "dark",
        "dragon",
        "electric",
        "fairy",
        "fight",
        "fighting",
        "fire",
        "flying",
        "ghost",
        "grass",
        "ground",
        "ice",
        "normal",
        "poison",
        "psychic",
        "rock",
        "steel",
        "water",
    }

    shifted1 = df["speed"].astype(str).str.lower().isin(types)
    if shifted1.any():
        source = df[shifted1].copy()
        extracted = source["japanese_name"].str.extract(
            r"^(.*?)([A-Za-z][A-Za-z0-9 \-'\.\u2640\u2642\?]+)$"
        )
        df.loc[shifted1, "japanese_name"] = extracted[0].values
        df.loc[shifted1, "name"] = extracted[1].values
        df.loc[shifted1, "percentage_male"] = pd.to_numeric(source["name"], errors="coerce")
        df.loc[shifted1, "pokedex_number"] = source["percentage_male"]
        df.loc[shifted1, "sp_attack"] = source["pokedex_number"]
        df.loc[shifted1, "sp_defense"] = source["sp_attack"]
        df.loc[shifted1, "speed"] = source["sp_defense"]
        df.loc[shifted1, "type1"] = source["speed"].astype(str)
        df.loc[shifted1, "type2"] = source["type1"]
        df.loc[shifted1, "weight_kg"] = pd.to_numeric(source["type2"], errors="coerce")
        df.loc[shifted1, "generation"] = pd.to_numeric(source["weight_kg"], errors="coerce")
        df.loc[shifted1, "is_legendary"] = pd.to_numeric(source["generation"], errors="coerce")

    shifted2 = (~shifted1) & df["sp_defense"].astype(str).str.lower().isin(types)
    if shifted2.any():
        source = df[shifted2].copy()
        extracted = source["japanese_name"].str.extract(
            r"^(.*?)([A-Za-z][A-Za-z0-9 \-'\.\u2640\u2642\?]+)$"
        )
        df.loc[shifted2, "japanese_name"] = extracted[0].values
        df.loc[shifted2, "name"] = extracted[1].values
        df.loc[shifted2, "percentage_male"] = np.nan
        df.loc[shifted2, "pokedex_number"] = pd.to_numeric(source["name"], errors="coerce")
        df.loc[shifted2, "sp_attack"] = source["percentage_male"]
        df.loc[shifted2, "sp_defense"] = source["pokedex_number"]
        df.loc[shifted2, "speed"] = pd.to_numeric(source["sp_attack"], errors="coerce")
        df.loc[shifted2, "type1"] = source["sp_defense"].astype(str)
        df.loc[shifted2, "type2"] = source["speed"]
        df.loc[shifted2, "weight_kg"] = pd.to_numeric(source["type1"], errors="coerce")
        df.loc[shifted2, "generation"] = pd.to_numeric(source["type2"], errors="coerce")
        df.loc[shifted2, "is_legendary"] = pd.to_numeric(source["weight_kg"], errors="coerce")

    numeric_columns = [
        "pokedex_number",
        "hp",
        "attack",
        "defense",
        "sp_attack",
        "sp_defense",
        "speed",
        "base_total",
        "height_m",
        "weight_kg",
        "generation",
        "is_legendary",
        "base_egg_steps",
        "base_happiness",
        "experience_growth",
        "percentage_male",
    ]
    against_columns = [column for column in df.columns if column.startswith("against_")]
    for column in numeric_columns + against_columns:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")

    df["capture_rate"] = df["capture_rate"].astype(str).str.extract(r"(\d+)")[0]
    df["capture_rate"] = pd.to_numeric(df["capture_rate"], errors="coerce")
    df["type2"] = df["type2"].replace({np.nan: None, "nan": None, "": None})
    df["name"] = df["name"].astype(str).str.strip()
    df["type1"] = df["type1"].astype(str).str.lower().str.strip()
    df["type2"] = df["type2"].apply(lambda value: str(value).lower().strip() if value else None)

    df = df.dropna(subset=["pokedex_number", "name", "type1", "base_total"])
    df["pokedex_number"] = df["pokedex_number"].astype(int)
    df["generation"] = df["generation"].fillna(0).astype(int)
    df["is_legendary"] = df["is_legendary"].fillna(0).astype(int)
    for column in STAT_COLUMNS + ["base_total"]:
        df[column] = df[column].fillna(0).astype(int)

    return df.sort_values("pokedex_number").reset_index(drop=True)


def role_from_stats(row: pd.Series | dict[str, Any]) -> str:
    hp = int(row["hp"])
    attack = int(row["attack"])
    defense = int(row["defense"])
    sp_attack = int(row["sp_attack"])
    sp_defense = int(row["sp_defense"])
    speed = int(row["speed"])

    physical_bulk = hp + defense
    special_bulk = hp + sp_defense
    physical_output = attack + speed
    special_output = sp_attack + speed

    if max(physical_bulk, special_bulk) >= max(physical_output, special_output) + 45:
        return "Tank"
    if speed >= 100 and max(attack, sp_attack) >= 95:
        return "Sweeper"
    if attack >= sp_attack + 20:
        return "Physical Attacker"
    if sp_attack >= attack + 20:
        return "Special Attacker"
    if defense >= 90 and sp_defense >= 90:
        return "Wall"
    return "Balanced"


def tier_from_total(base_total: int, legendary_probability: float) -> str:
    if base_total >= 600 or legendary_probability >= 0.72:
        return "S-Tier / Legendary Potential"
    if base_total >= 520 or legendary_probability >= 0.45:
        return "A-Tier / Elite"
    if base_total >= 430:
        return "B-Tier / Competitive"
    if base_total >= 330:
        return "C-Tier / Standard"
    return "D-Tier / Developing"


def password_hash(password: str, salt: str | None = None) -> str:
    salt_value = salt or secrets.token_hex(16)
    digest = hashlib.sha256(f"{salt_value}:{password}".encode("utf-8")).hexdigest()
    return f"{salt_value}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, _ = stored_hash.split("$", 1)
    except ValueError:
        return False
    return secrets.compare_digest(password_hash(password, salt), stored_hash)


def system_timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def current_user_id(authorization: str | None) -> int:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Please log in first")
    token = authorization.split(" ", 1)[1].strip()
    rows = db_rows(
        """
        SELECT users.user_id
        FROM sessions
        JOIN users ON users.user_id = sessions.user_id
        WHERE sessions.token = ?
        """,
        (token,),
    )
    if not rows:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    return int(rows[0]["user_id"])


def battle_score_from_stats(stats: dict[str, int]) -> tuple[int, str]:
    hp = stats["hp"]
    attack = stats["attack"]
    defense = stats["defense"]
    sp_attack = stats["sp_attack"]
    sp_defense = stats["sp_defense"]
    speed = stats["speed"]

    physical_sweeper = attack * 0.42 + speed * 0.38 + hp * 0.08 + defense * 0.06 + sp_defense * 0.06
    special_sweeper = sp_attack * 0.42 + speed * 0.38 + hp * 0.08 + defense * 0.06 + sp_defense * 0.06
    wall = hp * 0.32 + defense * 0.28 + sp_defense * 0.28 + max(attack, sp_attack) * 0.07 + speed * 0.05
    bulky_attacker = max(attack, sp_attack) * 0.32 + hp * 0.22 + max(defense, sp_defense) * 0.2 + speed * 0.16 + min(defense, sp_defense) * 0.1
    balanced = sum(stats.values()) / len(STAT_COLUMNS)

    profiles = {
        "Physical Sweeper": physical_sweeper,
        "Special Sweeper": special_sweeper,
        "Wall": wall,
        "Bulky Attacker": bulky_attacker,
        "Balanced": balanced,
    }
    profile, raw_score = max(profiles.items(), key=lambda item: item[1])
    return round(max(0, min(raw_score / 255 * 100, 100))), profile


def tier_from_score(score: int, legendary_probability: float) -> str:
    if score >= 85 or legendary_probability >= 0.72:
        return "S-Tier / Legendary Potential"
    if score >= 70 or legendary_probability >= 0.45:
        return "A-Tier / Elite"
    if score >= 55:
        return "B-Tier / Competitive"
    if score >= 40:
        return "C-Tier / Standard"
    return "D-Tier / Developing"


def adjusted_legendary_probability(model_probability: float, base_total: int) -> float:
    """Blend model confidence with an intuitive battle-power score for display."""
    total_ratio = max(0.0, min(base_total / (255 * len(STAT_COLUMNS)), 1.0))
    if base_total >= 600:
        power_probability = 0.72 + min((base_total - 600) / 930, 1.0) * 0.27
    elif base_total >= 520:
        power_probability = 0.48 + ((base_total - 520) / 80) * 0.24
    elif base_total >= 430:
        power_probability = 0.25 + ((base_total - 430) / 90) * 0.23
    else:
        power_probability = total_ratio * 0.25

    blended = model_probability * 0.35 + power_probability * 0.65
    if base_total >= 900:
        blended = max(blended, 0.82 + min((base_total - 900) / 630, 1.0) * 0.17)
    return max(0.0, min(blended, 0.99))


def stat_label(stat: str) -> str:
    labels = {
        "hp": "HP",
        "attack": "Attack",
        "defense": "Defense",
        "sp_attack": "Sp. Atk",
        "sp_defense": "Sp. Def",
        "speed": "Speed",
    }
    return labels.get(stat, stat)


def profile_label(profile: str) -> str:
    labels = {
        "Physical Sweeper": "Physical Sweeper",
        "Special Sweeper": "Special Sweeper",
        "Wall": "Defensive Core",
        "Bulky Attacker": "Bulky Attacker",
        "Balanced": "Balanced Teammate",
    }
    return labels.get(profile, profile)


def build_evaluation_commentary(
    name: str,
    score: int,
    profile: str,
    strongest_stat: str,
    weakest_stat: str,
) -> str:
    profile_advice = {
        "Physical Sweeper": "Build around Attack and Speed so it can pressure first, clean weakened targets, and break fragile opponents.",
        "Special Sweeper": "Build around Sp. Atk and Speed so it can act as a fast ranged damage source.",
        "Wall": "Use it as a defensive pivot that can switch into hits, slow down key threats, and protect damage dealers.",
        "Bulky Attacker": "Use a bulky offense setup so it can take some damage while steadily pressuring the opponent.",
        "Balanced": "Use it as a flexible teammate that can shift between offense, bulk, and utility depending on team needs.",
    }
    weakness_advice = {
        "hp": "Because HP is low, avoid repeated defensive switch-ins unless it has protection or recovery support.",
        "attack": "Because Attack is low, avoid making it the main physical attacker; lean on special damage or utility instead.",
        "defense": "Because Defense is low, be careful against strong physical attackers and reduce direct hits with speed or teammate support.",
        "sp_attack": "Because Sp. Atk is low, avoid making it the main special attacker; consider physical pressure or utility.",
        "sp_defense": "Because Sp. Def is low, avoid taking strong special attacks directly and pair it with a teammate that can absorb them.",
        "speed": "Because Speed is low, it fits better as a slower bulky presence than as a fast cleaner.",
    }
    return (
        f"{name} is best suited as a {profile_label(profile)}, with an overall score of {score}. "
        f"Its strongest stat is {stat_label(strongest_stat)}, while {stat_label(weakest_stat)} is the main limitation. "
        f"{profile_advice.get(profile, profile_advice['Balanced'])} "
        f"{weakness_advice.get(weakest_stat, '')}"
    )


def build_models(df: pd.DataFrame) -> tuple[Pipeline, Pipeline, dict[int, str]]:
    features = df[EVALUATION_FEATURES].copy()
    target = df["is_legendary"].astype(int)

    classifier = Pipeline(
        [
            ("scale", StandardScaler()),
            (
                "model",
                RandomForestClassifier(
                    n_estimators=250,
                    random_state=42,
                    class_weight="balanced",
                    max_depth=8,
                ),
            ),
        ]
    )
    if target.nunique() > 1:
        x_train, _, y_train, _ = train_test_split(
            features, target, test_size=0.2, random_state=42, stratify=target
        )
        classifier.fit(x_train, y_train)
    else:
        classifier.fit(features, target)

    cluster_model = Pipeline(
        [
            ("scale", StandardScaler()),
            ("model", KMeans(n_clusters=5, n_init=20, random_state=42)),
        ]
    )
    cluster_model.fit(features)

    cluster_roles: dict[int, str] = {}
    labeled = df.copy()
    labeled["cluster"] = cluster_model.predict(features)
    for cluster_id, group in labeled.groupby("cluster"):
        centroid = group[STAT_COLUMNS].mean()
        cluster_roles[int(cluster_id)] = role_from_stats(centroid.to_dict())

    return classifier, cluster_model, cluster_roles


def init_database() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_evaluations (
                eval_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                custom_name TEXT NOT NULL,
                hp INTEGER NOT NULL,
                attack INTEGER NOT NULL,
                defense INTEGER NOT NULL,
                sp_attack INTEGER NOT NULL,
                sp_defense INTEGER NOT NULL,
                speed INTEGER NOT NULL,
                base_total INTEGER NOT NULL,
                predicted_tier TEXT NOT NULL,
                battle_role TEXT NOT NULL,
                legendary_probability REAL NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
            """
        )
        columns = {row[1] for row in conn.execute("PRAGMA table_info(saved_evaluations)").fetchall()}
        if "user_id" not in columns:
            conn.execute("ALTER TABLE saved_evaluations ADD COLUMN user_id INTEGER")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS favorite_pokemon (
                user_id INTEGER NOT NULL,
                pokedex_number INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, pokedex_number),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
            """
        )


def db_rows(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute(sql, params).fetchall()]


def pokemon_image_url(pokedex_number: int) -> str | None:
    if not POKEMON_IMAGE_DIR.exists():
        return None
    matches = sorted(POKEMON_IMAGE_DIR.glob(f"{pokedex_number:04d}_*.png"))
    if not matches:
        return None
    return f"/pokemon-images/{matches[0].name}"


def find_similar_pokemon(stats: dict[str, int]) -> dict[str, Any]:
    stat_frame = pokemon_df[STAT_COLUMNS].astype(float)
    target = pd.Series(stats, dtype=float)[STAT_COLUMNS]
    distances = (((stat_frame - target) / 255) ** 2).sum(axis=1) ** 0.5
    best_index = distances.idxmin()
    best_row = pokemon_df.loc[best_index]
    max_distance = len(STAT_COLUMNS) ** 0.5
    similarity = max(0, min(100, round((1 - distances.loc[best_index] / max_distance) * 100)))
    return {
        **serialize_pokemon(best_row),
        "similarity": similarity,
    }


def serialize_pokemon(row: pd.Series) -> dict[str, Any]:
    pokedex_number = int(row["pokedex_number"])
    payload = {
        "pokedex_number": pokedex_number,
        "name": row["name"],
        "classification": row.get("classification"),
        "type1": row["type1"],
        "type2": row["type2"],
        "generation": int(row["generation"]),
        "is_legendary": bool(row["is_legendary"]),
        "base_total": int(row["base_total"]),
        "hp": int(row["hp"]),
        "attack": int(row["attack"]),
        "defense": int(row["defense"]),
        "sp_attack": int(row["sp_attack"]),
        "sp_defense": int(row["sp_defense"]),
        "speed": int(row["speed"]),
        "height_m": clean_optional_number(row.get("height_m")),
        "weight_kg": clean_optional_number(row.get("weight_kg")),
        "capture_rate": clean_optional_number(row.get("capture_rate")),
        "abilities": row.get("abilities"),
        "image_url": pokemon_image_url(pokedex_number),
    }
    for column in [column for column in pokemon_df.columns if column.startswith("against_")]:
        payload[column] = clean_optional_number(row.get(column))
    return payload


pokemon_df = load_pokemon_data()
legendary_classifier, kmeans_model, kmeans_roles = build_models(pokemon_df)
init_database()

app = FastAPI(
    title="PokeBattle Insight",
    description="Pokemon data analytics and combat potential evaluation API.",
    version="2.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
if POKEMON_IMAGE_DIR.exists():
    app.mount("/pokemon-images", StaticFiles(directory=POKEMON_IMAGE_DIR), name="pokemon-images")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "pokemon_count": int(len(pokemon_df)),
        "database": str(DB_PATH),
    }


@app.post("/api/auth/register")
def register(payload: AuthRequest) -> dict[str, Any]:
    username = payload.username.strip().lower()
    if not username:
        raise HTTPException(status_code=400, detail="Username is required")
    token = secrets.token_urlsafe(32)
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash(payload.password)),
            )
            user_id = int(cursor.lastrowid)
            conn.execute("INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user_id))
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="Username already exists") from exc
    return {"token": token, "user": {"user_id": user_id, "username": username}}


@app.post("/api/auth/login")
def login(payload: AuthRequest) -> dict[str, Any]:
    username = payload.username.strip().lower()
    rows = db_rows(
        "SELECT user_id, username, password_hash FROM users WHERE username = ?",
        (username,),
    )
    if not rows or not verify_password(payload.password, rows[0]["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = secrets.token_urlsafe(32)
    user_id = int(rows[0]["user_id"])
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user_id))
    return {"token": token, "user": {"user_id": user_id, "username": rows[0]["username"]}}


@app.get("/api/auth/me")
def me(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user_id = current_user_id(authorization)
    rows = db_rows("SELECT user_id, username FROM users WHERE user_id = ?", (user_id,))
    return {"user": rows[0]}


@app.post("/api/auth/logout")
def logout(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    return {"ok": True}


@app.get("/api/pokemon")
def list_pokemon(
    search: str = "",
    type_name: str = "",
    generation: int | None = None,
    legendary: bool | None = None,
    limit: int = 24,
) -> dict[str, Any]:
    limit = max(1, min(limit, 100))
    data = pokemon_df
    if search:
        search_value = search.strip()
        if search_value.lstrip("#").isdigit():
            search_number = int(search_value.lstrip("#"))
            data = data[data["pokedex_number"] == search_number]
        else:
            data = data[data["name"].str.contains(search_value, case=False, na=False)]
    if type_name:
        type_value = type_name.lower()
        data = data[(data["type1"] == type_value) | (data["type2"] == type_value)]
    if generation is not None:
        data = data[data["generation"] == generation]
    if legendary is not None:
        data = data[data["is_legendary"] == int(legendary)]

    return {
        "total": int(len(data)),
        "items": [serialize_pokemon(row) for _, row in data.head(limit).iterrows()],
    }


@app.get("/api/favorites")
def favorites(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user_id = current_user_id(authorization)
    rows = db_rows(
        """
        SELECT pokedex_number
        FROM favorite_pokemon
        WHERE user_id = ?
        ORDER BY created_at DESC, pokedex_number ASC
        """,
        (user_id,),
    )
    favorite_numbers = [int(row["pokedex_number"]) for row in rows]
    favorite_set = set(favorite_numbers)
    items = [
        serialize_pokemon(row)
        for _, row in pokemon_df[pokemon_df["pokedex_number"].isin(favorite_set)].iterrows()
    ]
    return {"favorite_ids": favorite_numbers, "items": items}


@app.post("/api/favorites/{pokedex_number}")
def add_favorite(pokedex_number: int, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user_id = current_user_id(authorization)
    if pokemon_df[pokemon_df["pokedex_number"] == pokedex_number].empty:
        raise HTTPException(status_code=404, detail="Pokemon not found")
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO favorite_pokemon (user_id, pokedex_number) VALUES (?, ?)",
            (user_id, pokedex_number),
        )
    return {"favorited": pokedex_number}


@app.delete("/api/favorites/{pokedex_number}")
def remove_favorite(pokedex_number: int, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user_id = current_user_id(authorization)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "DELETE FROM favorite_pokemon WHERE user_id = ? AND pokedex_number = ?",
            (user_id, pokedex_number),
        )
    return {"removed": pokedex_number}


@app.get("/api/meta")
def meta() -> dict[str, Any]:
    type_values = sorted(
        set(pokemon_df["type1"].dropna().tolist())
        | set(pokemon_df["type2"].dropna().tolist())
    )
    return {
        "types": type_values,
        "generations": sorted(int(value) for value in pokemon_df["generation"].dropna().unique()),
        "scatter_columns": SCATTER_COLUMNS,
        "stat_columns": STAT_COLUMNS,
    }


@app.get("/api/insights/summary")
def insight_summary() -> dict[str, Any]:
    type_strength = (
        pokemon_df.groupby("type1")["base_total"]
        .mean()
        .sort_values(ascending=False)
        .round(1)
        .head(6)
    )
    generation_counts = pokemon_df["generation"].value_counts().sort_index()
    top_pokemon = pokemon_df.sort_values("base_total", ascending=False).head(10)
    correlations = pokemon_df[["base_total", "attack", "defense", "sp_attack", "sp_defense", "speed"]]
    corr = correlations.corr(numeric_only=True)["base_total"].drop("base_total").round(3)

    return {
        "cards": {
            "pokemon": int(len(pokemon_df)),
            "legendary": int(pokemon_df["is_legendary"].sum()),
            "types": int(pokemon_df["type1"].nunique()),
            "average_base_total": round(float(pokemon_df["base_total"].mean()), 1),
        },
        "generation_counts": [
            {"generation": int(index), "count": int(value)}
            for index, value in generation_counts.items()
        ],
        "top_types": [
            {"type": index, "average_base_total": float(value)}
            for index, value in type_strength.items()
        ],
        "top_pokemon": [
            {
                "pokedex_number": int(row["pokedex_number"]),
                "name": row["name"],
                "type1": row["type1"],
                "base_total": int(row["base_total"]),
                "image_url": pokemon_image_url(int(row["pokedex_number"])),
            }
            for _, row in top_pokemon.iterrows()
        ],
        "base_total_correlations": [
            {"stat": index, "correlation": float(value)}
            for index, value in corr.sort_values(ascending=False).items()
        ],
    }


@app.get("/api/insights/scatter")
def scatter(x: str = "weight_kg", y: str = "hp") -> dict[str, Any]:
    if x not in SCATTER_COLUMNS or y not in SCATTER_COLUMNS:
        raise HTTPException(status_code=400, detail="Unsupported scatter axis")
    data = pokemon_df.dropna(subset=[x, y])
    sample = data.sort_values("base_total", ascending=False).head(300)
    return {
        "x": x,
        "y": y,
        "items": [
            {
                "name": row["name"],
                "x": float(row[x]),
                "y": float(row[y]),
                "type": row["type1"],
                "legendary": bool(row["is_legendary"]),
            }
            for _, row in sample.iterrows()
        ],
    }


@app.post("/api/evaluate")
def evaluate(payload: EvaluationRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    stat_values = payload.model_dump(exclude={"save", "custom_name"})
    base_total = sum(stat_values.values())
    feature_row = pd.DataFrame([{**stat_values, "base_total": base_total}])

    model_probability = float(legendary_classifier.predict_proba(feature_row)[0][1])
    probability = adjusted_legendary_probability(model_probability, base_total)
    cluster_id = int(kmeans_model.predict(feature_row)[0])
    role = kmeans_roles.get(cluster_id, role_from_stats({**stat_values, "base_total": base_total}))
    battle_score, score_profile = battle_score_from_stats(stat_values)
    tier = tier_from_score(battle_score, probability)
    strongest_stat = max(stat_values, key=stat_values.get)
    weakest_stat = min(stat_values, key=stat_values.get)
    commentary = build_evaluation_commentary(
        payload.custom_name,
        battle_score,
        score_profile,
        strongest_stat,
        weakest_stat,
    )

    result = {
        "custom_name": payload.custom_name,
        **stat_values,
        "base_total": base_total,
        "battle_score": battle_score,
        "score_profile": score_profile,
        "predicted_tier": tier,
        "battle_role": role,
        "cluster_id": cluster_id,
        "legendary_probability": round(probability, 4),
        "model_legendary_probability": round(model_probability, 4),
        "similar_pokemon": find_similar_pokemon(stat_values),
        "commentary": commentary,
    }

    if payload.save:
        user_id = current_user_id(authorization)
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.execute(
                """
                INSERT INTO saved_evaluations (
                    user_id, custom_name, hp, attack, defense, sp_attack, sp_defense,
                    speed, base_total, predicted_tier, battle_role,
                    legendary_probability, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    payload.custom_name,
                    payload.hp,
                    payload.attack,
                    payload.defense,
                    payload.sp_attack,
                    payload.sp_defense,
                    payload.speed,
                    base_total,
                    tier,
                    role,
                    probability,
                    system_timestamp(),
                ),
            )
            result["eval_id"] = cursor.lastrowid

    return result


@app.get("/api/evaluations")
def evaluations(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user_id = current_user_id(authorization)
    return {
        "items": db_rows(
            """
            SELECT eval_id, custom_name, hp, attack, defense, sp_attack,
                   sp_defense, speed, base_total, predicted_tier, battle_role,
                   legendary_probability, created_at
            FROM saved_evaluations
            WHERE user_id = ?
            ORDER BY created_at DESC, eval_id DESC
            LIMIT 50
            """,
            (user_id,),
        )
    }


@app.delete("/api/evaluations/{eval_id}")
def delete_evaluation(eval_id: int, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user_id = current_user_id(authorization)
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "DELETE FROM saved_evaluations WHERE eval_id = ? AND user_id = ?",
            (eval_id, user_id),
        )
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    return {"deleted": eval_id}
