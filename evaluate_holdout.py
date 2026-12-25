import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def load_aggregate(data_dir):
    cpu = pd.read_csv(Path(data_dir) / "vm_cpu_readings.csv.gz")
    cpu["timestamp"] = pd.to_numeric(cpu["timestamp"], errors="raise")
    cpu["avg_cpu"] = pd.to_numeric(cpu["avg_cpu"], errors="coerce")
    cpu = cpu[cpu["avg_cpu"].between(0, 100)].copy()
    cpu = cpu.drop_duplicates(subset=["timestamp", "vm_id"])
    return (
        cpu.groupby("timestamp")
        .agg(
            active_vm_count=("vm_id", "nunique"),
            aggregate_cpu_utilization=("avg_cpu", "mean"),
        )
        .reset_index()
        .sort_values("timestamp")
    )


def evaluate(data_dir):
    aggregate = load_aggregate(data_dir)
    if len(aggregate) < 25:
        raise ValueError("At least 25 timestamps are required.")

    train = aggregate.iloc[:-24]
    holdout = aggregate.iloc[-24:]

    rows = []
    for col in ["active_vm_count", "aggregate_cpu_utilization"]:
        forecast = np.repeat(train[col].iloc[-1], 24)
        error = holdout[col].to_numpy(dtype=float) - forecast
        rows.append({
            "target": col,
            "MAE": np.abs(error).mean(),
            "RMSE": np.sqrt((error ** 2).mean()),
            "bias (actual - forecast)": error.mean(),
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="challenge_data")
    args = parser.parse_args()
    print(evaluate(args.data).to_string(index=False, float_format="%.6f"))
