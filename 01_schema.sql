-- ============================================================================
-- Sports League & Stats Tracker - SQLite 3NF / BCNF Relational Schema
-- DBMS Project-Based Learning (CSL0311)
-- ============================================================================
PRAGMA foreign_keys = ON;

-- 1. LEAGUE: Highest hierarchical entity
CREATE TABLE IF NOT EXISTS league (
    league_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    league_name     TEXT NOT NULL,
    country         TEXT NOT NULL,
    foundation_year INTEGER NOT NULL CHECK (foundation_year >= 1850 AND foundation_year <= 2100),
    UNIQUE (league_name, country)
);

-- 2. SEASON: Enforces official season date boundaries for matches
CREATE TABLE IF NOT EXISTS season (
    season_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    league_id       INTEGER NOT NULL,
    season_label    TEXT NOT NULL,
    start_date      TEXT NOT NULL,
    end_date        TEXT NOT NULL,
    CHECK (end_date > start_date),
    UNIQUE (league_id, season_label),
    FOREIGN KEY (league_id) REFERENCES league(league_id) ON DELETE RESTRICT
);

-- 3. STADIUM: Normalized out of TEAM to achieve 3NF (eliminates transitive dependency)
CREATE TABLE IF NOT EXISTS stadium (
    stadium_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    stadium_name    TEXT NOT NULL,
    city            TEXT NOT NULL,
    capacity        INTEGER NOT NULL CHECK (capacity > 0),
    UNIQUE (stadium_name, city)
);

-- 4. TEAM: Participates in a league and plays at a stadium
CREATE TABLE IF NOT EXISTS team (
    team_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    league_id       INTEGER NOT NULL,
    stadium_id      INTEGER NOT NULL,
    team_name       TEXT NOT NULL,
    short_name      TEXT NOT NULL CHECK (length(short_name) BETWEEN 2 AND 5),
    year_founded    INTEGER NOT NULL CHECK (year_founded >= 1850 AND year_founded <= 2100),
    UNIQUE (team_name, league_id),
    UNIQUE (short_name, league_id),
    FOREIGN KEY (league_id) REFERENCES league(league_id) ON DELETE RESTRICT,
    FOREIGN KEY (stadium_id) REFERENCES stadium(stadium_id) ON DELETE RESTRICT
);

-- 5. PLAYER: Registered to exactly one team at a time
CREATE TABLE IF NOT EXISTS player (
    player_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id         INTEGER NOT NULL,
    first_name      TEXT NOT NULL,
    last_name       TEXT NOT NULL,
    date_of_birth   TEXT NOT NULL,
    nationality     TEXT NOT NULL,
    position        TEXT NOT NULL CHECK (position IN ('GK', 'DEF', 'MID', 'FWD')),
    height_cm       REAL NOT NULL CHECK (height_cm BETWEEN 140 AND 230),
    weight_kg       REAL NOT NULL CHECK (weight_kg BETWEEN 45 AND 130),
    is_suspended    INTEGER NOT NULL DEFAULT 0 CHECK (is_suspended IN (0, 1)),
    last_transfer_date TEXT,
    FOREIGN KEY (team_id) REFERENCES team(team_id) ON DELETE RESTRICT
);

-- 6. PLAYER_ATTRIBUTES: Time-series technical & physical metrics for AI/ML
CREATE TABLE IF NOT EXISTS player_attributes (
    attr_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    player_id       INTEGER NOT NULL,
    evaluated_date  TEXT NOT NULL,
    overall_rating  INTEGER NOT NULL CHECK (overall_rating BETWEEN 1 AND 99),
    pace            INTEGER NOT NULL CHECK (pace BETWEEN 1 AND 99),
    shooting        INTEGER NOT NULL CHECK (shooting BETWEEN 1 AND 99),
    passing         INTEGER NOT NULL CHECK (passing BETWEEN 1 AND 99),
    dribbling       INTEGER NOT NULL CHECK (dribbling BETWEEN 1 AND 99),
    defending       INTEGER NOT NULL CHECK (defending BETWEEN 1 AND 99),
    stamina         INTEGER NOT NULL CHECK (stamina BETWEEN 1 AND 99),
    vision          INTEGER NOT NULL CHECK (vision BETWEEN 1 AND 99),
    UNIQUE (player_id, evaluated_date),
    FOREIGN KEY (player_id) REFERENCES player(player_id) ON DELETE CASCADE
);

