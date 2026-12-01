"""
Automated Verification Suite for Sports League & Stats Tracker (DBMS PBL).
Tests:
  1. 3NF Schema & Integrity Constraints (CHECK, UNIQUE, ON DELETE RESTRICT)
  2. Database Triggers (Audit Log Trail, Red-Card Auto-Suspension, Eligibility Guard)
  3. ACID Atomicity (Rollback on mid-transaction failure) & Concurrent Write Safety
  4. ML Models (Random Forest, Logistic Regression, K-Means Scouting)
  5. REST API & RBAC (JWT Auth, Fan 403, LeagueOfficial Scope, SuperAdmin Write)
"""
from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.db import DatabaseManager
from etl.load_european_soccer import initialize_database
from ml.predictor import SportsAnalyticsML


class TestSportsLeagueDBMS(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_sports.db"
        initialize_database(self.db_path, reset=True)
        self.db = DatabaseManager(self.db_path)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_domain_and_referential_integrity_constraints(self) -> None:
        with self.db.read_conn() as conn:
            # 1. Negative score must fail CHECK constraint
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    """INSERT INTO match (league_id, season_id, match_date, home_team_id, away_team_id, home_goals, away_goals, match_status)
                       VALUES (1, 2, '2025-04-01', 1, 2, -1, 2, 'Completed')"""
                )
            # 2. Team cannot play against itself
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    """INSERT INTO match (league_id, season_id, match_date, home_team_id, away_team_id, home_goals, away_goals, match_status)
                       VALUES (1, 2, '2025-04-02', 1, 1, 1, 1, 'Completed')"""
                )
            # 3. Minute must be within 1..120
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO match_event (match_id, player_id, event_type, minute_occurred) VALUES (1, 1, 'Goal', 135)"
                )
            # 4. ON DELETE RESTRICT prevents deleting team with linked players
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM team WHERE team_id = 1")

    def test_triggers_audit_and_red_card_suspension(self) -> None:
        sched = self.db.get_matches(1, 2, status="Scheduled")
        self.assertTrue(len(sched) >= 2)
        m1, m2 = sched[0]["match_id"], sched[1]["match_id"]

        # Log Red Card for player 3 in match m1
        self.db.record_match_result_atomic(
            m1,
            home_goals=1,
            away_goals=0,
            events=[{"player_id": 3, "event_type": "Red Card", "minute_occurred": 74}],
            actor="admin",
        )

        with self.db.read_conn() as conn:
            is_susp = conn.execute("SELECT is_suspended FROM player WHERE player_id = 3").fetchone()[0]
            self.assertEqual(is_susp, 1)

            audit = conn.execute(
                "SELECT operation, actor FROM audit_log WHERE table_name = 'match' AND record_id = ? ORDER BY audit_id DESC LIMIT 1",
                (m1,),
            ).fetchone()
            self.assertEqual(audit["operation"], "UPDATE")
            self.assertEqual(audit["actor"], "admin")

        # Attempting to log an event for suspended player 3 in m2 must fail and roll back m2!
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.record_match_result_atomic(
                m2,
                home_goals=3,
                away_goals=2,
                events=[{"player_id": 3, "event_type": "Goal", "minute_occurred": 12}],
                actor="admin",
            )

        with self.db.read_conn() as conn:
            m2_row = conn.execute("SELECT match_status, home_goals, away_goals FROM match WHERE match_id = ?", (m2,)).fetchone()
            self.assertEqual(m2_row["match_status"], "Scheduled")
            self.assertEqual(m2_row["home_goals"], 0)

    def test_concurrent_transactions_serialize_cleanly(self) -> None:
        sched = self.db.get_matches(1, 2, status="Scheduled")
        target_ids = [m["match_id"] for m in sched[:4]]
        errors: list[Exception] = []

        def worker(mid: int, idx: int) -> None:
            try:
                self.db.record_match_result_atomic(mid, idx, 1, [], actor=f"official_{idx}")
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=worker, args=(mid, i + 1)) for i, mid in enumerate(target_ids)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(errors, [])
        with self.db.read_conn() as conn:
            for i, mid in enumerate(target_ids):
                row = conn.execute("SELECT match_status, home_goals FROM match WHERE match_id = ?", (mid,)).fetchone()
                self.assertEqual(row["match_status"], "Completed")
                self.assertEqual(row["home_goals"], i + 1)

    def test_ml_prediction_and_kmeans_scouting(self) -> None:
        ml = SportsAnalyticsML(self.db_path)
        metrics = ml.train_match_models()
        self.assertGreater(metrics["total_training_matches"], 50)
        pred = ml.predict_match(1, 2)
        total_prob = sum(pred["probabilities"].values())
        self.assertAlmostEqual(total_prob, 100.0, delta=0.5)

        ml.fit_player_clusters(n_clusters=4)
        sim = ml.find_similar_players(7, top_k=5)
        self.assertEqual(len(sim["similar_players"]), 5)

    def test_rest_api_and_rbac_enforcement(self) -> None:
        import io
        import backend.app as app_mod

        app_mod.DB = self.db
        app_mod.ML = SportsAnalyticsML(self.db_path)
        app_mod.ML.train_match_models()
        app_mod.ML.fit_player_clusters()

        class _FakeHeaders(dict):
            def get(self, key, default=None):
                for k, v in self.items():
                    if k.lower() == key.lower():
                        return v
                return default

        def dispatch(path: str, method: str = "GET", body: dict | None = None, token: str = "") -> tuple[int, dict]:
            payload = json.dumps(body).encode("utf-8") if body is not None else b""
            headers = _FakeHeaders({"Content-Type": "application/json", "Content-Length": str(len(payload))})
            if token:
                headers["Authorization"] = f"Bearer {token}"

            handler = app_mod.SportsRequestHandler.__new__(app_mod.SportsRequestHandler)
            handler.path = path
            handler.headers = headers
            handler.rfile = io.BytesIO(payload)
            handler.wfile = io.BytesIO()
            handler.client_address = ("127.0.0.1", 0)
            captured = {"status": 200}

            handler.send_response = lambda code, message=None: captured.__setitem__("status", code)
            handler.send_header = lambda k, v: None
            handler.end_headers = lambda: None

            if method == "GET":
                handler.do_GET()
            else:
                handler.do_POST()
            return captured["status"], json.loads(handler.wfile.getvalue().decode("utf-8"))

        code, standings = dispatch("/api/standings?league_id=1&season_id=2")
        self.assertEqual(code, 200)
        self.assertEqual(len(standings["standings"]), 6)

        # Fan cannot write
        code, fan_login = dispatch("/api/auth/login", "POST", {"username": "fan_viewer", "password": "Fan@123"})
        self.assertEqual(code, 200)
        code, _ = dispatch(
            "/api/matches/schedule",
            "POST",
            {"league_id": 1, "season_id": 2, "match_date": "2025-03-20", "home_team_id": 1, "away_team_id": 2},
            token=fan_login["token"],
        )
        self.assertEqual(code, 403)

        # EPL Official cannot modify Serie A (league_id=2)
        code, epl_login = dispatch("/api/auth/login", "POST", {"username": "epl_official", "password": "Official@123"})
        self.assertEqual(code, 200)
        code, _ = dispatch(
            "/api/matches/schedule",
            "POST",
            {"league_id": 2, "season_id": 4, "match_date": "2025-03-20", "home_team_id": 7, "away_team_id": 8},
            token=epl_login["token"],
        )
        self.assertEqual(code, 403)

        # SuperAdmin can schedule within season bounds
        code, admin_login = dispatch("/api/auth/login", "POST", {"username": "admin", "password": "Admin@123"})
        self.assertEqual(code, 200)
        code, created = dispatch(
            "/api/matches/schedule",
            "POST",
            {"league_id": 1, "season_id": 2, "match_date": "2025-03-20", "home_team_id": 1, "away_team_id": 2},
            token=admin_login["token"],
        )
        self.assertEqual(code, 201)
        self.assertEqual(created["match"]["match_status"], "Scheduled")


if __name__ == "__main__":
    unittest.main(verbosity=2)
