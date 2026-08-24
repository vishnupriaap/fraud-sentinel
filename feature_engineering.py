import pandas as pd

df = pd.read_csv("transactions.csv", parse_dates=["timestamp"])
df = df.sort_values(["user_id", "timestamp"]).reset_index(drop=True)

print(f"Loaded {len(df)} transactions")

# how unusual is this amount relative to the user's own average?
user_avg_amount = df.groupby("user_id")["amount"].transform("mean")
user_std_amount = df.groupby("user_id")["amount"].transform("std").fillna(1)
df["amount_deviation_from_user_avg"] = (df["amount"] - user_avg_amount) / user_std_amount


def flag_new_devices(group):
    seen = set()
    flags = []
    for device in group:
        flags.append(1 if device not in seen else 0)
        seen.add(device)
    return flags


df["is_new_device"] = df.groupby("user_id")["device_id"].transform(lambda g: flag_new_devices(g))


def count_recent_transactions(group_df, window_minutes):
    """Count how many transactions the same user made in the preceding window."""
    times = group_df["timestamp"].values
    window = pd.Timedelta(minutes=window_minutes)
    counts = []
    for i, t in enumerate(times):
        t = pd.Timestamp(t)
        window_start = t - window
        counts.append(((times[:i] >= window_start) & (times[:i] < t)).sum())
    return counts


df["transactions_last_5min"] = 0
df["transactions_last_1hr"] = 0

for user_id, group in df.groupby("user_id"):
    idx = group.index
    df.loc[idx, "transactions_last_5min"] = count_recent_transactions(group, 5)
    df.loc[idx, "transactions_last_1hr"] = count_recent_transactions(group, 60)

# network features - how many distinct users share this device / IP / beneficiary
df["accounts_per_device"] = df.groupby("device_id")["user_id"].transform("nunique")
df["accounts_per_ip"] = df.groupby("ip_address")["user_id"].transform("nunique")
df["accounts_per_beneficiary"] = df.groupby("beneficiary")["user_id"].transform("nunique")

df.to_csv("features.csv", index=False)
print("features.csv written")

summary = df.groupby("fraud_label")[[
    "amount_deviation_from_user_avg",
    "is_new_device",
    "transactions_last_5min",
    "accounts_per_device",
    "accounts_per_ip",
    "accounts_per_beneficiary",
]].mean()
print(summary)