-- 7. MATCH: Core transactional table linking two distinct teams
CREATE TABLE IF NOT EXISTS match (
    match_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    league_id       INTEGER NOT NULL,
    season_id       INTEGER NOT NULL,
    match_date      TEXT NOT NULL,
    home_team_id    INTEGER NOT NULL,
    away_team_id    INTEGER NOT NULL,
    home_goals      INTEGER NOT NULL DEFAULT 0 CHECK (home_goals >= 0),
    away_goals      INTEGER NOT NULL DEFAULT 0 CHECK (away_goals >= 0),
    match_status    TEXT NOT NULL DEFAULT 'Scheduled' CHECK (match_status IN ('Scheduled', 'Live', 'Completed', 'Postponed')),
    CHECK (home_team_id != away_team_id),
    UNIQUE (home_team_id, match_date),
    UNIQUE (away_team_id, match_date),
    FOREIGN KEY (league_id) REFERENCES league(league_id) ON DELETE RESTRICT,
    FOREIGN KEY (season_id) REFERENCES season(season_id) ON DELETE RESTRICT,
    FOREIGN KEY (home_team_id) REFERENCES team(team_id) ON DELETE RESTRICT,
    FOREIGN KEY (away_team_id) REFERENCES team(team_id) ON DELETE RESTRICT
);

-- 8. MATCH_EVENT: Associative entity resolving M:N between MATCH and PLAYER
CREATE TABLE IF NOT EXISTS match_event (
    event_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id        INTEGER NOT NULL,
    player_id       INTEGER NOT NULL,
    event_type      TEXT NOT NULL CHECK (event_type IN ('Goal', 'Assist', 'Yellow Card', 'Red Card', 'Sub_In', 'Sub_Out')),
    minute_occurred INTEGER NOT NULL CHECK (minute_occurred BETWEEN 1 AND 120),
    FOREIGN KEY (match_id) REFERENCES match(match_id) ON DELETE CASCADE,
    FOREIGN KEY (player_id) REFERENCES player(player_id) ON DELETE RESTRICT
);

-- 9. USERS: Role-Based Access Control (RBAC) accounts
CREATE TABLE IF NOT EXISTS users (
    user_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,
    role            TEXT NOT NULL CHECK (role IN ('SuperAdmin', 'LeagueOfficial', 'Fan')),
    managed_league_id INTEGER,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (managed_league_id) REFERENCES league(league_id) ON DELETE SET NULL
);

