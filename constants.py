# constants.py
# Emission factors (kg CO2e per unit) — sourced from IPCC AR6, IEA 2023, DEFRA 2023

TRANSPORT_FACTORS = {
    "Petrol car (solo)":       0.192,   # kg CO2e per km
    "Diesel car (solo)":       0.171,
    "Electric car":            0.053,
    "Motorbike":               0.114,
    "City bus":                0.089,
    "Train (Indian Railways)": 0.041,
    "Metro / local train":     0.031,
    "Domestic flight":         0.255,   # per passenger-km
    "Auto-rickshaw (CNG)":     0.072,
    "Walking / cycling":       0.000,
}

FOOD_FACTORS = {
    "Vegan diet":              1.5,     # kg CO2e per day
    "Vegetarian diet":         2.1,
    "Meat once a week":        3.3,
    "Meat most days":          4.8,
    "Meat every meal":         7.2,
}

ENERGY_FACTORS = {
    "India grid electricity":  0.708,   # kg CO2e per kWh (CEA 2022)
    "Solar rooftop":           0.041,
    "LPG cooking (per kg)":    2.983,
    "PNG cooking (per m3)":    2.204,
    "Diesel generator (per L)":2.68,
}

SHOPPING_FACTORS = {
    "New clothing (per item)":    10.0,  # kg CO2e per item
    "Electronics (per device)":  200.0,
    "Online order (per package)": 0.5,
    "No new purchases":            0.0,
}

# India average annual per-capita: ~2.0 tCO2e (World Bank 2021)
# Global average: ~4.8 tCO2e
# Paris Agreement target: ~2.0 tCO2e by 2050
INDIA_AVERAGE_ANNUAL_KG  = 2000
GLOBAL_AVERAGE_ANNUAL_KG = 4800
PARIS_TARGET_ANNUAL_KG   = 2000

SDG_INFO = {
    "primary": {
        "number": 13,
        "name":   "Climate Action",
        "target": "13.2 — Integrate climate change measures into national policies"
    },
    "secondary": [
        {"number": 7,  "name": "Affordable and Clean Energy"},
        {"number": 12, "name": "Responsible Consumption and Production"},
        {"number": 11, "name": "Sustainable Cities and Communities"},
    ]
}

# ── AI / Data Center footprint factors ────────────────────────────────────────
# Sources (all peer-reviewed or first-party disclosures, 2025):
#   - OpenAI / Sam Altman blog (June 2025): 0.34 Wh + 0.000085 gal water per ChatGPT query
#   - Google Gemini Apps report (2025): median text prompt = 0.24 Wh
#   - Luccioni et al. (Hugging Face + Carnegie Mellon, 2023/2024): image gen = 2.91 Wh avg,
#     up to 11.49 Wh for least-efficient models; classification = 0.002-0.007 Wh
#   - Li et al. 2025 (Microsoft US data centers): 10-50 mL water per GPT-3-class response
#   - India grid carbon intensity: 0.708 kg CO2e/kWh (CEA 2022) — used to convert Wh -> gCO2e

AI_ENERGY_FACTORS = {
    # All values in Watt-hours (Wh) per single request, India-grid carbon-converted below
    "Short text query (e.g. ChatGPT/Claude chat)":   0.34,    # OpenAI 2025 disclosure
    "Long/complex text query (long context, agents)": 3.9,     # Jehham et al. 2025, o3-class
    "AI image generation (1024x1024)":                2.91,    # Luccioni et al. 2024 average
    "AI image generation (less efficient model)":     11.49,   # Luccioni et al. 2024 worst case
    "Simple AI classification (spam filter, tagging)": 0.005,  # Luccioni et al. 2024
}

AI_WATER_FACTORS = {
    # Millilitres (mL) of water per request — used for data center cooling
    "Short text query (e.g. ChatGPT/Claude chat)":    0.32,   # OpenAI 2025 (0.000085 gal)
    "Long/complex text query (long context, agents)":  3.5,    # scaled from energy ratio
    "AI image generation (1024x1024)":                 2.7,    # scaled from energy ratio
    "AI image generation (less efficient model)":      10.6,   # scaled from energy ratio
    "Simple AI classification (spam filter, tagging)":  0.01,  # scaled from energy ratio
}

# Conversion: India grid intensity used so this stays consistent with the rest of the app
GRID_CARBON_INTENSITY_KG_PER_KWH = 0.708  # CEA 2022, same factor as ENERGY_FACTORS above

# Reference comparisons for the "how much is that really" section
AI_COMPARISON_BENCHMARKS = {
    "Google search":                0.30,   # Wh, Google's own published estimate
    "Full smartphone charge":       12.0,   # Wh, typical phone battery
    "LED bulb, 1 hour":              9.0,   # Wh, typical 9W LED
    "2-hour HD movie streaming":   600.0,   # Wh, Netflix-class streaming
}

