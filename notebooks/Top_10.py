import pandas as pd

df = pd.read_parquet("data/processed/deliveries.parquet")

# shape and columns
print(df.shape)
print(df.columns.tolist())

# first 10 rows
print(df.head(10))