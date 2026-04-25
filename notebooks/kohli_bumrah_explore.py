import pandas as pd

df = pd.read_parquet("data/processed/deliveries.parquet")

# filter to legal deliveries only — always do this for batting analysis
legal = df[df['is_legal'] == True]

# Kohli vs Bumrah — all time
matchup = legal[
    (legal['batter'] == 'V Kohli') &
    (legal['bowler'] == 'JJ Bumrah')
]

print("=== KOHLI vs BUMRAH — OVERALL ===")
print(f"Balls: {len(matchup)}")
print(f"Runs: {matchup['runs_batter'].sum()}")
print(f"Dismissals: {matchup['bowler_credited_wicket'].sum()}")
print(f"Strike Rate: {matchup['runs_batter'].sum() / len(matchup) * 100:.1f}")
print(f"Avg per dismissal: {matchup['runs_batter'].sum() / max(matchup['bowler_credited_wicket'].sum(), 1):.1f}")

print("\n=== BY PHASE ===")
phase_summary = matchup.groupby('phase', observed=True).agg(
    balls=('runs_batter', 'count'),
    runs=('runs_batter', 'sum'),
    dismissals=('bowler_credited_wicket', 'sum')
).assign(
    strike_rate=lambda x: (x['runs'] / x['balls'] * 100).round(1)
)
print(phase_summary)

print("\n=== BY SEASON ===")
season_summary = matchup.groupby('season', observed=True).agg(
    balls=('runs_batter', 'count'),
    runs=('runs_batter', 'sum'),
    dismissals=('bowler_credited_wicket', 'sum')
).assign(
    strike_rate=lambda x: (x['runs'] / x['balls'] * 100).round(1)
)
print(season_summary)

print("\n=== BALL BY BALL ===")
print(matchup[['match_date','season','phase','over','runs_batter','wicket_kind']].to_string())