-- 10. AUDIT_LOG: Immutable database audit trail populated by triggers
CREATE TABLE IF NOT EXISTS audit_log (
    audit_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    table_name      TEXT NOT NULL,
    operation       TEXT NOT NULL CHECK (operation IN ('INSERT', 'UPDATE', 'DELETE')),
    record_id       INTEGER NOT NULL,
    actor           TEXT NOT NULL DEFAULT 'system',
    old_values      TEXT,
    new_values      TEXT,
    changed_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Helper session context table so application writes can tag actor username in triggers
CREATE TABLE IF NOT EXISTS app_session_context (
    ctx_id          INTEGER PRIMARY KEY CHECK (ctx_id = 1),
    current_actor   TEXT NOT NULL DEFAULT 'system'
);
INSERT OR IGNORE INTO app_session_context (ctx_id, current_actor) VALUES (1, 'system');

-- ============================================================================
-- INDEXES FOR QUERY OPTIMIZATION
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_team_league ON team(league_id);
CREATE INDEX IF NOT EXISTS idx_player_team ON player(team_id);
CREATE INDEX IF NOT EXISTS idx_attr_player_date ON player_attributes(player_id, evaluated_date DESC);
CREATE INDEX IF NOT EXISTS idx_match_league_season_date ON match(league_id, season_id, match_date);
CREATE INDEX IF NOT EXISTS idx_match_teams ON match(home_team_id, away_team_id);
CREATE INDEX IF NOT EXISTS idx_event_match ON match_event(match_id);
CREATE INDEX IF NOT EXISTS idx_event_player_type ON match_event(player_id, event_type);
CREATE INDEX IF NOT EXISTS idx_audit_table_time ON audit_log(table_name, changed_at DESC);

-- ============================================================================
-- TRIGGERS: AUDIT TRAILS & BUSINESS RULE ENFORCEMENT
-- ============================================================================

-- Enforce suspended player cannot participate in subsequent matches
CREATE TRIGGER IF NOT EXISTS trg_prevent_suspended_player_event
BEFORE INSERT ON match_event
FOR EACH ROW
WHEN (SELECT is_suspended FROM player WHERE player_id = NEW.player_id) = 1
BEGIN
    SELECT RAISE(ABORT, 'BUSINESS_RULE_VIOLATION: Player is currently suspended and ineligible for match events.');
END;

-- Automatically suspend a player upon receiving a Red Card
CREATE TRIGGER IF NOT EXISTS trg_red_card_auto_suspend
AFTER INSERT ON match_event
FOR EACH ROW
WHEN NEW.event_type = 'Red Card'
BEGIN
    UPDATE player
    SET is_suspended = 1
    WHERE player_id = NEW.player_id;
END;

-- Audit triggers on MATCH table
CREATE TRIGGER IF NOT EXISTS trg_match_audit_insert
AFTER INSERT ON match
FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, operation, record_id, actor, old_values, new_values)
    VALUES (
        'match',
        'INSERT',
        NEW.match_id,
        COALESCE((SELECT current_actor FROM app_session_context WHERE ctx_id = 1), 'system'),
        NULL,
        json_object(
            'match_id', NEW.match_id,
            'league_id', NEW.league_id,
            'season_id', NEW.season_id,
            'match_date', NEW.match_date,
            'home_team_id', NEW.home_team_id,
            'away_team_id', NEW.away_team_id,
            'home_goals', NEW.home_goals,
            'away_goals', NEW.away_goals,
            'match_status', NEW.match_status
        )
    );
END;

CREATE TRIGGER IF NOT EXISTS trg_match_audit_update
AFTER UPDATE ON match
FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, operation, record_id, actor, old_values, new_values)
    VALUES (
        'match',
        'UPDATE',
        NEW.match_id,
        COALESCE((SELECT current_actor FROM app_session_context WHERE ctx_id = 1), 'system'),
        json_object(
            'home_goals', OLD.home_goals,
            'away_goals', OLD.away_goals,
            'match_status', OLD.match_status
        ),
        json_object(
            'home_goals', NEW.home_goals,
            'away_goals', NEW.away_goals,
            'match_status', NEW.match_status
        )
    );
END;

CREATE TRIGGER IF NOT EXISTS trg_match_audit_delete
AFTER DELETE ON match
FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, operation, record_id, actor, old_values, new_values)
    VALUES (
        'match',
        'DELETE',
        OLD.match_id,
        COALESCE((SELECT current_actor FROM app_session_context WHERE ctx_id = 1), 'system'),
        json_object(
            'match_id', OLD.match_id,
            'home_team_id', OLD.home_team_id,
            'away_team_id', OLD.away_team_id,
            'home_goals', OLD.home_goals,
            'away_goals', OLD.away_goals,
            'match_status', OLD.match_status
        ),
        NULL
    );
END;

-- Audit triggers on MATCH_EVENT table
CREATE TRIGGER IF NOT EXISTS trg_match_event_audit_insert
AFTER INSERT ON match_event
FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, operation, record_id, actor, old_values, new_values)
    VALUES (
        'match_event',
        'INSERT',
        NEW.event_id,
        COALESCE((SELECT current_actor FROM app_session_context WHERE ctx_id = 1), 'system'),
        NULL,
        json_object(
            'event_id', NEW.event_id,
            'match_id', NEW.match_id,
            'player_id', NEW.player_id,
            'event_type', NEW.event_type,
            'minute_occurred', NEW.minute_occurred
        )
    );
END;

