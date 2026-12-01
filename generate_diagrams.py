"""
Generates publication-grade diagrams and real database/ML charts for the
DBMS PBL Final Report and GitHub documentation.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.predictor import SportsAnalyticsML

OUT_DIR = ROOT_DIR / "docs" / "diagrams"
OUT_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = ROOT_DIR / "data" / "sports_league.db"


def draw_box(ax, x, y, w, h, title, lines, header_color="#1e3a8a", body_color="#f8fafc", border_color="#334155"):
    # Header
    hdr_h = 0.42
    ax.add_patch(
        patches.FancyBboxPatch(
            (x, y + h - hdr_h), w, hdr_h,
            boxstyle="round,pad=0.02,rounding_size=0.06",
            facecolor=header_color, edgecolor=border_color, linewidth=1.3, zorder=3
        )
    )
    ax.text(x + w / 2, y + h - hdr_h / 2, title, ha="center", va="center", color="white", fontsize=9.5, fontweight="bold", zorder=4)
    # Body
    ax.add_patch(
        patches.FancyBboxPatch(
            (x, y), w, h - hdr_h,
            boxstyle="round,pad=0.02,rounding_size=0.06",
            facecolor=body_color, edgecolor=border_color, linewidth=1.1, zorder=2
        )
    )
    body_text = "\n".join(lines)
    ax.text(x + 0.12, y + h - hdr_h - 0.12, body_text, ha="left", va="top", color="#0f172a", fontsize=7.6, family="monospace", linespacing=1.35, zorder=4)


def draw_connector(ax, p1, p2, label="", color="#475569"):
    ax.annotate(
        "", xy=p2, xytext=p1,
        arrowprops=dict(arrowstyle="-|>", color=color, lw=1.4, shrinkA=2, shrinkB=2),
        zorder=1,
    )
    if label:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        ax.text(
            mx, my, label, ha="center", va="center", fontsize=7.5, fontweight="bold", color="#1e293b",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#e2e8f0", edgecolor="#94a3b8", lw=0.8),
            zorder=5,
        )


def make_er_diagram() -> None:
    fig, ax = plt.subplots(figsize=(14, 9.5), dpi=200)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9.5)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    ax.text(7, 9.15, "Entity-Relationship Schema (3NF / BCNF) - Sports League & Stats Tracker",
            ha="center", va="center", fontsize=13.5, fontweight="bold", color="#0f172a")

    draw_box(ax, 0.4, 6.6, 2.8, 2.0, "LEAGUE", [
        "PK league_id",
        "   league_name",
        "   country",
        "   foundation_year",
    ], header_color="#1d4ed8")

    draw_box(ax, 0.4, 3.6, 2.8, 2.1, "SEASON", [
        "PK season_id",
        "FK league_id",
        "   season_label",
        "   start_date",
        "   end_date",
    ], header_color="#1d4ed8")

    draw_box(ax, 4.1, 6.6, 2.9, 2.0, "STADIUM (3NF)", [
        "PK stadium_id",
        "   stadium_name",
        "   city",
        "   capacity",
    ], header_color="#0f766e")

    draw_box(ax, 4.1, 3.5, 2.9, 2.3, "TEAM", [
        "PK team_id",
        "FK league_id",
        "FK stadium_id",
        "   team_name",
        "   short_name",
        "   year_founded",
    ], header_color="#1e40af")

    draw_box(ax, 8.0, 6.1, 3.0, 2.5, "MATCH", [
        "PK match_id",
        "FK league_id, season_id",
        "FK home_team_id",
        "FK away_team_id",
        "   match_date",
        "   home_goals, away_goals",
        "   match_status",
    ], header_color="#7c2d12")

    draw_box(ax, 8.0, 2.9, 3.0, 2.3, "MATCH_EVENT (M:N)", [
        "PK event_id",
        "FK match_id",
        "FK player_id",
        "   event_type",
        "   minute_occurred",
    ], header_color="#9a3412")

    draw_box(ax, 4.1, 0.4, 2.9, 2.5, "PLAYER", [
        "PK player_id",
        "FK team_id",
        "   first_name, last_name",
        "   position, nationality",
        "   height_cm, weight_kg",
        "   is_suspended",
    ], header_color="#0369a1")

    draw_box(ax, 0.4, 0.4, 2.8, 2.5, "PLAYER_ATTRIBUTES", [
        "PK attr_id",
        "FK player_id",
        "   evaluated_date",
        "   overall_rating",
        "   pace, shooting, passing",
        "   dribbling, defending, vision",
    ], header_color="#0e7490")

    draw_box(ax, 11.4, 6.1, 2.3, 2.2, "USERS (RBAC)", [
        "PK user_id",
        "   username",
        "   password_hash",
        "   role",
        "FK managed_league_id",
    ], header_color="#4338ca")

    draw_box(ax, 11.4, 2.9, 2.3, 2.3, "AUDIT_LOG", [
        "PK audit_id",
        "   table_name",
        "   operation",
        "   record_id",
        "   actor",
        "   old_values, new_values",
    ], header_color="#334155")

    draw_connector(ax, (1.8, 6.6), (1.8, 5.7), "1:N")
    draw_connector(ax, (3.2, 7.2), (4.1, 5.1), "1:N")
    draw_connector(ax, (5.55, 6.6), (5.55, 5.8), "1:N")
    draw_connector(ax, (7.0, 4.9), (8.0, 7.1), "Home/Away 1:N")
    # Route SEASON -> MATCH cleanly below MATCH_EVENT / via midpoint label offset
    ax.annotate(
        "", xy=(8.0, 6.45), xytext=(3.2, 4.35),
        arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.4, connectionstyle="arc3,rad=-0.22"),
        zorder=1,
    )
    ax.text(
        3.65, 5.95, "1:N", ha="center", va="center", fontsize=7.5, fontweight="bold", color="#1e293b",
        bbox=dict(boxstyle="round,pad=0.18", facecolor="#e2e8f0", edgecolor="#94a3b8", lw=0.8),
        zorder=5,
    )
    draw_connector(ax, (9.5, 6.1), (9.5, 5.2), "1:N")
    draw_connector(ax, (5.55, 3.5), (5.55, 2.9), "1:N")
    draw_connector(ax, (7.0, 1.8), (8.0, 3.7), "1:N")
    draw_connector(ax, (4.1, 1.65), (3.2, 1.65), "1:N")
    draw_connector(ax, (11.0, 6.8), (11.4, 4.3), "Trigger")

    plt.tight_layout()
    plt.savefig(OUT_DIR / "01_er_diagram.png", dpi=200)
    plt.close(fig)


def make_architecture_diagram() -> None:
    fig, ax = plt.subplots(figsize=(13, 7.5), dpi=200)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 7.5)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    ax.text(6.5, 7.1, "Three-Tier System Architecture - Sports League & Stats Tracker",
            ha="center", va="center", fontsize=13.5, fontweight="bold", color="#0f172a")

    tiers = [
        (0.5, 4.9, 12.0, 1.75, "#dbeafe", "#1d4ed8", "TIER 1: PRESENTATION TIER (Client Layer)", [
            (0.9, 5.1, 3.4, 1.05, "League Dashboards", ["Live Standings (Tie-Breakers)", "Top Scorers & Discipline", "Interactive Match Timeline"]),
            (4.8, 5.1, 3.4, 1.05, "Admin & Official Portal", ["JWT Sign-In & Role Guards", "Schedule & Score Logger", "Client-Side Input Validation"]),
            (8.7, 5.1, 3.4, 1.05, "AI Analytics Views", ["Match Outcome Probabilities", "Player Similarity Scout", "Trigger Audit Trail Viewer"]),
        ]),
        (0.5, 2.6, 12.0, 1.85, "#dcfce7", "#15803d", "TIER 2: APPLICATION / LOGIC TIER (Python Backend + ML)", [
            (0.9, 2.8, 3.4, 1.15, "REST API & Auth Layer", ["FastAPI / HTTP REST API", "HMAC-SHA256 JWT + RBAC", "Parameterized SQL Queries"]),
            (4.8, 2.8, 3.4, 1.15, "Business Rules Engine", ["ACID Transaction Manager", "Season Boundary Validation", "Two-Phase Lock Coordination"]),
            (8.7, 2.8, 3.4, 1.15, "Scikit-Learn AI Engine", ["Random Forest & Logistic Reg.", "K-Means Player Clustering", "ETL Pipeline (Kaggle/Seed)"]),
        ]),
        (0.5, 0.35, 12.0, 1.8, "#fef3c7", "#b45309", "TIER 3: DATA TIER (Relational DBMS)", [
            (0.9, 0.55, 3.4, 1.1, "Normalized 3NF Schema", ["10 Relational Tables", "CHECK, UNIQUE & PK/FK", "ON DELETE RESTRICT"]),
            (4.8, 0.55, 3.4, 1.1, "Views & Indexes", ["v_league_standings", "v_top_scorers", "B-Tree Indexes on FK/Date"]),
            (8.7, 0.55, 3.4, 1.1, "Triggers & Audit Trail", ["Auto Red-Card Suspension", "Immutable AUDIT_LOG", "Row-Level Locking / MVCC"]),
        ]),
    ]

    for tx, ty, tw, th, bg, edge, title, cards in tiers:
        ax.add_patch(patches.FancyBboxPatch((tx, ty), tw, th, boxstyle="round,pad=0.05,rounding_size=0.12",
                                            facecolor=bg, edgecolor=edge, linewidth=1.8, zorder=1))
        ax.text(tx + 0.25, ty + th - 0.22, title, ha="left", va="center", fontsize=10, fontweight="bold", color=edge, zorder=2)
        for cx, cy, cw, ch, ctitle, clines in cards:
            draw_box(ax, cx, cy, cw, ch, ctitle, clines, header_color=edge, body_color="white", border_color=edge)

    draw_connector(ax, (6.5, 4.9), (6.5, 4.45), "HTTPS / JSON (JWT)", color="#1e293b")
    draw_connector(ax, (6.5, 2.6), (6.5, 2.15), "Parameterized SQL / ACID", color="#1e293b")

    plt.tight_layout()
    plt.savefig(OUT_DIR / "02_system_architecture.png", dpi=200)
    plt.close(fig)


def make_normalization_diagram() -> None:
    fig, ax = plt.subplots(figsize=(13.5, 6.2), dpi=200)
    ax.set_xlim(0, 13.5)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    ax.text(6.75, 5.85, "Relational Normalization Progression: UNF -> 1NF -> 2NF -> 3NF / BCNF",
            ha="center", va="center", fontsize=13, fontweight="bold", color="#0f172a")

    draw_box(ax, 0.3, 1.0, 2.9, 4.3, "UNF (Flat Spreadsheet)", [
        "MatchRow:",
        "  Match_ID",
        "  Match_Date",
        "  Home_Team",
        "  Stadium_Name",
        "  Stadium_Capacity",
        "  Goalscorers: 'Saka, Rice'",
        "",
        "Flaws:",
        " - Repeating groups",
        " - Update anomalies",
        " - Partial & transitive FDs",
    ], header_color="#b91c1c")

    draw_box(ax, 3.65, 1.0, 2.9, 4.3, "1NF (Atomic Values)", [
        "Eliminate repeating groups:",
        "MATCH(Match_ID, Date, ...)",
        "MATCH_STATS(",
        "  PK (Match_ID, Player_ID),",
        "  Player_Name,",
        "  Goals_Scored",
        ")",
        "",
        "Remaining Flaw:",
        " - Player_Name depends",
        "   only on Player_ID",
        "   (Partial Dependency)",
    ], header_color="#c2410c")

    draw_box(ax, 7.0, 1.0, 2.9, 4.3, "2NF (No Partial FD)", [
        "Decompose composite key:",
        "PLAYER(PK Player_ID,",
        "  Player_Name, Team_ID)",
        "MATCH_EVENT(PK Event_ID,",
        "  FK Match_ID, FK Player_ID,",
        "  Event_Type, Minute)",
        "",
        "Remaining Flaw:",
        " - TEAM.Stadium_Capacity",
        "   depends on Stadium_Name",
        "   (Transitive FD)",
    ], header_color="#0369a1")

    draw_box(ax, 10.35, 1.0, 2.85, 4.3, "3NF / BCNF (Final)", [
        "Remove transitive FD:",
        "STADIUM(PK Stadium_ID,",
        "  Stadium_Name, City,",
        "  Capacity)",
        "TEAM(PK Team_ID,",
        "  FK League_ID,",
        "  FK Stadium_ID, ...)",
        "",
        "Result:",
        " - Shared San Siro stored once",
        " - Zero redundancy",
        " - Every determinant is key",
    ], header_color="#15803d")

    draw_connector(ax, (3.2, 3.15), (3.65, 3.15), "Atomic")
    draw_connector(ax, (6.55, 3.15), (7.0, 3.15), "Full Key")
    draw_connector(ax, (9.9, 3.15), (10.35, 3.15), "No Trans.")

    plt.tight_layout()
    plt.savefig(OUT_DIR / "03_normalization_flow.png", dpi=200)
    plt.close(fig)


def make_analytics_and_ml_chart() -> None:
    conn = sqlite3.connect(str(DB_PATH))
    standings_df = pd.read_sql_query(
        """SELECT short_name, team_name, points, goal_difference, goals_for
           FROM v_league_standings
           WHERE league_id = 1 AND season_id = 1
           ORDER BY points DESC, goal_difference DESC""",
        conn,
    )
    scorers_df = pd.read_sql_query(
        """SELECT player_name, short_name, goals, assists
           FROM v_top_scorers
           WHERE league_id = 1 AND season_id = 1
           ORDER BY goals DESC, assists DESC LIMIT 8""",
        conn,
    )
    conn.close()

    ml = SportsAnalyticsML(DB_PATH)
    metrics = ml.train_match_models()
    cluster_df = ml.fit_player_clusters(n_clusters=4)

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9), dpi=200)
    fig.patch.set_facecolor("white")
    fig.suptitle("Observed DBMS & Machine Learning Analytics Output", fontsize=14, fontweight="bold", color="#0f172a", y=0.98)

    # Panel 1: EPL 2023-24 Standings Points
    ax1 = axes[0, 0]
    bars = ax1.barh(standings_df["team_name"][::-1], standings_df["points"][::-1], color="#2563eb")
    ax1.set_title("EPL 2023-24 Standings (SQL View v_league_standings)", fontsize=10.5, fontweight="bold")
    ax1.set_xlabel("Points")
    for bar, gd in zip(bars, standings_df["goal_difference"][::-1]):
        ax1.text(bar.get_width() + 0.4, bar.get_y() + bar.get_height() / 2,
                 f"{int(bar.get_width())} pts (GD {int(gd):+d})", va="center", fontsize=8)
    ax1.set_xlim(0, standings_df["points"].max() + 9)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)

    # Panel 2: Random Forest Feature Importance
    ax2 = axes[0, 1]
    fi = pd.Series(metrics["feature_importances"]).sort_values()
    ax2.barh(fi.index, fi.values, color="#0d9488")
    ax2.set_title(
        f"Match Outcome Model Feature Importances (RF Acc: {metrics['random_forest_accuracy']*100:.1f}%)",
        fontsize=10.5, fontweight="bold",
    )
    ax2.set_xlabel("Gini Importance")
    for idx, val in enumerate(fi.values):
        ax2.text(val + 0.004, idx, f"{val:.3f}", va="center", fontsize=8)
    ax2.set_xlim(0, fi.max() + 0.05)
    ax2.grid(axis="x", linestyle="--", alpha=0.4)

    # Panel 3: K-Means Player Scouting Clusters
    ax3 = axes[1, 0]
    palette = {
        "Attacking Finisher": "#ef4444",
        "Creative Playmaker": "#3b82f6",
        "Defensive Anchor": "#10b981",
        "Balanced Utility": "#f59e0b",
    }
    for arch, grp in cluster_df.groupby("archetype"):
        ax3.scatter(grp["shooting"], grp["defending"], label=arch, color=palette.get(arch, "#64748b"), s=55, alpha=0.85, edgecolors="white")
    ax3.set_title("K-Means Player Scouting Archetypes (n=96 Players)", fontsize=10.5, fontweight="bold")
    ax3.set_xlabel("Shooting Attribute")
    ax3.set_ylabel("Defending Attribute")
    ax3.legend(fontsize=8, loc="upper right")
    ax3.grid(True, linestyle="--", alpha=0.4)

    # Panel 4: Top Scorers
    ax4 = axes[1, 1]
    y_pos = np.arange(len(scorers_df))
    labels = [f"{r.player_name} ({r.short_name})" for r in scorers_df.itertuples()]
    ax4.barh(y_pos[::-1], scorers_df["goals"], color="#7c3aed", label="Goals")
    ax4.barh(y_pos[::-1], scorers_df["assists"], left=scorers_df["goals"], color="#a78bfa", label="Assists")
    ax4.set_yticks(y_pos[::-1])
    ax4.set_yticklabels(labels, fontsize=8)
    ax4.set_title("EPL 2023-24 Top Contributors (SQL View v_top_scorers)", fontsize=10.5, fontweight="bold")
    ax4.set_xlabel("Goal Contributions")
    ax4.legend(fontsize=8)
    ax4.grid(axis="x", linestyle="--", alpha=0.4)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    plt.savefig(OUT_DIR / "04_analytics_and_ml_results.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    make_er_diagram()
    make_architecture_diagram()
    make_normalization_diagram()
    make_analytics_and_ml_chart()
    print("Diagrams generated successfully in:", OUT_DIR)
