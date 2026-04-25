import pandas as pd

df = pd.read_parquet("data/processed/deliveries.parquet")

print("=== BASIC COUNTS ===")
print(f"Total deliveries: {len(df):,}")
print(f"Legal deliveries: {df['is_legal'].sum():,}")
print(f"Wides: {(df['wides'] > 0).sum():,}")
print(f"No balls: {(df['noballs'] > 0).sum():,}")
print(f"Total wickets: {df['is_wicket'].sum():,}")
print(f"Bowler credited: {df['bowler_credited_wicket'].sum():,}")

print("\n=== WICKET KINDS ===")
print(df['wicket_kind'].value_counts())

print("\n=== PHASES ===")
print(df.groupby('phase')['is_legal'].sum())

print("\n=== SEASONS ===")
print(df.groupby('season')['match_id'].nunique().sort_index())