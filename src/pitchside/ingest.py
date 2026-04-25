"""
src/pitchside/ingest.py
Cricsheet IPL JSON → clean ball-by-ball parquet
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

import pandas as pd
from tqdm import tqdm


# ── Team name normalization ───────────────────────────────────────────────────

TEAM_NAME_MAP = {
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Kings XI Punjab":             "Punjab Kings",
    "Delhi Daredevils":            "Delhi Capitals",
    "Rising Pune Supergiants":     "Rising Pune Supergiant",
}

def normalize_team(name: str) -> str:
    return TEAM_NAME_MAP.get(name, name)


# ── Phase derivation ──────────────────────────────────────────────────────────

def get_phase(over: int) -> str:
    if over <= 5:
        return "powerplay"
    elif over <= 14:
        return "middle"
    else:
        return "death"


# ── Wicket helpers ────────────────────────────────────────────────────────────

BOWLER_WICKET_KINDS = {
    "bowled", "caught", "lbw", "stumped",
    "caught and bowled", "hit wicket"
}

def parse_wicket(ball: dict) -> tuple:
    """Return (is_wicket, kind, player_out, bowler_credited)."""
    wickets = ball.get("wickets") or []
    if not wickets:
        return False, None, None, False
    w = wickets[0]
    kind = w.get("kind")
    player_out = w.get("player_out")
    bowler_credited = kind in BOWLER_WICKET_KINDS
    return True, kind, player_out, bowler_credited


# ── Core delivery iterator ────────────────────────────────────────────────────

def iter_deliveries(match_path: Path) -> Iterator[dict]:
    with match_path.open(encoding="utf-8") as f:
        match = json.load(f)

    info     = match["info"]
    match_id = match_path.stem
    registry = info.get("registry", {}).get("people", {})

    teams = info["teams"]
    match_ctx = {
        "match_id":      match_id,
        "season":        str(info.get("season", "")),
        "match_date":    info["dates"][0],
        "venue":         info.get("venue"),
        "venue_clean":   info.get("venue"),   # placeholder — normalize post-load
        "city":          info.get("city"),
        "toss_winner":   normalize_team(info.get("toss", {}).get("winner", "")),
        "toss_decision": info.get("toss", {}).get("decision"),
        "winner":        normalize_team(info.get("outcome", {}).get("winner", "")),
    }

    delivery_idx = 0

    for innings_num, innings in enumerate(match["innings"], start=1):
        batting_team = normalize_team(innings["team"])
        bowling_team = normalize_team(
            teams[1] if innings["team"] == teams[0] else teams[0]
        )

        legal_ball_innings = 0

        batting_order = {}  # player_name → position
        position_counter = 0

        for over_block in innings.get("overs", []):
            over_num         = over_block["over"]
            phase            = get_phase(over_num)
            legal_ball_over  = 0

            for ball in over_block["deliveries"]:
                extras  = ball.get("extras") or {}
                wides   = extras.get("wides",   0)
                noballs = extras.get("noballs", 0)
                byes    = extras.get("byes",    0)
                legbyes = extras.get("legbyes", 0)

                is_legal = (wides == 0) and (noballs == 0)
                if is_legal:
                    legal_ball_over    += 1
                    legal_ball_innings += 1

                is_wicket, kind, player_out, bowler_credited = parse_wicket(ball)

                                # batting position
                if ball["batter"] not in batting_order:
                    position_counter += 1
                    batting_order[ball["batter"]] = position_counter
                if ball["non_striker"] not in batting_order:
                    position_counter += 1
                    batting_order[ball["non_striker"]] = position_counter
                batter_position = batting_order[ball["batter"]]

                yield {
                    # match identity
                    **match_ctx,
                    # innings & phase
                    "innings":            innings_num,
                    "batting_team":       batting_team,
                    "bowling_team":       bowling_team,
                    "over":               over_num,
                    "phase":              phase,
                    "ball_in_over":       legal_ball_over if is_legal else None,
                    "legal_ball_innings": legal_ball_innings if is_legal else None,
                    "delivery_idx":       delivery_idx,
                    # players
                    "batter":             ball["batter"],
                    "bowler":             ball["bowler"],
                    "non_striker":        ball["non_striker"],
                    "batter_id":          registry.get(ball["batter"]),
                    "bowler_id":          registry.get(ball["bowler"]),
                    "batting_position": batter_position,

                    # attributes — filled later via reference join
                    "batter_hand":        None,
                    "bowler_type":        None,
                    # runs
                    "runs_batter":        ball["runs"]["batter"],
                    "runs_extras":        ball["runs"]["extras"],
                    "runs_total":         ball["runs"]["total"],
                    # extras breakdown
                    "wides":              wides,
                    "noballs":            noballs,
                    "byes":               byes,
                    "legbyes":            legbyes,
                    "is_legal":           is_legal,
                    # wicket
                    "is_wicket":                is_wicket,
                    "wicket_kind":              kind,
                    "player_out":               player_out,
                    "bowler_credited_wicket":   bowler_credited,
                }

                delivery_idx += 1


# ── Build full DataFrame ──────────────────────────────────────────────────────

def build_ball_by_ball(json_dir: Path) -> pd.DataFrame:
    rows = []
    paths = sorted(json_dir.glob("*.json"))
    print(f"Found {len(paths)} match files")

    for p in tqdm(paths, desc="Parsing matches"):
        try:
            rows.extend(iter_deliveries(p))
        except (KeyError, json.JSONDecodeError) as e:
            print(f"  ⚠ skipping {p.name}: {e}")

    df = pd.DataFrame(rows)

    # dtypes — keeps parquet size small
    df["match_date"] = pd.to_datetime(df["match_date"])
    df["season"]     = df["season"].astype("category")
    df["phase"]      = pd.Categorical(
        df["phase"], categories=["powerplay", "middle", "death"], ordered=True
    )
    for col in ["innings", "over", "runs_batter", "runs_extras",
                "runs_total", "wides", "noballs", "byes", "legbyes"]:
        df[col] = df[col].astype("Int8")

    # stable sort
    df = df.sort_values(
        ["match_date", "match_id", "innings", "delivery_idx"]
    ).reset_index(drop=True)

    return df


# ── Run ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    JSON_DIR = Path("data/raw/ipl_json/ipl_json")
    OUT_PATH = Path("data/processed/deliveries.parquet")
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    df = build_ball_by_ball(JSON_DIR)

    print(f"\nShape: {df.shape}")
    print(f"Seasons: {sorted(df['season'].unique())}")
    print(f"Date range: {df['match_date'].min()} → {df['match_date'].max()}")
    print(f"\nSample:\n{df[['match_date','batting_team','batter','bowler','phase','runs_batter','is_wicket']].head(10)}")

    df.to_parquet(OUT_PATH, index=False)
    print(f"\nSaved → {OUT_PATH}  ({OUT_PATH.stat().st_size / 1e6:.1f} MB)")