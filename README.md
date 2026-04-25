# PitchSide Matchup Engine

Ball-by-ball IPL analytics engine for tactical cricket insights.

## What this is
ML project to predict expected runs and dismissal probability 
for any batter-bowler matchup, accounting for venue, phase, and form.

## Stack
Python 3.11 · pandas · scikit-learn · xgboost · shap · streamlit

## Data
Cricsheet IPL ball-by-ball JSON · 285,907 deliveries · IPL 2008–2026

## Modules
- `src/pitchside/ingest.py` — raw JSON → clean parquet
- Analytics module (WIP)
- Matchup Engine ML model (WIP)


