-- ============================================================================
-- Sports League & Stats Tracker - Complex SQL Analytics & ACID Transactions
-- Demonstrates: Multi-table JOINs, CTEs, Window Functions, Subqueries,
--               Tie-Breaking Standings, Transactions & Concurrency Control
-- ============================================================================

-- 1. Window Function + CTE: League Standings with Official Tie-Breakers & Rank
WITH standings AS (
    SELECT * FROM v_league_standings WHERE league_id = 1 AND season_id = 2
)
SELECT
    RANK() OVER (
        ORDER BY points DESC, goal_difference DESC, goals_for DESC, team_name ASC
    ) AS league_rank,
    team_name,
    played,
    won,
    drawn,
    lost,
    goals_for,
    goals_against,
    goal_difference,
    points
FROM standings
ORDER BY league_rank;

-- 2. Nested Subquery: Players scoring above the league's average goal tally
SELECT
    p.player_id,
    p.first_name || ' ' || p.last_name AS player_name,
    t.team_name,
    COUNT(me.event_id) AS total_goals
FROM player p
JOIN team t ON p.team_id = t.team_id
JOIN match_event me ON p.player_id = me.player_id
WHERE me.event_type = 'Goal'
GROUP BY p.player_id, player_name, t.team_name
HAVING COUNT(me.event_id) > (
    SELECT AVG(goal_count) FROM (
        SELECT COUNT(*) AS goal_count
        FROM match_event
        WHERE event_type = 'Goal'
        GROUP BY player_id
    )
)
ORDER BY total_goals DESC;

-- 3. Multi-Table JOIN + Aggregation: Shared Stadium Utilization (3NF Proof)
SELECT
    st.stadium_name,
    st.city,
    st.capacity,
    GROUP_CONCAT(t.team_name, ' & ') AS tenant_teams,
    COUNT(DISTINCT m.match_id) AS matches_hosted
FROM stadium st
JOIN team t ON t.stadium_id = st.stadium_id
LEFT JOIN match m ON m.home_team_id = t.team_id AND m.match_status = 'Completed'
GROUP BY st.stadium_id, st.stadium_name, st.city, st.capacity
ORDER BY matches_hosted DESC;

-- 4. Longitudinal Player Rating Progression (Time-Series Query)
SELECT
    p.first_name || ' ' || p.last_name AS player_name,
    t.team_name,
    pa.evaluated_date,
    pa.overall_rating,
    pa.overall_rating - LAG(pa.overall_rating) OVER (
        PARTITION BY pa.player_id ORDER BY pa.evaluated_date
    ) AS rating_delta
FROM player_attributes pa
JOIN player p ON pa.player_id = p.player_id
JOIN team t ON p.team_id = t.team_id
ORDER BY p.player_id, pa.evaluated_date;

-- 5. Head-to-Head Rivalry Summary Between Two Teams
SELECT
    m.match_date,
    ht.team_name AS home_team,
    m.home_goals,
    m.away_goals,
    at.team_name AS away_team,
    CASE
        WHEN m.home_goals > m.away_goals THEN ht.team_name
        WHEN m.away_goals > m.home_goals THEN at.team_name
        ELSE 'Draw'
    END AS winner
FROM match m
JOIN team ht ON m.home_team_id = ht.team_id
JOIN team at ON m.away_team_id = at.team_id
WHERE m.match_status = 'Completed'
  AND ((m.home_team_id = 1 AND m.away_team_id = 2)
    OR (m.home_team_id = 2 AND m.away_team_id = 1))
ORDER BY m.match_date DESC;

-- 6. ACID Transaction Block (PostgreSQL Concurrency Control Example)
-- Demonstrates Two-Phase Locking with SELECT ... FOR UPDATE
/*
BEGIN TRANSACTION ISOLATION LEVEL SERIALIZABLE;
    SELECT home_goals, away_goals, match_status
    FROM match
    WHERE match_id = 1
    FOR UPDATE;

    UPDATE match
    SET home_goals = 2, away_goals = 1, match_status = 'Completed'
    WHERE match_id = 1;

    INSERT INTO match_event (match_id, player_id, event_type, minute_occurred)
    VALUES (1, 3, 'Goal', 78);
COMMIT;
*/
