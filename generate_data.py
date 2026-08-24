"""
generate_data.py
-----------------
Creates a synthetic transaction dataset for the Fraud-Spike & Abuse-Ring Sentinel project.

WHAT THIS DOES (in order):
1. Creates 15 "normal" users, each with their own habits (usual amount, device, city, hours)
2. Generates ~80 normal transactions per user that follow their habits
3. Picks a few users and injects individual fraud (sudden huge amount, new device, velocity attack)
4. Creates one "fraud ring" - 5 users who secretly share a device/IP/beneficiary
5. Saves everything to transactions.csv

Run it with:  python generate_data.py
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
from faker import Faker

fake = Faker()
random.seed(42)
np.random.seed(42)

CITIES = ["Bangalore", "Mumbai", "Delhi", "Chennai", "Hyderabad", "Pune"]
PAYMENT_METHODS = ["UPI", "Card", "NetBanking", "Wallet"]


def create_users(n=15):
    users = []
    for i in range(n):
        user_id = f"U{i+1:03d}"
        users.append({
            "user_id": user_id,
            "account_age_days": random.randint(30, 1500),
            "usual_amount_low": random.choice([300, 500, 1000, 2000]),
            "usual_amount_high": None,  # set below
            "usual_city": random.choice(CITIES),
            "usual_device": f"D{random.randint(100,999)}",
            "usual_ip": fake.ipv4(),
            "usual_hour_start": random.randint(7, 10),
            "usual_hour_end": random.randint(19, 23),
            "usual_merchants": [f"M{random.randint(1,20)}" for _ in range(3)],
        })
    for u in users:
        u["usual_amount_high"] = u["usual_amount_low"] * random.randint(3, 6)
    return users



def generate_normal_transactions(user, n_transactions, start_date, txn_counter):
    rows = []
    for _ in range(n_transactions):
        day_offset = random.randint(0, 60)
        hour = random.randint(user["usual_hour_start"], user["usual_hour_end"])
        minute = random.randint(0, 59)
        ts = start_date + timedelta(days=day_offset, hours=hour, minutes=minute)

        amount = round(random.uniform(user["usual_amount_low"], user["usual_amount_high"]), 2)

        rows.append({
            "transaction_id": f"T{txn_counter[0]:06d}",
            "user_id": user["user_id"],
            "merchant_id": random.choice(user["usual_merchants"]),
            "timestamp": ts,
            "amount": amount,
            "payment_method": random.choice(PAYMENT_METHODS),
            "device_id": user["usual_device"],
            "ip_address": user["usual_ip"],
            "location": user["usual_city"],
            "beneficiary": f"B{random.randint(1,50)}",
            "transaction_status": "SUCCESS",
            "chargeback": 0,
            "refund": 0,
            "fraud_label": 0,
        })
        txn_counter[0] += 1
    return rows


def inject_sudden_anomaly(user, start_date, txn_counter):
    """One transaction way above the user's normal range."""
    ts = start_date + timedelta(days=random.randint(0, 60), hours=random.randint(0, 23))
    amount = user["usual_amount_high"] * random.uniform(8, 15)
    return [{
        "transaction_id": f"T{txn_counter[0]:06d}",
        "user_id": user["user_id"],
        "merchant_id": f"M{random.randint(1,20)}",
        "timestamp": ts,
        "amount": round(amount, 2),
        "payment_method": random.choice(PAYMENT_METHODS),
        "device_id": user["usual_device"],
        "ip_address": user["usual_ip"],
        "location": user["usual_city"],
        "beneficiary": f"B{random.randint(51,100)}",
        "transaction_status": "SUCCESS",
        "chargeback": 0,
        "refund": 0,
        "fraud_label": 1,
    }]


def inject_new_device_fraud(user, start_date, txn_counter):
    """Large transaction from a brand-new device."""
    ts = start_date + timedelta(days=random.randint(0, 60), hours=random.randint(0, 23))
    amount = user["usual_amount_high"] * random.uniform(5, 10)
    return [{
        "transaction_id": f"T{txn_counter[0]:06d}",
        "user_id": user["user_id"],
        "merchant_id": f"M{random.randint(1,20)}",
        "timestamp": ts,
        "amount": round(amount, 2),
        "payment_method": random.choice(PAYMENT_METHODS),
        "device_id": f"D{random.randint(1000,9999)}",  # new device, not their usual one
        "ip_address": fake.ipv4(),
        "location": random.choice(CITIES),
        "beneficiary": f"B{random.randint(51,100)}",
        "transaction_status": "SUCCESS",
        "chargeback": 0,
        "refund": 0,
        "fraud_label": 1,
    }]


