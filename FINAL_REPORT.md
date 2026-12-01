# Project Based Learning (PBL) Final Report: Sports League & Stats Tracker

**Institution:** ITM University Gwalior (CSE / SOET)  
**Subject:** Data Base Management System (B.Tech III Semester) — **Subject Code:** `CSL0311`  
**Submitted To:** Mr. Suraj Sharma (Assistant Professor, CSE/SOET)  
**Submitted By:** D. Hemanth Kumar (`BETN1AI25152`), K. Ashok Kumar Reddy (`BETN1AI25121`), K. Shyam Sudarshan (`BETN1AI25118`), Ch. Rajesh (`BETN1AI25148`), C. Johnson (`BETN1AI25150`)

---

## Abstract

The **Sports League & Stats Tracker** is a three-tier relational Database Management System (DBMS) and AI-assisted analytical platform built to replace fragmented spreadsheets and paper match sheets in grassroots and semi-professional football leagues. The system implements a strictly normalized **3NF / BCNF** relational schema across 10 entities, enforces domain and referential integrity via `CHECK`, `UNIQUE`, and `ON DELETE RESTRICT` constraints, automates disciplinary suspensions and immutable audit logging through database triggers, guarantees **ACID** compliance under concurrent match updates, and integrates **Scikit-Learn** predictive models (Random Forest, Logistic Regression, and K-Means clustering) alongside a **JWT-secured RBAC** web dashboard.

---

## 1. Introduction & Problem Statement

Grassroots and mid-tier sports leagues frequently suffer from four systemic data management failures when relying on spreadsheets and manual tallying:
1. **Data Inconsistency:** Divergent spreadsheet copies produce conflicting goal counts and standings.
2. **High Latency & Human Error:** Manual calculation of points and goal differences delays table publication and risks erroneous rankings.
3. **Lack of Historical Continuity:** Per-season flat files prevent longitudinal player and club analysis.
4. **Concurrency & Security Gaps:** Simultaneous match updates cause lost updates, while flat files lack Role-Based Access Control (RBAC) and audit logs.

The Sports League & Stats Tracker resolves these challenges by centralizing all league operations in an ACID-compliant relational DBMS backed by a Python REST tier and responsive web dashboard.

---

## 2. Objectives & Scope

- **Primary Technical Objectives:**
  - Design and implement a 3NF/BCNF relational schema covering leagues, seasons, stadiums, teams, players, time-series player attributes, matches, match events, users, and audit logs.
  - Enforce strong entity, domain, and referential integrity (`PRIMARY KEY`, `FOREIGN KEY ... ON DELETE RESTRICT`, `CHECK`, `UNIQUE`).
  - Guarantee ACID transactions and concurrency control (`BEGIN IMMEDIATE` / `SERIALIZABLE` + `SELECT ... FOR UPDATE`).
- **Secondary Analytical Objectives:**
  - Automate standings with official tie-breakers (`Points -> Goal Difference -> Goals For -> Head-to-Head`), top scorer boards, and suspension tracking via SQL views and triggers.
  - Integrate Machine Learning models for match outcome prediction and K-Means player similarity scouting.
- **Scope:** Association Football (Soccer) across multi-season competitions, excluding live wearable biometrics, club financial payroll, and pitch-side computer vision.

---

## 3. System Architecture (Three-Tier)

![Three-Tier Architecture](diagrams/02_system_architecture.png)

1. **Presentation Tier:** HTML5, CSS3, and ES6 JavaScript Single-Page Dashboard (`frontend/`) offering standings, match timelines, AI predictions, player scouting, RBAC admin forms, and audit log inspection.
2. **Application / Logic Tier:** Python REST API (`backend/app.py` zero-dependency server + `backend/fastapi_app.py` FastAPI wrapper), HMAC-SHA256 JWT authentication, business rules engine, and Scikit-Learn ML engine (`ml/predictor.py`).
3. **Data Tier:** Relational DBMS supporting both **PostgreSQL 16** (`sql/postgresql/01_schema.sql` with PL/pgSQL triggers and stored procedures) and **SQLite** (`sql/sqlite/01_schema.sql` for zero-setup execution).

---

## 4. Database Design & Normalization (3NF / BCNF)

![ER Diagram](diagrams/01_er_diagram.png)

![Normalization Flow](diagrams/03_normalization_flow.png)

- **1NF:** Repeating `Goalscorers` lists are decomposed into atomic rows inside `MATCH_EVENT`.
- **2NF:** Partial dependencies on composite keys `(Match_ID, Player_ID)` are removed by isolating demographic data in `PLAYER` and event occurrences in `MATCH_EVENT`.
- **3NF / BCNF:** Transitive dependencies such as `Team_ID -> Stadium_Name -> Stadium_Capacity` are eliminated by extracting `STADIUM(stadium_id, stadium_name, city, capacity)` and referencing `stadium_id` as a foreign key in `TEAM`. In the seeded database, **AC Milan** and **Inter Milan** both reference **San Siro**, and **AS Roma** and **SS Lazio** both reference **Stadio Olimpico** without duplicating capacity or city metadata.

---

## 5. Seeded Dataset & ETL Results

`etl/load_european_soccer.py` supports both Kaggle's `European Soccer Database` (`database.sqlite`) and a deterministic multi-season seed dataset (`2` leagues, `4` seasons, `12` teams, `96` players, `120` matches, `560` match events, `680` trigger-generated audit records).

---

## 6. Observed Analytical & Machine Learning Results

![Observed DBMS and ML Analytics](diagrams/04_analytics_and_ml_results.png)

- **Match Outcome Prediction (`102` completed matches, 75/25 split):**
  - Random Forest Classifier Accuracy: **53.85%** (vs. 33.3% 3-class random baseline)
  - Logistic Regression Accuracy: **34.62%**
  - Top predictor feature: `rating_diff` (Gini importance `0.2234`)
- **K-Means Player Scouting:** Clusters `96` players into 4 archetypes (`Attacking Finisher`, `Creative Playmaker`, `Defensive Anchor`, `Balanced Utility`) and retrieves top-5 nearest neighbors via Euclidean distance in standardized 8-D attribute space.

---

## 7. Automated Verification Results

Running `python -m unittest tests/test_dbms_and_api.py -v` passes all **5 / 5** verification suites covering domain/referential constraints, red-card auto-suspension triggers, ACID rollback, multi-threaded write serialization, ML predictions, and JWT RBAC authorization.