CREATE TRIGGER IF NOT EXISTS trg_match_event_audit_delete
AFTER DELETE ON match_event
FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, operation, record_id, actor, old_values, new_values)
    VALUES (
        'match_event',
        'DELETE',
        OLD.event_id,
        COALESCE((SELECT current_actor FROM app_session_context WHERE ctx_id = 1), 'system'),
        json_object(
            'event_id', OLD.event_id,
            'match_id', OLD.match_id,
            'player_id', OLD.player_id,
            'event_type', OLD.event_type,
            'minute_occurred', OLD.minute_occurred
        ),
        NULL
    );
END;

-- ============================================================================
-- ANALYTICAL VIEWS: DYNAMIC LEAGUE STANDINGS, TOP SCORERS & DISCIPLINE
-- ============================================================================
CREATE VIEW IF NOT EXISTS v_league_standings AS
WITH team_matches AS (
    SELECT
        m.league_id,
        m.season_id,
        m.home_team_id AS team_id,
        m.home_goals AS gf,
        m.away_goals AS ga,
        CASE WHEN m.home_goals > m.away_goals THEN 1 ELSE 0 END AS win,
        CASE WHEN m.home_goals = m.away_goals THEN 1 ELSE 0 END AS draw,
        CASE WHEN m.home_goals < m.away_goals THEN 1 ELSE 0 END AS loss
    FROM match m
    WHERE m.match_status = 'Completed'
    UNION ALL
    SELECT
        m.league_id,
        m.season_id,
        m.away_team_id AS team_id,
        m.away_goals AS gf,
        m.home_goals AS ga,
        CASE WHEN m.away_goals > m.home_goals THEN 1 ELSE 0 END AS win,
        CASE WHEN m.away_goals = m.home_goals THEN 1 ELSE 0 END AS draw,
        CASE WHEN m.away_goals < m.home_goals THEN 1 ELSE 0 END AS loss
    FROM match m
    WHERE m.match_status = 'Completed'
)
SELECT
    l.league_id,
    l.league_name,
    s.season_id,
    s.season_label,
    t.team_id,
    t.team_name,
    t.short_name,
    COUNT(tm.team_id) AS played,
    COALESCE(SUM(tm.win), 0) AS won,
    COALESCE(SUM(tm.draw), 0) AS drawn,
    COALESCE(SUM(tm.loss), 0) AS lost,
    COALESCE(SUM(tm.gf), 0) AS goals_for,
    COALESCE(SUM(tm.ga), 0) AS goals_against,
    COALESCE(SUM(tm.gf) - SUM(tm.ga), 0) AS goal_difference,
    COALESCE(SUM(tm.win) * 3 + SUM(tm.draw), 0) AS points
FROM team t
JOIN league l ON t.league_id = l.league_id
JOIN season s ON s.league_id = l.league_id
LEFT JOIN team_matches tm
    ON tm.team_id = t.team_id AND tm.season_id = s.season_id
GROUP BY l.league_id, l.league_name, s.season_id, s.season_label, t.team_id, t.team_name, t.short_name;

CREATE VIEW IF NOT EXISTS v_top_scorers AS
SELECT
    p.player_id,
    p.first_name || ' ' || p.last_name AS player_name,
    p.position,
    p.nationality,
    t.team_id,
    t.team_name,
    t.short_name,
    l.league_id,
    l.league_name,
    m.season_id,
    SUM(CASE WHEN me.event_type = 'Goal' THEN 1 ELSE 0 END) AS goals,
    SUM(CASE WHEN me.event_type = 'Assist' THEN 1 ELSE 0 END) AS assists,
    SUM(CASE WHEN me.event_type = 'Yellow Card' THEN 1 ELSE 0 END) AS yellow_cards,
    SUM(CASE WHEN me.event_type = 'Red Card' THEN 1 ELSE 0 END) AS red_cards,
    p.is_suspended
FROM player p
JOIN team t ON p.team_id = t.team_id
JOIN league l ON t.league_id = l.league_id
LEFT JOIN match_event me ON p.player_id = me.player_id
LEFT JOIN match m ON me.match_id = m.match_id
GROUP BY p.player_id, player_name, p.position, p.nationality, t.team_id, t.team_name, t.short_name, l.league_id, l.league_name, m.season_id, p.is_suspended;