def inject_velocity_attack(user, start_date, txn_counter):
    """Many transactions within a few minutes."""
    rows = []
    base_ts = start_date + timedelta(days=random.randint(0, 60), hours=random.randint(0, 23))
    n_burst = random.randint(10, 20)
    for i in range(n_burst):
        ts = base_ts + timedelta(seconds=i * random.randint(5, 25))
        rows.append({
            "transaction_id": f"T{txn_counter[0]:06d}",
            "user_id": user["user_id"],
            "merchant_id": f"M{random.randint(1,20)}",
            "timestamp": ts,
            "amount": round(random.uniform(user["usual_amount_low"], user["usual_amount_high"]), 2),
            "payment_method": random.choice(PAYMENT_METHODS),
            "device_id": user["usual_device"],
            "ip_address": user["usual_ip"],
            "location": user["usual_city"],
            "beneficiary": f"B{random.randint(1,50)}",
            "transaction_status": "SUCCESS",
            "chargeback": 0,
            "refund": 0,
            "fraud_label": 1,
        })
        txn_counter[0] += 1
    return rows



def inject_fraud_ring(start_date, txn_counter, ring_size=5):
    rows = []
    shared_device = f"D{random.randint(9000,9999)}"
    shared_ip = fake.ipv4()
    shared_beneficiary = f"B{random.randint(200,299)}"

    ring_users = [f"RING_U{i+1}" for i in range(ring_size)]

    for uid in ring_users:
        base_ts = start_date + timedelta(days=random.randint(0, 60), hours=random.randint(0, 23))
        for j in range(random.randint(2, 4)):
            ts = base_ts + timedelta(minutes=j * random.randint(1, 5))
            rows.append({
                "transaction_id": f"T{txn_counter[0]:06d}",
                "user_id": uid,
                "merchant_id": f"M{random.randint(1,20)}",
                "timestamp": ts,
                "amount": round(random.uniform(5000, 20000), 2),
                "payment_method": random.choice(PAYMENT_METHODS),
                "device_id": shared_device,   # <-- same device across all 5 users
                "ip_address": shared_ip,       # <-- same IP across all 5 users
                "location": random.choice(CITIES),
                "beneficiary": shared_beneficiary,  # <-- same beneficiary
                "transaction_status": "SUCCESS",
                "chargeback": 0,
                "refund": 0,
                "fraud_label": 1,
            })
            txn_counter[0] += 1
    return rows



def main():
    start_date = datetime(2026, 6, 1)
    txn_counter = [1]  # mutable counter shared across functions
    all_rows = []

    users = create_users(n=15)

    # Normal transactions for everyone
    for user in users:
        n = random.randint(60, 100)
        all_rows.extend(generate_normal_transactions(user, n, start_date, txn_counter))

    # Pick a few users to commit individual fraud
    fraud_users = random.sample(users, 4)
    all_rows.extend(inject_sudden_anomaly(fraud_users[0], start_date, txn_counter))
    all_rows.extend(inject_new_device_fraud(fraud_users[1], start_date, txn_counter))
    all_rows.extend(inject_velocity_attack(fraud_users[2], start_date, txn_counter))
    all_rows.extend(inject_sudden_anomaly(fraud_users[3], start_date, txn_counter))

    # Add one coordinated fraud ring
    all_rows.extend(inject_fraud_ring(start_date, txn_counter, ring_size=5))

    # Build final dataframe
    df = pd.DataFrame(all_rows)
    df = df.sort_values("timestamp").reset_index(drop=True)

    df.to_csv("transactions.csv", index=False)

    print("Done! Created transactions.csv")
    print(f"Total transactions: {len(df)}")
    print(f"Fraud transactions: {df['fraud_label'].sum()}")
    print(f"Normal transactions: {(df['fraud_label'] == 0).sum()}")
    print(f"Unique users (including ring): {df['user_id'].nunique()}")


if __name__ == "__main__":
    main()
