"""
PokeBattle Insight - Database Setup Script
==========================================
Environment: XAMPP (MySQL/MariaDB)
Usage:
  1. Start XAMPP -> Apache + MySQL
  2. Put pokemon.csv in the same folder as this script
  3. Run: python setup_database.py

Prerequisites:
  pip install pymysql pandas
"""

import pymysql
import pandas as pd
import os
import sys

# ============================================================
# Config — adjust if your XAMPP settings differ
# ============================================================
DB_HOST = "localhost"
DB_PORT = 3306
DB_USER = "root"
DB_PASS = ""            # XAMPP default: no password
DB_NAME = "pokebattle_insight"
CSV_PATH = os.path.join(os.path.dirname(__file__), "pokemon.csv")

def _connect(**kwargs):
    return pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASS,
        charset='utf8mb4', **kwargs
    )

# ============================================================
# Step 1: Create database
# ============================================================
def create_database():
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
                   f"DEFAULT CHARACTER SET utf8mb4 "
                   f"DEFAULT COLLATE utf8mb4_unicode_ci")
    conn.commit()
    print(f"[OK] Database '{DB_NAME}' created (or already exists)")
    conn.close()

# ============================================================
# Step 2: Create tables
# ============================================================
def create_tables():
    conn = _connect(database=DB_NAME)
    cursor = conn.cursor()

    # ---------- Table 1: pokemon_data ----------
    cursor.execute("DROP TABLE IF EXISTS pokemon_data")
    cursor.execute("""
    CREATE TABLE pokemon_data (
        pokedex_number   INT            PRIMARY KEY,
        name             VARCHAR(50)    NOT NULL,
        japanese_name    VARCHAR(100)   DEFAULT NULL,
        classification   VARCHAR(80)    DEFAULT NULL,

        type1            VARCHAR(20)    NOT NULL,
        type2            VARCHAR(20)    DEFAULT NULL,

        hp               INT            NOT NULL DEFAULT 0,
        attack           INT            NOT NULL DEFAULT 0,
        defense          INT            NOT NULL DEFAULT 0,
        sp_attack        INT            NOT NULL DEFAULT 0,
        sp_defense       INT            NOT NULL DEFAULT 0,
        speed            INT            NOT NULL DEFAULT 0,
        base_total       INT            NOT NULL DEFAULT 0,

        height_m         DECIMAL(5,2)   DEFAULT NULL,
        weight_kg        DECIMAL(7,2)   DEFAULT NULL,

        against_bug      DECIMAL(3,2)   DEFAULT 1.00,
        against_dark     DECIMAL(3,2)   DEFAULT 1.00,
        against_dragon   DECIMAL(3,2)   DEFAULT 1.00,
        against_electric DECIMAL(3,2)   DEFAULT 1.00,
        against_fairy    DECIMAL(3,2)   DEFAULT 1.00,
        against_fight    DECIMAL(3,2)   DEFAULT 1.00,
        against_fire     DECIMAL(3,2)   DEFAULT 1.00,
        against_flying   DECIMAL(3,2)   DEFAULT 1.00,
        against_ghost    DECIMAL(3,2)   DEFAULT 1.00,
        against_grass    DECIMAL(3,2)   DEFAULT 1.00,
        against_ground   DECIMAL(3,2)   DEFAULT 1.00,
        against_ice      DECIMAL(3,2)   DEFAULT 1.00,
        against_normal   DECIMAL(3,2)   DEFAULT 1.00,
        against_poison   DECIMAL(3,2)   DEFAULT 1.00,
        against_psychic  DECIMAL(3,2)   DEFAULT 1.00,
        against_rock     DECIMAL(3,2)   DEFAULT 1.00,
        against_steel    DECIMAL(3,2)   DEFAULT 1.00,
        against_water    DECIMAL(3,2)   DEFAULT 1.00,

        capture_rate     INT            DEFAULT NULL,
        base_egg_steps   INT            DEFAULT NULL,
        base_happiness   INT            DEFAULT NULL,
        experience_growth INT           DEFAULT NULL,
        percentage_male  DECIMAL(5,2)   DEFAULT NULL,

        abilities        TEXT           DEFAULT NULL,

        generation       INT            NOT NULL DEFAULT 1,
        is_legendary     TINYINT(1)     NOT NULL DEFAULT 0,

        INDEX idx_type1       (type1),
        INDEX idx_type2       (type2),
        INDEX idx_generation  (generation),
        INDEX idx_legendary   (is_legendary),
        INDEX idx_base_total  (base_total)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    print("[OK] Table 'pokemon_data' created")

    # ---------- Table 2: saved_evaluations ----------
    cursor.execute("DROP TABLE IF EXISTS saved_evaluations")
    cursor.execute("""
    CREATE TABLE saved_evaluations (
        eval_id          INT            PRIMARY KEY AUTO_INCREMENT,
        custom_name      VARCHAR(50)    NOT NULL,

        hp               INT            NOT NULL DEFAULT 0,
        attack           INT            NOT NULL DEFAULT 0,
        defense          INT            NOT NULL DEFAULT 0,
        sp_attack        INT            NOT NULL DEFAULT 0,
        sp_defense       INT            NOT NULL DEFAULT 0,
        speed            INT            NOT NULL DEFAULT 0,
        base_total       INT            NOT NULL DEFAULT 0,

        predicted_tier   VARCHAR(30)    DEFAULT NULL,
        battle_role      VARCHAR(30)    DEFAULT NULL,

        created_at       DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,

        INDEX idx_tier       (predicted_tier),
        INDEX idx_role       (battle_role),
        INDEX idx_created    (created_at)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    print("[OK] Table 'saved_evaluations' created (empty, waiting for user input)")

    conn.commit()
    conn.close()

# ============================================================
# Step 3: Import CSV into pokemon_data
# ============================================================
def import_csv():
    if not os.path.exists(CSV_PATH):
        print(f"[ERROR] '{CSV_PATH}' not found. Put it in: {os.getcwd()}")
        sys.exit(1)

    print(f"[..] Reading {CSV_PATH} ...")
    df = pd.read_csv(CSV_PATH, encoding='utf-8')
    print(f"     -> {len(df)} rows, {len(df.columns)} columns")

    # ---------- Fix shifted rows caused by merged japanese_name+name in CSV ----------
    # The CSV appends the English name to japanese_name (e.g. "フシギダネBulbasaur"),
    # so columns from 'name' onward shift right by 1 and is_legendary becomes NaN.
    _types = {'bug','dark','dragon','electric','fairy','fight','fighting','fire','flying',
              'ghost','grass','ground','ice','normal','poison','psychic','rock','steel','water'}

    # Shift-1: speed column contains a type name
    shifted1 = df["speed"].astype(str).str.lower().isin(_types)
    if shifted1.any():
        s = df[shifted1].copy()
        extracted = s["japanese_name"].str.extract(
            r"^(.*?)([A-Za-z][A-Za-z0-9 \-\'\.♀♂\u2640\u2642\?]+)$")
        df.loc[shifted1, "japanese_name"]   = extracted[0].values
        df.loc[shifted1, "name"]            = extracted[1].values
        df.loc[shifted1, "percentage_male"] = pd.to_numeric(s["name"], errors="coerce")
        df.loc[shifted1, "pokedex_number"]  = s["percentage_male"]
        df.loc[shifted1, "sp_attack"]       = s["pokedex_number"]
        df.loc[shifted1, "sp_defense"]      = s["sp_attack"]
        df.loc[shifted1, "speed"]           = s["sp_defense"]
        df.loc[shifted1, "type1"]           = s["speed"].astype(str)
        df.loc[shifted1, "type2"]           = s["type1"]
        df.loc[shifted1, "weight_kg"]       = pd.to_numeric(s["type2"], errors="coerce")
        df.loc[shifted1, "generation"]      = pd.to_numeric(s["weight_kg"], errors="coerce")
        df.loc[shifted1, "is_legendary"]    = pd.to_numeric(s["generation"], errors="coerce")
        print(f"     -> fixed {shifted1.sum()} shift-1 rows")

    # Shift-2: sp_defense contains a type name (japanese_name absorbed english_name + percentage_male)
    # Mapping: pandas name=pokedex, percentage_male=sp_attack, pokedex_number=sp_defense,
    #   sp_attack=speed, sp_defense=type1, speed=type2, type1=weight_kg,
    #   type2=generation, weight_kg=is_legendary; generation/is_legendary=NaN (absorbed).
    shifted2 = (~shifted1) & df["sp_defense"].astype(str).str.lower().isin(_types)
    if shifted2.any():
        s = df[shifted2].copy()
        extracted = s["japanese_name"].str.extract(
            r"^(.*?)([A-Za-z][A-Za-z0-9 \-\'\.♀♂\u2640\u2642\?]+)$")
        df.loc[shifted2, "japanese_name"]   = extracted[0].values
        df.loc[shifted2, "name"]            = extracted[1].values
        df.loc[shifted2, "percentage_male"] = float("nan")
        df.loc[shifted2, "pokedex_number"]  = pd.to_numeric(s["name"], errors="coerce")
        df.loc[shifted2, "sp_attack"]       = s["percentage_male"]
        df.loc[shifted2, "sp_defense"]      = s["pokedex_number"]
        df.loc[shifted2, "speed"]           = pd.to_numeric(s["sp_attack"], errors="coerce")
        df.loc[shifted2, "type1"]           = s["sp_defense"].astype(str)
        df.loc[shifted2, "type2"]           = s["speed"]
        df.loc[shifted2, "weight_kg"]       = pd.to_numeric(s["type1"], errors="coerce")
        df.loc[shifted2, "generation"]      = pd.to_numeric(s["type2"], errors="coerce")
        df.loc[shifted2, "is_legendary"]    = pd.to_numeric(s["weight_kg"], errors="coerce")
        print(f"     -> fixed {shifted2.sum()} shift-2 rows")

    # ---------- Data cleaning ----------

    # Fix capture_rate: one entry has "30 (Meteorite)255 (Core)"
    df["capture_rate"] = df["capture_rate"].astype(str).str.extract(r"(\d+)").astype(int)

    df["type2"] = df["type2"].where(df["type2"].notna(), None)

    for col in ["height_m", "weight_kg", "percentage_male", "base_egg_steps", "base_happiness"]:
        df[col] = df[col].where(df[col].notna(), None)

    if "classfication" in df.columns:
        df.rename(columns={"classfication": "classification"}, inplace=True)

    # ---------- Insert into database ----------
    conn = _connect(database=DB_NAME)
    cursor = conn.cursor()

    insert_sql = """
    INSERT INTO pokemon_data (
        pokedex_number, name, japanese_name, classification,
        type1, type2,
        hp, attack, defense, sp_attack, sp_defense, speed, base_total,
        height_m, weight_kg,
        against_bug, against_dark, against_dragon, against_electric,
        against_fairy, against_fight, against_fire, against_flying,
        against_ghost, against_grass, against_ground, against_ice,
        against_normal, against_poison, against_psychic,
        against_rock, against_steel, against_water,
        capture_rate, base_egg_steps, base_happiness,
        experience_growth, percentage_male,
        abilities, generation, is_legendary
    ) VALUES (
        %s, %s, %s, %s,
        %s, %s,
        %s, %s, %s, %s, %s, %s, %s,
        %s, %s,
        %s, %s, %s, %s,
        %s, %s, %s, %s,
        %s, %s, %s, %s,
        %s, %s, %s,
        %s, %s, %s,
        %s, %s, %s,
        %s, %s,
        %s, %s, %s
    )
    """

    success = 0
    errors = 0
    for _, row in df.iterrows():
        try:
            values = (
                int(row["pokedex_number"]),
                str(row["name"]),
                str(row["japanese_name"]) if pd.notna(row["japanese_name"]) else None,
                str(row["classification"]) if pd.notna(row["classification"]) else None,
                str(row["type1"]),
                row["type2"],
                int(row["hp"]),
                int(row["attack"]),
                int(row["defense"]),
                int(row["sp_attack"]),
                int(row["sp_defense"]),
                int(row["speed"]) if pd.notna(row["speed"]) else 0,
                int(row["base_total"]),
                float(row["height_m"]) if pd.notna(row["height_m"]) else None,
                float(row["weight_kg"]) if pd.notna(row["weight_kg"]) else None,
                float(row["against_bug"]),
                float(row["against_dark"]),
                float(row["against_dragon"]),
                float(row["against_electric"]),
                float(row["against_fairy"]),
                float(row["against_fight"]),
                float(row["against_fire"]),
                float(row["against_flying"]),
                float(row["against_ghost"]),
                float(row["against_grass"]),
                float(row["against_ground"]),
                float(row["against_ice"]),
                float(row["against_normal"]),
                float(row["against_poison"]),
                float(row["against_psychic"]),
                float(row["against_rock"]),
                float(row["against_steel"]),
                float(row["against_water"]),
                int(row["capture_rate"]),
                int(row["base_egg_steps"]) if pd.notna(row["base_egg_steps"]) else None,
                int(row["base_happiness"]) if pd.notna(row["base_happiness"]) else None,
                int(row["experience_growth"]),
                float(row["percentage_male"]) if pd.notna(row["percentage_male"]) else None,
                str(row["abilities"]),
                int(row["generation"]) if pd.notna(row["generation"]) else 0,
                int(row["is_legendary"]) if pd.notna(row["is_legendary"]) else 0,
            )
            cursor.execute(insert_sql, values)
            success += 1
        except Exception as e:
            errors += 1
            print(f"     [WARN] Row {row['name']}: {e}")

    conn.commit()
    conn.close()
    print(f"[OK] Imported {success} Pokemon into 'pokemon_data' ({errors} errors)")

# ============================================================
# Step 4: Verify
# ============================================================
def verify():
    conn = _connect(database=DB_NAME)
    cursor = conn.cursor()

    checks = [
        ("Total Pokemon",            "SELECT COUNT(*) FROM pokemon_data"),
        ("Legendary count",          "SELECT COUNT(*) FROM pokemon_data WHERE is_legendary = 1"),
        ("Generations",              "SELECT DISTINCT generation FROM pokemon_data ORDER BY generation"),
        ("Type1 count",              "SELECT COUNT(DISTINCT type1) FROM pokemon_data"),
        ("Evaluations (should be 0)","SELECT COUNT(*) FROM saved_evaluations"),
    ]

    print("\n--- Verification ---")
    for label, sql in checks:
        cursor.execute(sql)
        result = cursor.fetchall()
        if len(result) == 1:
            print(f"  {label}: {result[0][0]}")
        else:
            print(f"  {label}: {[r[0] for r in result]}")

    print("\n--- Sample: Top 5 by base_total ---")
    cursor.execute("""
        SELECT pokedex_number, name, japanese_name, type1, type2, base_total, is_legendary
        FROM pokemon_data ORDER BY base_total DESC LIMIT 5
    """)
    for row in cursor.fetchall():
        print(f"  #{row[0]:>3} {row[1]:<20} {str(row[2] or ''):<20} "
              f"{row[3]:<10} {str(row[4] or ''):<10} Total={row[5]} Legendary={row[6]}")

    conn.close()
    print("\n[DONE] Database is ready for FastAPI backend!")

# ============================================================
# Main
# ============================================================
if __name__ == "__main__":
    print("=" * 50)
    print("PokeBattle Insight - Database Setup")
    print("=" * 50)

    create_database()
    create_tables()
    import_csv()
    verify()
