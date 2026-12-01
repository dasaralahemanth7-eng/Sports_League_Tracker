"""
AI / Machine Learning Module for Sports League & Stats Tracker.
Implements:
  1. Match Outcome Prediction (Random Forest & Logistic Regression)
     using engineered features: 5-match form, Head-to-Head ratio,
     Home Team Advantage, and Aggregate Player Ratings.
  2. Player Clustering & Similarity Scouting (K-Means + Euclidean Distance).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

FEATURE_COLUMNS = [
    "home_form_5",
    "away_form_5",
    "h2h_home_advantage",
    "home_venue_win_rate",
    "home_avg_rating",
    "away_avg_rating",
    "rating_diff",
]

ATTR_COLUMNS = [
    "overall_rating",
    "pace",
    "shooting",
    "passing",
    "dribbling",
    "defending",
    "stamina",
    "vision",
]

OUTCOME_LABELS = {0: "Away Win", 1: "Draw", 2: "Home Win"}


class SportsAnalyticsML:
    """Trains and serves match prediction and player scouting models from relational DB."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.rf_model: RandomForestClassifier | None = None
        self.lr_model: LogisticRegression | None = None
        self.match_scaler: StandardScaler | None = None
        self.metrics: dict[str, Any] = {}
        self.player_df: pd.DataFrame | None = None
        self.player_scaled: np.ndarray | None = None
        self.kmeans_model: KMeans | None = None
        self.cluster_names: dict[int, str] = {}

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _load_team_ratings(self, conn: sqlite3.Connection) -> dict[int, float]:
        rows = conn.execute(
            """SELECT p.team_id, AVG(pa.overall_rating) AS avg_rating
               FROM player p
               JOIN player_attributes pa ON pa.player_id = p.player_id
               WHERE pa.evaluated_date = (
                   SELECT MAX(pa2.evaluated_date) FROM player_attributes pa2 WHERE pa2.player_id = p.player_id
               )
               GROUP BY p.team_id"""
        ).fetchall()
        return {int(r["team_id"]): float(r["avg_rating"]) for r in rows}

    def _compute_features_for_pair(
        self,
        matches_df: pd.DataFrame,
        team_ratings: dict[int, float],
        home_id: int,
        away_id: int,
        before_date: str | None = None,
    ) -> dict[str, float]:
        hist = matches_df
        if before_date is not None:
            hist = matches_df[matches_df["match_date"] < before_date]

        def recent_form(tid: int) -> float:
            tm = hist[(hist["home_team_id"] == tid) | (hist["away_team_id"] == tid)].tail(5)
            if tm.empty:
                return 0.5
            pts = 0
            for _, r in tm.iterrows():
                if r["home_team_id"] == tid:
                    pts += 3 if r["home_goals"] > r["away_goals"] else (1 if r["home_goals"] == r["away_goals"] else 0)
                else:
                    pts += 3 if r["away_goals"] > r["home_goals"] else (1 if r["away_goals"] == r["home_goals"] else 0)
            return pts / (len(tm) * 3.0)

        h2h = hist[
            ((hist["home_team_id"] == home_id) & (hist["away_team_id"] == away_id))
            | ((hist["home_team_id"] == away_id) & (hist["away_team_id"] == home_id))
        ]
        if h2h.empty:
            h2h_adv = 0.5
        else:
            wins = 0.0
            for _, r in h2h.iterrows():
                if r["home_goals"] == r["away_goals"]:
                    wins += 0.5
                elif (r["home_team_id"] == home_id and r["home_goals"] > r["away_goals"]) or (
                    r["away_team_id"] == home_id and r["away_goals"] > r["home_goals"]
                ):
                    wins += 1.0
            h2h_adv = wins / len(h2h)

        home_games = hist[hist["home_team_id"] == home_id]
        if home_games.empty:
            home_wr = 0.5
        else:
            home_wr = float((home_games["home_goals"] > home_games["away_goals"]).mean())

        h_rat = team_ratings.get(home_id, 78.0)
        a_rat = team_ratings.get(away_id, 78.0)
        return {
            "home_form_5": round(recent_form(home_id), 4),
            "away_form_5": round(recent_form(away_id), 4),
            "h2h_home_advantage": round(h2h_adv, 4),
            "home_venue_win_rate": round(home_wr, 4),
            "home_avg_rating": round(h_rat, 2),
            "away_avg_rating": round(a_rat, 2),
            "rating_diff": round(h_rat - a_rat, 2),
        }

    def train_match_models(self) -> dict[str, Any]:
        conn = self._connect()
        try:
            matches = pd.read_sql_query(
                """SELECT match_id, match_date, home_team_id, away_team_id, home_goals, away_goals
                   FROM match
                   WHERE match_status = 'Completed'
                   ORDER BY match_date ASC, match_id ASC""",
                conn,
            )
            team_ratings = self._load_team_ratings(conn)
        finally:
            conn.close()

        if len(matches) < 12:
            raise ValueError("Not enough completed matches to train predictive models.")

        rows = []
        targets = []
        for _, m in matches.iterrows():
            feats = self._compute_features_for_pair(
                matches,
                team_ratings,
                int(m["home_team_id"]),
                int(m["away_team_id"]),
                before_date=str(m["match_date"]),
            )
            rows.append(feats)
            if m["home_goals"] > m["away_goals"]:
                targets.append(2)
            elif m["home_goals"] == m["away_goals"]:
                targets.append(1)
            else:
                targets.append(0)

        X = pd.DataFrame(rows, columns=FEATURE_COLUMNS)
        y = np.array(targets)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=42, stratify=y if len(np.unique(y)) == 3 else None
        )

        self.match_scaler = StandardScaler()
        X_train_s = self.match_scaler.fit_transform(X_train)
        X_test_s = self.match_scaler.transform(X_test)

        self.lr_model = LogisticRegression(max_iter=500, random_state=42)
        self.lr_model.fit(X_train_s, y_train)
        lr_acc = float(accuracy_score(y_test, self.lr_model.predict(X_test_s)))

        self.rf_model = RandomForestClassifier(
            n_estimators=150, max_depth=6, min_samples_leaf=2, random_state=42
        )
        self.rf_model.fit(X_train, y_train)
        rf_acc = float(accuracy_score(y_test, self.rf_model.predict(X_test)))

        importances = {
            col: round(float(imp), 4)
            for col, imp in zip(FEATURE_COLUMNS, self.rf_model.feature_importances_)
        }

        self.metrics = {
            "total_training_matches": int(len(matches)),
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "logistic_regression_accuracy": round(lr_acc, 4),
            "random_forest_accuracy": round(rf_acc, 4),
            "feature_importances": importances,
        }
        return self.metrics

    def predict_match(self, home_team_id: int, away_team_id: int) -> dict[str, Any]:
        if home_team_id == away_team_id:
            raise ValueError("Home team and away team must be distinct.")
        if self.rf_model is None or self.lr_model is None or self.match_scaler is None:
            self.train_match_models()

        conn = self._connect()
        try:
            matches = pd.read_sql_query(
                """SELECT match_id, match_date, home_team_id, away_team_id, home_goals, away_goals
                   FROM match WHERE match_status = 'Completed' ORDER BY match_date ASC""",
                conn,
            )
            team_ratings = self._load_team_ratings(conn)
            teams = {
                int(r["team_id"]): r["team_name"]
                for r in conn.execute("SELECT team_id, team_name FROM team").fetchall()
            }
        finally:
            conn.close()

        feats = self._compute_features_for_pair(matches, team_ratings, home_team_id, away_team_id)
        X_in = pd.DataFrame([feats], columns=FEATURE_COLUMNS)

        rf_probs = self.rf_model.predict_proba(X_in)[0]
        lr_probs = self.lr_model.predict_proba(self.match_scaler.transform(X_in))[0]
        # Ensemble blend (65% Random Forest + 35% Logistic Regression)
        blended = 0.65 * rf_probs + 0.35 * lr_probs
        classes = list(self.rf_model.classes_)
        prob_map = {OUTCOME_LABELS[int(c)]: round(float(p) * 100.0, 1) for c, p in zip(classes, blended)}
        for label in OUTCOME_LABELS.values():
            prob_map.setdefault(label, 0.0)

        predicted = max(prob_map.items(), key=lambda kv: kv[1])[0]
        return {
            "home_team_id": home_team_id,
            "away_team_id": away_team_id,
            "home_team_name": teams.get(home_team_id, f"Team {home_team_id}"),
            "away_team_name": teams.get(away_team_id, f"Team {away_team_id}"),
            "predicted_outcome": predicted,
            "probabilities": {
                "home_win": prob_map["Home Win"],
                "draw": prob_map["Draw"],
                "away_win": prob_map["Away Win"],
            },
            "engineered_features": feats,
            "model_metrics": self.metrics,
        }

    def fit_player_clusters(self, n_clusters: int = 4) -> pd.DataFrame:
        conn = self._connect()
        try:
            df = pd.read_sql_query(
                """SELECT p.player_id,
                          p.first_name || ' ' || p.last_name AS player_name,
                          p.position,
                          p.nationality,
                          t.team_id,
                          t.team_name,
                          pa.overall_rating, pa.pace, pa.shooting, pa.passing,
                          pa.dribbling, pa.defending, pa.stamina, pa.vision
                   FROM player p
                   JOIN team t ON p.team_id = t.team_id
                   JOIN player_attributes pa ON pa.player_id = p.player_id
                   WHERE pa.evaluated_date = (
                       SELECT MAX(pa2.evaluated_date) FROM player_attributes pa2 WHERE pa2.player_id = p.player_id
                   )""",
                conn,
            )
        finally:
            conn.close()

        scaler = StandardScaler()
        scaled = scaler.fit_transform(df[ATTR_COLUMNS])
        k = min(n_clusters, len(df))
        km = KMeans(n_clusters=k, n_init=10, random_state=42)
        df["cluster_id"] = km.fit_predict(scaled)

        # Label each cluster interpretably based on dominant centroid attributes
        names: dict[int, str] = {}
        for cid in range(k):
            sub = df[df["cluster_id"] == cid]
            if sub["shooting"].mean() >= sub["defending"].mean() + 15:
                names[cid] = "Attacking Finisher"
            elif sub["defending"].mean() >= sub["shooting"].mean() + 12:
                names[cid] = "Defensive Anchor"
            elif sub["passing"].mean() >= 80 and sub["vision"].mean() >= 78:
                names[cid] = "Creative Playmaker"
            else:
                names[cid] = "Balanced Utility"
        df["archetype"] = df["cluster_id"].map(names)

        self.player_df = df
        self.player_scaled = scaled
        self.kmeans_model = km
        self.cluster_names = names
        return df

    def find_similar_players(self, player_id: int, top_k: int = 5) -> dict[str, Any]:
        if self.player_df is None or self.player_scaled is None:
            self.fit_player_clusters()

        df = self.player_df
        matches = df.index[df["player_id"] == player_id].tolist()
        if not matches:
            raise ValueError(f"Player ID {player_id} not found.")
        idx = matches[0]
        target_vec = self.player_scaled[idx]
        dists = np.linalg.norm(self.player_scaled - target_vec, axis=1)

        out = df.copy()
        out["euclidean_distance"] = np.round(dists, 4)
        max_dist = float(dists.max()) or 1.0
        out["similarity_pct"] = np.round((1.0 - dists / max_dist) * 100.0, 1)

        similar = out[out["player_id"] != player_id].sort_values("euclidean_distance").head(top_k)
        target_row = out.loc[idx].to_dict()
        return {
            "target_player": target_row,
            "similar_players": similar.to_dict(orient="records"),
        }


if __name__ == "__main__":
    default_db = Path(__file__).resolve().parent.parent / "data" / "sports_league.db"
    ml = SportsAnalyticsML(default_db)
    metrics = ml.train_match_models()
    print("ML Training Metrics:", metrics)
    sample_pred = ml.predict_match(1, 2)
    print("Sample Prediction (Arsenal vs Man City):", sample_pred)
    ml.fit_player_clusters()
    sim = ml.find_similar_players(7, top_k=5)
    print("Top 5 Similar Players to", sim["target_player"]["player_name"], ":")
    for sp in sim["similar_players"]:
        print(f"  - {sp['player_name']} ({sp['team_name']}, {sp['position']}) | dist={sp['euclidean_distance']} | sim={sp['similarity_pct']}%")
