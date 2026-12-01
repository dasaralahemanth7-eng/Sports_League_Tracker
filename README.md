# Sports League & Stats Tracker (DBMS PBL)

A full-stack, three-tier **Database Management System (DBMS)** and **AI-Assisted Sports Analytics** platform developed for Project-Based Learning (**Subject: Data Base Management System, Code: CSL0311 — B.Tech III Semester, ITM University Gwalior**).

![Three-Tier Architecture](docs/diagrams/02_system_architecture.png)

## Team & Academic Metadata

- **Institution:** ITM University Gwalior (CSE / SOET)
- **Subject:** Data Base Management System (`CSL0311`, B.Tech III Semester)
- **Faculty Guide:** Mr. Suraj Sharma (Assistant Professor, CSE/SOET)
- **Team Members:**
  - D. Hemanth Kumar (`BETN1AI25152`)
  - K. Ashok Kumar Reddy (`BETN1AI25121`)
  - K. Shyam Sudarshan (`BETN1AI25118`)
  - Ch. Rajesh (`BETN1AI25148`)
  - C. Johnson (`BETN1AI25150`)

---

## Key DBMS & Engineering Features

1. **Normalized 3NF / BCNF Relational Schema (10 Entities):**
   - `LEAGUE`, `SEASON`, `STADIUM`, `TEAM`, `PLAYER`, `PLAYER_ATTRIBUTES`, `MATCH`, `MATCH_EVENT`, `USERS`, `AUDIT_LOG`.
   - Eliminates repeating groups (1NF), partial dependencies (2NF), and transitive dependencies (`STADIUM` normalized out of `TEAM` so shared venues like San Siro and Stadio Olimpico are stored once without update anomalies — 3NF/BCNF).
2. **Database Integrity Constraints:**
   - **Domain (`CHECK`) constraints:** non-negative scores (`home_goals >= 0 AND away_goals >= 0`), valid match minutes (`1..120`), distinct teams (`home_team_id != away_team_id`), valid positions (`GK`, `DEF`, `MID`, `FWD`).
   - **Referential Integrity (`ON DELETE RESTRICT`):** prevents deleting leagues, stadiums, or teams that still hold active child records.
   - **Uniqueness (`UNIQUE`):** prevents duplicate team registrations within a league or double-booking a team on the same match date.
3. **Database Triggers & Business Rules:**
   - **Immutable Audit Trail (`AUDIT_LOG`):** `INSERT`, `UPDATE`, and `DELETE` triggers automatically capture actor identity, old JSON values, new JSON values, and timestamps.
   - **Automated Disciplinary Enforcement:** Inserting a `Red Card` into `MATCH_EVENT` triggers `is_suspended = 1` on `PLAYER`; a `BEFORE INSERT` guard blocks suspended players from participating in subsequent matches.
4. **ACID Transactions & Concurrency Control:**
   - Match result logging executes atomically (`BEGIN IMMEDIATE ... COMMIT` in SQLite; `SERIALIZABLE` + `SELECT ... FOR UPDATE` stored procedure `sp_record_match_result` in PostgreSQL). Any constraint or trigger error rolls back the entire transaction.
5. **Automated Statistical Views & Tie-Breakers:**
   - SQL views `v_league_standings` and `v_top_scorers` dynamically aggregate points, goal differences, and player contributions, applying official tie-breaking rules: **Points -> Goal Difference -> Goals For -> Head-to-Head**.
6. **AI / Machine Learning Modules (`scikit-learn`):**
   - **Match Outcome Predictor:** Random Forest + Logistic Regression trained on engineered historical features (`home_form_5`, `away_form_5`, `h2h_home_advantage`, `home_venue_win_rate`, `home_avg_rating`, `away_avg_rating`, `rating_diff`).
   - **Player Clustering & Scouting:** K-Means clustering (`n_clusters=4`) + Euclidean similarity search in standardized 8-dimensional FIFA attribute space.
7. **Security & Role-Based Access Control (RBAC):**
   - PBKDF2-HMAC-SHA256 password hashing + HMAC-SHA256 JWT authentication across `SuperAdmin`, `LeagueOfficial` (scoped to assigned league), and `Fan` (read-only) roles, with 100% parameterized SQL queries.

---

## Entity-Relationship Diagram

![ER Diagram](docs/diagrams/01_er_diagram.png)

---

## Repository Structure

```text
sports-league-stats-tracker/
├── .env.example
├── .gitignore
├── Dockerfile
├── LICENSE
├── README.md
├── requirements.txt
├── docker-compose.yml
├── backend/
│   ├── app.py                  # Zero-dependency HTTP server + REST API
│   ├── db.py                   # DB manager, ACID transactions, JWT & RBAC
│   └── fastapi_app.py          # FastAPI ASGI app for uvicorn/Docker
├── docs/
│   ├── FINAL_REPORT.md         # Markdown version of the PBL Final Report
│   ├── generate_diagrams.py    # Matplotlib/Seaborn diagram & chart generator
│   └── diagrams/               # ER, Architecture, Normalization, ML plots
├── etl/
│   └── load_european_soccer.py # ETL loader (Kaggle SQLite or built-in seed)
├── frontend/
│   ├── index.html              # Responsive SPA Dashboard
│   ├── styles.css              # Dark analytical UI theme
│   └── app.js                  # Interactive standings, match center, AI & audit UI
├── ml/
│   └── predictor.py            # Random Forest, Logistic Regression & K-Means Scout
├── sql/
│   ├── 03_analytics_and_transactions.sql
│   ├── postgresql/
│   │   └── 01_schema.sql       # PostgreSQL 16 DDL, PL/pgSQL triggers & SP
│   └── sqlite/
│       └── 01_schema.sql       # SQLite 3NF DDL, triggers & analytical views
└── tests/
    └── test_dbms_and_api.py    # Automated DBMS constraints, triggers, ACID & API tests
```

---

## Quick Start (Local Zero-Setup)

Python 3.10+ with `numpy`, `pandas`, `scikit-learn`, and `matplotlib` is all that is required:

```bash
# 1. Initialize and seed the 3NF database
python etl/load_european_soccer.py --reset

# 2. Run the automated DBMS, ML, and RBAC test suite
python -m unittest tests/test_dbms_and_api.py -v

# 3. Start the web server & dashboard
python backend/app.py
```

Open `http://127.0.0.1:8000` in your browser.

### Demo Credentials (RBAC)

| Role | Username | Password | Privileges |
| :--- | :--- | :--- | :--- |
| SuperAdmin | `admin` | `Admin@123` | Global read/write across all leagues |
| LeagueOfficial | `epl_official` | `Official@123` | Write access scoped to English Premier League |
| Fan | `fan_viewer` | `Fan@123` | Read-only access to public dashboards |

### Optional: Loading Kaggle European Soccer Dataset

Download `database.sqlite` from Kaggle (`https://www.kaggle.com/hugomathien/soccer`) and run:

```bash
python etl/load_european_soccer.py --source path/to/database.sqlite --reset
```

### Optional: Docker + PostgreSQL 16 Deployment

```bash
docker compose up --build
```
