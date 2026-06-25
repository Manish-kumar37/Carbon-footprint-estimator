# ai_carbon.py
# "Your AI footprint" feature — personal calculator + general data center context.
#
# Why this matters for the project: AI tools (including this very app) are not carbon-free.
# Showing this transparently is part of Responsible AI — practicing what the app preaches.

from constants import AI_ENERGY_FACTORS, AI_WATER_FACTORS, GRID_CARBON_INTENSITY_KG_PER_KWH, AI_COMPARISON_BENCHMARKS


def calculate_ai_footprint(usage: dict) -> dict:
    """
    usage = {
        "short_queries_per_day": int,
        "long_queries_per_day": int,
        "images_per_day": int,
        "classification_calls_per_day": int,  # e.g. spam filters, auto-tagging running in background
    }
    Returns daily and annual energy (Wh), water (mL), and CO2e (kg).
    """
    daily_wh = (
        usage.get("short_queries_per_day", 0)          * AI_ENERGY_FACTORS["Short text query (e.g. ChatGPT/Claude chat)"] +
        usage.get("long_queries_per_day", 0)            * AI_ENERGY_FACTORS["Long/complex text query (long context, agents)"] +
        usage.get("images_per_day", 0)                  * AI_ENERGY_FACTORS["AI image generation (1024x1024)"] +
        usage.get("classification_calls_per_day", 0)    * AI_ENERGY_FACTORS["Simple AI classification (spam filter, tagging)"]
    )

    daily_water_ml = (
        usage.get("short_queries_per_day", 0)          * AI_WATER_FACTORS["Short text query (e.g. ChatGPT/Claude chat)"] +
        usage.get("long_queries_per_day", 0)            * AI_WATER_FACTORS["Long/complex text query (long context, agents)"] +
        usage.get("images_per_day", 0)                  * AI_WATER_FACTORS["AI image generation (1024x1024)"] +
        usage.get("classification_calls_per_day", 0)    * AI_WATER_FACTORS["Simple AI classification (spam filter, tagging)"]
    )

    daily_kwh = daily_wh / 1000
    daily_co2_kg = daily_kwh * GRID_CARBON_INTENSITY_KG_PER_KWH

    return {
        "daily_wh":        daily_wh,
        "daily_water_ml":  daily_water_ml,
        "daily_co2_kg":    daily_co2_kg,
        "annual_wh":       daily_wh * 365,
        "annual_water_l":  (daily_water_ml * 365) / 1000,   # convert to litres
        "annual_co2_kg":   daily_co2_kg * 365,
    }


def get_equivalent_comparison(daily_wh: float) -> str:
    """Returns a relatable comparison for the user's daily AI energy use."""
    phone_charges = daily_wh / AI_COMPARISON_BENCHMARKS["Full smartphone charge"]
    if phone_charges < 0.1:
        return f"About {daily_wh:.2f} Wh/day — less than 1/10th of a single phone charge"
    elif phone_charges < 1:
        return f"About {phone_charges:.1f}x a partial phone charge per day"
    else:
        return f"About {phone_charges:.1f} full smartphone charges worth of energy per day"


# ── General data center context (not personal — industry-wide figures) ───────
# These are the "bigger picture" numbers your internship asked about: the scale problem
# that exists independent of any one person's usage.

DATACENTER_FACTS = [
    {
        "stat": "772 billion",
        "label": "GPT-4o queries estimated in 2025 alone",
        "detail": "That's about 15% of all Google searches in 2024 — for one model, one company.",
    },
    {
        "stat": "391,000+ MWh",
        "label": "Annual energy for GPT-4o inference (2025 est.)",
        "detail": "Exceeds the annual electricity use of 35,000 US homes, 50 hospitals, or 325 universities.",
    },
    {
        "stat": "5.6 billion gallons",
        "label": "Water Google's data centers used in 2023",
        "detail": "A 20% increase over 2022 — mostly for cooling server racks, not for the AI models directly.",
    },
    {
        "stat": "Up to 30x",
        "label": "More energy for AI images vs AI text",
        "detail": "A single GPT-4o generated image can emit ~5.6g CO2e — a viral image trend can add up to hundreds of tonnes.",
    },
]

INFRASTRUCTURE_INSIGHT = (
    "Research consistently finds that where and how a data center is built matters "
    "far more than any individual's usage habits. A query run at a facility using "
    "seawater cooling and renewable energy can have a dramatically smaller footprint "
    "than the same query run on an air-cooled, grid-powered facility. This is why this "
    "app shows both your personal AI usage AND the bigger picture — individual choices "
    "matter, but infrastructure and policy choices matter roughly 10-25x more."
)
