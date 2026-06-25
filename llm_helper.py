# llm_helper.py
# LLM backends for Carbon Footprint Estimator
#
# CHOOSE YOUR BACKEND (set in Streamlit sidebar):
#   1. Ollama + Granite  — 100% free, offline, no API key (RECOMMENDED)
#   2. IBM watsonx.ai    — Free Lite plan, needs IBM Cloud account
#   3. Hugging Face      — Free tier, rate-limited, needs HF account
#   4. Demo mode         — Offline mock, no setup at all

import json
import requests


# ── Shared prompt (works with all backends) ──────────────────────────────────

def build_prompt(user_data: dict) -> str:
    return f"""<|system|>
You are a carbon footprint expert and sustainability advisor specialising in India.
Respond ONLY with a valid JSON object — no markdown fences, no preamble, no explanation.
<|user|>
Analyse this user's carbon footprint and generate 5 actionable reduction tips.

USER LIFESTYLE:
- Transport: {user_data['transport_mode']}, {user_data['km_per_day']} km/day
- Diet: {user_data['diet']}
- Monthly electricity: {user_data['electricity_kwh']} kWh
- Cooking fuel: {user_data['cooking_fuel']}, {user_data['cooking_qty']} {user_data['cooking_unit']}/month
- Shopping: {user_data['shopping']}
- Household size: {user_data['household_size']} people
- City: {user_data.get('city', 'India')}

CALCULATED EMISSIONS:
- Transport: {user_data['transport_co2']:.2f} kg CO2e/day
- Food:      {user_data['food_co2']:.2f} kg CO2e/day
- Energy:    {user_data['energy_co2']:.2f} kg CO2e/day
- Shopping:  {user_data['shopping_co2']:.2f} kg CO2e/day
- DAILY TOTAL:  {user_data['total_daily']:.2f} kg CO2e
- ANNUAL TOTAL: {user_data['total_annual']:.0f} kg CO2e ({user_data['total_annual']/1000:.2f} tCO2e)

Reply with ONLY this JSON (no extra text):
{{
  "summary": "One sentence summary of their footprint",
  "rating": "Low or Moderate or High or Very High",
  "rating_reason": "One sentence explaining the rating",
  "breakdown_insight": "Two sentences on their largest emission source",
  "tips": [
    {{"title": "Tip title", "detail": "Two-sentence specific action.", "saving_kg_year": 200}},
    {{"title": "Tip title", "detail": "Two-sentence specific action.", "saving_kg_year": 150}},
    {{"title": "Tip title", "detail": "Two-sentence specific action.", "saving_kg_year": 120}},
    {{"title": "Tip title", "detail": "Two-sentence specific action.", "saving_kg_year": 80}},
    {{"title": "Tip title", "detail": "Two-sentence specific action.", "saving_kg_year": 50}}
  ],
  "comparison": {{
    "vs_india_avg":  "{user_data['total_annual'] / 2000 * 100:.0f}% of India average",
    "vs_global_avg": "{user_data['total_annual'] / 4800 * 100:.0f}% of global average",
    "trees_needed":  {int(user_data['total_annual'] / 21)},
    "equivalent":    "One vivid real-world equivalent e.g. driving X km in a petrol car"
  }},
  "sdg_link": "One sentence linking their footprint to SDG 13 Climate Action"
}}
<|assistant|>
"""


def _parse(raw: str) -> dict:
    """Strips markdown fences and extracts the first valid JSON object."""
    raw = raw.strip()
    if raw.startswith("```"):
        parts = raw.split("```")
        raw = parts[1][4:] if parts[1].startswith("json") else parts[1]
    raw = raw.strip()
    start = raw.find("{")
    end   = raw.rfind("}") + 1
    if start != -1 and end > start:
        raw = raw[start:end]
    return json.loads(raw)


# ── BACKEND 1: Ollama + Granite (FREE FOREVER, recommended) ──────────────────
#
# Setup (one-time, 5 minutes):
#   1. Download Ollama: https://ollama.com/download  (Windows / Mac / Linux)
#   2. Run in terminal:  ollama pull granite3.3:8b
#   3. Ollama starts automatically — nothing else needed
#
# granite3.3:8b  = ~5 GB download, needs 8 GB RAM
# granite3.3:2b  = ~2 GB download, works on any laptop (4 GB RAM)
#
# Completely offline after the one-time download.
# Apache 2.0 licence — cite this in your responsible AI section!

def get_llm_analysis_ollama(user_data: dict, model: str = "granite3.3:8b") -> dict:
    resp = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": model,
            "messages": [{"role": "user", "content": build_prompt(user_data)}],
            "stream": False,
            "options": {"temperature": 0.2, "num_predict": 900},
        },
        timeout=120,  # local inference can take 30-60s on CPU
    )
    resp.raise_for_status()
    raw = resp.json()["message"]["content"]
    return _parse(raw)


# ── BACKEND 2: IBM watsonx.ai (Free Lite plan, 50k tokens/month) ─────────────
#
# Setup:
#   1. Create IBM Cloud account: https://cloud.ibm.com (no credit card needed)
#   2. Go to https://dataplatform.cloud.ibm.com → New project → copy Project ID
#   3. Go to https://cloud.ibm.com/iam/apikeys → Create API key → copy it
#   4. Paste both into the Streamlit sidebar

