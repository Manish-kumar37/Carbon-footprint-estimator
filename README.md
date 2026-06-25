# Carbon Footprint Estimator
### 1M1B × IBM SkillsBuild × AICTE — AI for Sustainability Internship

---

## Why this is a solution, not just a calculator

A footprint number alone doesn't change behaviour. This app closes the full loop:

1. **Measure** — calculate your personal daily/annual CO2e footprint
2. **Act** — get 5 AI-generated, personalised reduction tips
3. **Track** — every calculation is saved locally; the *My Progress* tab shows whether
   your changes are actually working over weeks/months
4. **Transparency** — the *AI's Footprint* tab shows the energy/water cost of the AI
   feature you just used, plus the industry-wide data center scale problem — because a
   sustainability tool that hides its own AI footprint isn't being fully honest

## Project Overview

**Title:** AI-Powered Carbon Footprint Tracker with AI Transparency
**SDG Alignment:** Primary — SDG 13 (Climate Action) | Secondary — SDG 7, 12, 11
**Problem Statement:** How might we help urban Indians not just measure but actually
reduce their carbon footprint over time, while being transparent that the AI helping
them also has a real environmental cost?

---

## How to Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

Opens at `http://localhost:8501`. Three tabs: **My Footprint** (calculator), **My Progress**
(trend tracking), **AI's Footprint** (AI/data center transparency).

### Using Ollama + Granite (recommended, free forever)
```bash
ollama pull granite3.3:8b
ollama serve
```
Then select "Ollama + Granite" in the sidebar. Fully offline, no API key, no rate limits.

Other backends: Demo mode (no setup), IBM watsonx.ai (free Lite plan), Hugging Face (free tier).
See in-app help text under each option for setup links.

---

## File Structure

```
carbon_footprint_app/
├── app.py              # Main Streamlit UI — 3 tabs
├── llm_helper.py        # LLM integration (Ollama/watsonx/HuggingFace/Demo)
├── constants.py          # Emission factors + AI energy/water factors (cited sources)
├── ai_carbon.py           # AI usage calculator + data center facts (NEW)
├── history_tracker.py      # Local CSV-based progress tracking (NEW)
├── requirements.txt
└── README.md
```

---

## What's new in this version

**My Progress tab** — every calculation auto-saves to `footprint_history.csv` (local,
private). Shows a trend line of your daily footprint over time, a stacked area chart of
category breakdown, and a clear "did you improve since your first entry" comparison.
This is what turns the tool from a one-time number into an actual behaviour-change loop.

**AI's Footprint tab** — two parts:
- *Personal AI calculator*: slide in your daily ChatGPT/Claude queries, images generated,
  and background AI calls (spam filters etc). Returns Wh, mL water, and kg CO2e — using
  the same India grid carbon intensity as the rest of the app, so numbers are comparable.
- *Industry context*: cited facts on data center scale (queries/year, energy vs US homes/
  hospitals, Google's water use, image-vs-text energy ratio) — because individual AI usage
  is a tiny fraction of the real infrastructure problem, and a complete project should say so.

All AI energy/water factors are cited in `constants.py` comments: OpenAI's June 2025
disclosure, Google's Gemini Apps report, Luccioni et al. (Hugging Face + Carnegie Mellon),
and Li et al. 2025 on Microsoft data center water use.

---

## Emission Factor Sources

| Category | Source |
|---|---|
| Electricity (India grid) | CEA CO2 Baseline 2022 (0.708 kg CO2e/kWh) |
| Transport | DEFRA GHG Conversion Factors 2023 |
| Diet | Poore & Nemecek 2018 (Science) |
| AI text query energy | OpenAI/Sam Altman blog, June 2025 (0.34 Wh) |
| AI image energy | Luccioni et al. 2023/2024, Hugging Face + CMU (2.91 Wh avg) |
| AI water use | OpenAI 2025 disclosure + Li et al. 2025 |
| Data center scale stats | arXiv 2505.09598 "How Hungry is AI?" + Google 2023 Env. Report |

---

## Responsible AI Considerations

- **Fairness:** Factors calibrated for India. Urban bias exists.
- **Transparency:** All math is deterministic Python with cited sources. LLM only interprets.
  The app discloses its OWN AI energy cost — see AI's Footprint tab.
- **Privacy:** History saved locally only. No data sent anywhere unless you choose a cloud backend.
- **Accuracy:** Estimates only, not certified accounting. AI energy figures carry published
  methodology caveats (different studies report 0.24-3.9 Wh per query depending on model/length).

---

## Impact Statement

**What changes:** Users move from a one-time "interesting number" to an ongoing habit —
checking My Progress monthly creates accountability that a static calculator can't.

**Who benefits:**
- Urban Indians who want to act on climate but lack a feedback loop to know if it's working
- Anyone using AI tools who wants to understand the real (if individually small) cost
- Educators/NGOs needing a free, India-specific, full-loop sustainability tool

**Scale:** If 10,000 users each cut 200 kg CO2e/year via the AI tips, that's 2,000 tonnes
avoided annually — roughly 95,000 trees' worth of absorption — and tracked, not just hoped for.

---

## For Your Internship Slides

1. **Problem Statement** — see above (note: covers BOTH personal footprint AND AI transparency gap)
2. **AI Solution Overview** — RAG-free LLM prompt workflow + closed measure→act→track loop
3. **Target Users** — Urban Indian students/professionals; secondary: AI-literate users wanting transparency
4. **Prototype** — Screenshot all 3 tabs; the My Progress trend line after 2+ entries is your strongest visual
5. **Responsible AI** — Use the section above; this project's standout feature is practicing what it preaches
6. **Expected Impact** — Impact Statement above
7. **SDG Alignment** — SDG 13 primary, SDG 7/11/12 secondary
