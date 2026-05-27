# PokeBattle Insight

![PokeBattle Insight](frontend/src/index.jpg)

PokeBattle Insight is a Pokemon analytics and battle evaluation web application. It combines a FastAPI backend, a React/Vite frontend, local Pokemon data, and Pokemon artwork to help users explore type strength, compare generations, inspect Pokemon profiles, and evaluate custom battle builds.

## Requirements

- Python 3.11+
- pip

## Run The App

Install the Python dependencies:

```powershell
python -m pip install -r requirements.txt
```

Start the FastAPI server:

```powershell
python -m uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

Open the app in a browser:

```text
http://127.0.0.1:8000
```

API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

## Main Features

### Insights Dashboard

![Bulbasaur](database/pokemon_data/images/0001_bulbasaur.png)

The Insights page presents the most important dataset patterns first:

- Type strength ranking with colored progress bars.
- Generation distribution chart.
- Strongest Pokemon ranking with Pokemon artwork.
- Stat correlation scatterplot for deeper comparisons.
- Six-stat heatmap for HP, Attack, Defense, Sp. Atk, Sp. Def, and Speed relationships.

### Battle Evaluator

![Charizard](database/pokemon_data/images/0006_charizard.png)

The Evaluator page helps users test custom Pokemon builds:

- Six-stat sliders for HP, Attack, Defense, Sp. Atk, Sp. Def, and Speed.
- Sticky input panel so users can adjust stats while reviewing results.
- Similar Pokemon template that finds the closest real Pokemon by stat profile.
- Radar chart for visual stat comparison.
- Battle tier, role recommendation, legendary potential, and tactical advice.
- Saved evaluation list for storing builds locally.

#### Similar Pokemon Template Algorithm

The Similar Pokemon Template is implemented as a nearest-neighbor search over the six battle stats. Its purpose is to answer: "Which real Pokemon has the most similar stat shape to the custom build entered by the user?"

Input features:

- `hp`
- `attack`
- `defense`
- `sp_attack`
- `sp_defense`
- `speed`

Implementation steps:

1. The frontend sends the user's six custom stat values to `POST /api/evaluate`.
2. The backend builds a target vector:

   ```text
   target = [hp, attack, defense, sp_attack, sp_defense, speed]
   ```

3. For every real Pokemon in the dataset, the backend reads the same six-stat vector.
4. The difference between the custom Pokemon and each real Pokemon is normalized by `255`, because the sliders use `0-255` as their stat range.
5. The backend calculates Euclidean distance:

   ```text
   distance = sqrt(sum(((pokemon_stat - custom_stat) / 255)^2))
   ```

6. The Pokemon with the smallest distance is selected as the most similar template.
7. The distance is converted into an easy-to-read similarity percentage:

   ```text
   similarity = (1 - distance / sqrt(6)) * 100
   ```

   `sqrt(6)` is used because there are six normalized stat dimensions, so it represents the maximum possible distance when every stat is completely different.

Output:

- Closest real Pokemon name
- Pokedex number
- Type information
- Base total
- Pokemon image
- Similarity percentage

This algorithm compares battle-stat structure only. It does not use name, type, generation, legendary status, or appearance when finding the closest Pokemon. This makes the result focused on combat profile similarity.

#### Legendary Prediction Algorithm

Legendary Prediction estimates whether a custom Pokemon build behaves like a legendary Pokemon based on its stat profile. It combines a machine-learning classifier with a transparent Base Total adjustment.

Input features:

- `hp`
- `attack`
- `defense`
- `sp_attack`
- `sp_defense`
- `speed`
- `base_total`

The backend calculates:

```text
base_total = hp + attack + defense + sp_attack + sp_defense + speed
```

Model training:

1. The backend loads the Pokemon dataset from `database/pokemon.csv`.
2. It cleans numeric columns and uses the original `is_legendary` column as the target label.
3. The model feature matrix contains the six stats plus `base_total`.
4. The training pipeline uses:

   ```text
   StandardScaler -> RandomForestClassifier
   ```

5. `StandardScaler` standardizes the feature values before classification.
6. `RandomForestClassifier` learns stat patterns that separate legendary and non-legendary Pokemon.
7. The classifier is configured with balanced class weights because legendary Pokemon are much less common than normal Pokemon.

Prediction process:

1. When the user changes the Evaluator sliders, the frontend sends the current stats to `POST /api/evaluate`.
2. The backend creates the same seven-feature row used during training.
3. The Random Forest model returns `model_legendary_probability`, which is the probability learned from the dataset.
4. The backend then applies an adjustment based on `base_total`.

Reason for the Base Total adjustment:

Some user-created builds can have extreme stat totals that are higher than most Pokemon in the dataset. A pure classifier may understate these cases if their exact pattern does not appear often in training data. To make the result more intuitive, the app blends model confidence with a rule-based power curve:

```text
final_probability = model_probability * 0.35 + power_probability * 0.65
```

The `power_probability` increases as `base_total` rises:

- Below `430`: low legendary potential
- `430-519`: moderate potential
- `520-599`: elite potential
- `600+`: strong legendary potential
- `900+`: very high legendary potential floor

Output:

- `legendary_probability`: final displayed probability
- `model_legendary_probability`: raw model probability
- `predicted_tier`: S/A/B/C/D style tier label
- `battle_role`: role estimated from K-Means cluster grouping
- `score_profile`: rule-based combat profile such as Physical Sweeper, Special Sweeper, Wall, Bulky Attacker, or Balanced

In short, Legendary Prediction uses Random Forest for dataset-based pattern recognition and Base Total adjustment for user-created builds that may go beyond normal Pokemon stat ranges.

### Pokedex Browser

![Pikachu](database/pokemon_data/images/0025_pikachu.png)

The Pokedex page supports fast browsing and filtering:

- Search by Pokemon name or Pokedex number.
- Filter by type, generation, and legendary status.
- View Pokemon artwork, classification, type tags, generation, physical data, capture rate, and base total.
- Inspect six-stat bars for each selected Pokemon.
- Save favorite Pokemon to the currently logged-in user account.

### Pokemon Comparison

The Compare page lets users choose two Pokemon and inspect side-by-side base stats, total score difference, abilities, and type matchup multipliers.

### Workflow And About Us

The Workflow page summarizes the project pipeline from data cleaning to feature engineering, modeling, and UI presentation. The About Us page documents the group responsibility split across data, modeling, frontend, and backend work.

## Tech Stack

- Backend: FastAPI
- Frontend: React + Vite
- Data processing: pandas, numpy, scikit-learn
- Database: SQLite for saved evaluations
- User data: SQLite users, sessions, saved evaluations, and Pokedex favorites
- Static assets: local Pokemon images served by FastAPI

## Project Structure

```text
DPW_Project/
  database/
    pokemon_data/          Pokemon CSV/JSON data and images
    pokebattle_app.sqlite3 Local saved-evaluation database, ignored by Git
  frontend/
    src/                   React source files
  src/
    main.py                FastAPI application and API routes
    static/                Built frontend served by FastAPI
  requirements.txt         Python dependencies
```

## API Overview

- `GET /api/meta` returns available stat columns, types, and generations.
- `GET /api/insights/summary` returns dashboard summaries and rankings.
- `GET /api/insights/scatter` returns scatterplot data.
- `GET /api/pokemon` supports search and filtering.
- `POST /api/evaluate` evaluates a custom stat build and returns battle recommendations.
- `GET /api/evaluations` returns locally saved evaluations.
- `POST /api/auth/register` and `POST /api/auth/login` create user sessions.
- `GET /api/favorites`, `POST /api/favorites/{pokedex_number}`, and `DELETE /api/favorites/{pokedex_number}` manage user favorites.

## Notes

- The built frontend is already available in `src/static`, so the app can run directly through FastAPI.
- Local saved evaluations are stored in SQLite and are not committed to Git.
- Pokemon images are loaded from the local dataset under `database/pokemon_data/images`.
