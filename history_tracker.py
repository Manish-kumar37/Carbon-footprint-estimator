# history_tracker.py
# Local progress tracking — the missing "Track" step in the measure -> act -> track -> share loop.
#
# Saves every calculation to a CSV file in the user's own folder (history.csv).
# No server, no database — keeps the project genuinely free and privacy-friendly.
# This is what turns the app from a one-time calculator into a behaviour-change tool.

import pandas as pd
import os
from datetime import datetime

HISTORY_FILE = "footprint_history.csv"


def save_entry(user_data: dict, analysis: dict) -> None:
    """Appends one calculation to the local history file."""
    entry = {
        "timestamp":        datetime.now().strftime("%Y-%m-%d %H:%M"),
        "total_daily_kg":   round(user_data["total_daily"], 2),
        "total_annual_kg":  round(user_data["total_annual"], 1),
        "transport_kg":     round(user_data["transport_co2"], 2),
        "food_kg":          round(user_data["food_co2"], 2),
        "energy_kg":        round(user_data["energy_co2"], 2),
        "shopping_kg":      round(user_data["shopping_co2"], 2),
        "rating":           analysis.get("rating", ""),
        "transport_mode":   user_data["transport_mode"],
        "diet":             user_data["diet"],
    }

    if os.path.exists(HISTORY_FILE):
        df = pd.read_csv(HISTORY_FILE)
        df = pd.concat([df, pd.DataFrame([entry])], ignore_index=True)
    else:
        df = pd.DataFrame([entry])

    df.to_csv(HISTORY_FILE, index=False)


def load_history() -> pd.DataFrame:
    """Returns all past entries, or an empty DataFrame if none exist yet."""
    if os.path.exists(HISTORY_FILE):
        return pd.read_csv(HISTORY_FILE)
    return pd.DataFrame(columns=[
        "timestamp", "total_daily_kg", "total_annual_kg",
        "transport_kg", "food_kg", "energy_kg", "shopping_kg",
        "rating", "transport_mode", "diet"
    ])


def get_trend_summary(df: pd.DataFrame) -> dict:
    """Compares the most recent entry to the first entry — the 'did I improve' check."""
    if len(df) < 2:
        return {"has_trend": False}

    first = df.iloc[0]
    latest = df.iloc[-1]
    change_kg = latest["total_daily_kg"] - first["total_daily_kg"]
    change_pct = (change_kg / first["total_daily_kg"] * 100) if first["total_daily_kg"] > 0 else 0

    return {
        "has_trend":       True,
        "first_date":      first["timestamp"],
        "latest_date":     latest["timestamp"],
        "change_kg":       round(change_kg, 2),
        "change_pct":      round(change_pct, 1),
        "improved":        change_kg < 0,
        "num_entries":     len(df),
    }