def get_llm_analysis_watsonx(user_data: dict, api_key: str, project_id: str) -> dict:
    # Exchange API key for a short-lived IAM bearer token
    iam = requests.post(
        "https://iam.cloud.ibm.com/identity/token",
        data={"grant_type": "urn:ibm:params:oauth:grant-type:apikey", "apikey": api_key},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=15,
    )
    iam.raise_for_status()
    bearer = iam.json()["access_token"]

    resp = requests.post(
        "https://us-south.ml.cloud.ibm.com/ml/v1/text/generation?version=2023-05-29",
        json={
            "model_id":   "ibm/granite-13b-chat-v2",
            "input":      build_prompt(user_data),
            "parameters": {
                "decoding_method": "greedy",
                "max_new_tokens":  900,
                "stop_sequences":  ["<|user|>", "<|system|>"],
                "temperature":     0.2,
            },
            "project_id": project_id,
        },
        headers={"Authorization": f"Bearer {bearer}", "Content-Type": "application/json"},
        timeout=60,
    )
    resp.raise_for_status()
    return _parse(resp.json()["results"][0]["generated_text"])


# ── BACKEND 3: Hugging Face Serverless Inference (free tier, rate-limited) ────
#
# Setup:
#   1. Create account: https://huggingface.co/join (free)
#   2. Go to: https://huggingface.co/settings/tokens → New token (read) → copy it
#   3. Paste into Streamlit sidebar
#
# Rate limit: ~10-20 requests/hour on free tier (plenty for a demo/internship)
# Uses granite-3.3-8b-instruct hosted by HF's serverless inference

def get_llm_analysis_hf(user_data: dict, hf_token: str) -> dict:
    # Build a simple chat-style prompt without special tokens for HF API
    user_msg = build_prompt(user_data).replace("<|system|>", "").replace("<|user|>", "").replace("<|assistant|>", "").strip()

    resp = requests.post(
        "https://api-inference.huggingface.co/models/ibm-granite/granite-3.3-8b-instruct",
        json={
            "inputs": user_msg,
            "parameters": {
                "max_new_tokens": 900,
                "temperature":    0.2,
                "return_full_text": False,
            },
        },
        headers={"Authorization": f"Bearer {hf_token}"},
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    # HF returns either a list or a dict
    raw = data[0]["generated_text"] if isinstance(data, list) else data.get("generated_text", "")
    return _parse(raw)


# ── BACKEND 4: Demo / offline mock ───────────────────────────────────────────
# Use this for your screenshots, demos, and when testing the UI layout.

def get_llm_analysis_mock(user_data: dict) -> dict:
    annual = user_data['total_annual']
    rating = (
        "Low"       if annual < 1500 else
        "Moderate"  if annual < 3000 else
        "High"      if annual < 5000 else
        "Very High"
    )
    return {
        "summary": (
            f"Your annual footprint of {annual/1000:.1f} tCO2e is "
            f"{'below' if annual < 2000 else 'above'} the India average of 2.0 tCO2e, "
            f"mainly driven by your {user_data['transport_mode'].lower()} commute."
        ),
        "rating": rating,
        "rating_reason": (
            f"At {annual/1000:.1f} tCO2e/year your footprint is "
            f"{annual/2000*100:.0f}% of the India average "
            f"and {annual/4800*100:.0f}% of the global average."
        ),
        "breakdown_insight": (
            "Transport is typically the largest source for urban Indians. "
            "Shifting even 3 commute days per week to public transport can cut total emissions by 15-25%."
        ),
        "tips": [
            {
                "title": "Switch to metro or bus 3 days/week",
                "detail": "Replace your primary vehicle with metro, BRTS, or city bus on alternate days. "
                          "This alone can save 400+ kg CO2e per year in a city like Ahmedabad.",
                "saving_kg_year": 420,
            },
            {
                "title": "Try one meat-free day per week",
                "detail": "Plant-based meals emit 50-70% less CO2 than meat-heavy ones. "
                          "One meatless Monday saves roughly 180 kg CO2e annually.",
                "saving_kg_year": 180,
            },
            {
                "title": "Replace bulbs with LEDs",
                "detail": "LEDs use 75% less electricity for the same brightness. "
                          "Replacing 8 bulbs in a typical 3BHK saves ~95 kg CO2e per year.",
                "saving_kg_year": 95,
            },
            {
                "title": "Carpool with neighbours or colleagues",
                "detail": "Sharing a car with just one other person halves your per-km emissions. "
                          "A WhatsApp carpool group in your society takes 10 minutes to set up.",
                "saving_kg_year": 210,
            },
            {
                "title": "Batch your online orders",
                "detail": "Consolidate purchases into weekly orders instead of daily deliveries. "
                          "Last-mile delivery consolidation reduces per-package emissions by 30%.",
                "saving_kg_year": 40,
            },
        ],
        "comparison": {
            "vs_india_avg":  f"{annual/2000*100:.0f}% of India average",
            "vs_global_avg": f"{annual/4800*100:.0f}% of global average",
            "trees_needed":  int(annual / 21),
            "equivalent":    f"Equivalent to driving {int(annual/0.192):,} km in a petrol car",
        },
        "sdg_link": (
            "Reducing your personal carbon footprint directly supports SDG 13 (Climate Action) "
            "by lowering fossil fuel demand and demonstrating that sustainable urban lifestyles are achievable in India."
        ),
    }
