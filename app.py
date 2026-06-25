# app.py  —  Carbon Footprint Estimator
# Measure -> Act -> Track -> Share loop, plus AI's own footprint
# Run with: streamlit run app.py

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import requests

from constants import (
    TRANSPORT_FACTORS, FOOD_FACTORS, ENERGY_FACTORS, SHOPPING_FACTORS,
    INDIA_AVERAGE_ANNUAL_KG, GLOBAL_AVERAGE_ANNUAL_KG, PARIS_TARGET_ANNUAL_KG,
    SDG_INFO
)
from llm_helper import (
    get_llm_analysis_ollama,
    get_llm_analysis_watsonx,
    get_llm_analysis_hf,
    get_llm_analysis_mock,
)
from ai_carbon import (
    calculate_ai_footprint, get_equivalent_comparison,
    DATACENTER_FACTS, INFRASTRUCTURE_INSIGHT
)
from history_tracker import save_entry, load_history, get_trend_summary

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Carbon Footprint Estimator | SDG 13",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .sdg-badge {
        display:inline-block; padding:4px 14px;
        background:#E1F5EE; color:#0F6E56;
        border-radius:20px; font-size:13px; font-weight:600;
        margin-bottom:8px;
    }
    .tip-card {
        background:#F0FDF4; border-left:4px solid #1D9E75;
        border-radius:0 8px 8px 0; padding:12px 16px; margin-bottom:10px;
    }
    .fact-card {
        background:#FFF7ED; border-left:4px solid #D85A30;
        border-radius:0 8px 8px 0; padding:12px 16px; margin-bottom:10px;
    }
    .section-header { font-size:18px; font-weight:600; margin:24px 0 12px; color:#1F2937; }
    footer { visibility:hidden; }
</style>
""", unsafe_allow_html=True)


# ── Helper: calculate personal emissions ──────────────────────────────────────
def calculate_emissions(transport, km, diet, elec_kwh, cooking_fuel,
                         cooking_qty, cooking_unit, shopping, household):
    transport_daily = TRANSPORT_FACTORS[transport] * km
    food_daily = FOOD_FACTORS[diet]
    elec_daily = (elec_kwh * 0.708) / 30 / max(household, 1)

    if "LPG" in cooking_fuel:
        cooking_daily = (cooking_qty * ENERGY_FACTORS["LPG cooking (per kg)"]) / 30 / max(household, 1)
    elif "PNG" in cooking_fuel:
        cooking_daily = (cooking_qty * ENERGY_FACTORS["PNG cooking (per m3)"]) / 30 / max(household, 1)
    else:
        cooking_daily = 0.0

    energy_daily = elec_daily + cooking_daily

    if shopping == "No new purchases":
        shopping_daily = 0.0
    elif "clothing" in shopping.lower():
        shopping_daily = SHOPPING_FACTORS[shopping] * 2 / 30
    elif "electronics" in shopping.lower():
        shopping_daily = SHOPPING_FACTORS[shopping] / 180
    else:
        shopping_daily = SHOPPING_FACTORS.get(shopping, 0) * 4 / 30

    total_daily  = transport_daily + food_daily + energy_daily + shopping_daily
    total_annual = total_daily * 365

    return {
        "transport_co2": transport_daily,
        "food_co2":      food_daily,
        "energy_co2":    energy_daily,
        "shopping_co2":  shopping_daily,
        "total_daily":   total_daily,
        "total_annual":  total_annual,
    }


# ── Sidebar — inputs (shared across all tabs) ─────────────────────────────────
with st.sidebar:
    st.markdown('<div class="sdg-badge">🎯 SDG 13 — Climate Action</div>', unsafe_allow_html=True)
    st.title("Your Lifestyle")
    st.caption("Fill in your daily habits to estimate your carbon footprint.")

    st.subheader("🚗 Transport")
    transport = st.selectbox("Primary mode of travel", list(TRANSPORT_FACTORS.keys()), index=0)
    km_per_day = st.slider("Distance per day (km)", 0, 150, 20)

    st.subheader("🥗 Diet")
    diet = st.selectbox("Eating habits", list(FOOD_FACTORS.keys()), index=1)

    st.subheader("⚡ Home Energy")
    electricity_kwh = st.slider("Monthly electricity usage (kWh)", 0, 500, 120)
    cooking_fuel    = st.selectbox("Primary cooking fuel",
                                   ["LPG (cylinder)", "PNG (piped gas)", "Electric induction", "Biogas/solar"])
    if "LPG" in cooking_fuel:
        cooking_qty, cooking_unit = st.slider("LPG used per month (kg)", 0, 30, 6), "kg"
    elif "PNG" in cooking_fuel:
        cooking_qty, cooking_unit = st.slider("PNG used per month (m³)", 0, 30, 8), "m³"
    else:
        cooking_qty, cooking_unit = 0, "units"

    st.subheader("🛍 Shopping")
    shopping = st.selectbox("New purchases this month", list(SHOPPING_FACTORS.keys()), index=3)

    st.subheader("👨‍👩‍👧 Household")
    household_size = st.slider("People sharing your home", 1, 8, 3)
    city = st.text_input("Your city (optional)", placeholder="e.g. Ahmedabad")

    st.subheader("🤖 AI Backend")
    backend = st.selectbox(
        "Choose your LLM",
        [
            "Demo mode (no setup needed)",
            "Ollama + Granite (free forever, offline)",
            "IBM watsonx.ai (free Lite plan)",
            "Hugging Face (free tier)",
        ],
        index=0,
        help="Ollama is recommended — free, private, and runs on your laptop."
    )

    ollama_model = "granite3.3:8b"
    wx_api_key, wx_project, hf_token = "", "", ""

    if backend == "Ollama + Granite (free forever, offline)":
        ollama_model = st.selectbox(
            "Granite model",
            ["granite3.3:8b", "granite3.3:2b", "granite3.2:8b", "granite3.2:2b"],
            help="3.3:8b is best quality. Use 2b if your laptop has less than 8 GB RAM."
        )
        st.caption("Make sure Ollama is running: `ollama serve`")
    elif backend == "IBM watsonx.ai (free Lite plan)":
        wx_api_key = st.text_input("IBM Cloud API key", type="password",
                                    help="cloud.ibm.com → IAM → API keys → Create")
        wx_project = st.text_input("watsonx Project ID",
                                    help="dataplatform.cloud.ibm.com → your project → Manage → Project ID")
    elif backend == "Hugging Face (free tier)":
        hf_token = st.text_input("Hugging Face token", type="password",
                                  help="huggingface.co/settings/tokens → New token (read access)")

    calculate_btn = st.button("Calculate my footprint", type="primary", use_container_width=True)


# ── Main header ────────────────────────────────────────────────────────────────
st.title("🌍 Carbon Footprint Estimator")
st.markdown(
    "Measure your footprint, act on AI tips, **track your progress over time**, "
    "and see the footprint behind the AI helping you. Aligned with **SDG 13: Climate Action**."
)
st.divider()

tab_calc, tab_progress, tab_ai = st.tabs(["📊 My Footprint", "📈 My Progress", "🤖 AI's Footprint"])


# ════════════════════════════════════════════════════════════════════════════
# TAB 1 — MEASURE + ACT (the original calculator, now also saves to history)
# ════════════════════════════════════════════════════════════════════════════
with tab_calc:

    if not calculate_btn:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.info("**Step 1** — Fill in your lifestyle details in the sidebar")
        with col2:
            st.info("**Step 2** — Click 'Calculate my footprint'")
        with col3:
            st.info("**Step 3** — Get AI tips, then check the *My Progress* tab next month")

        st.markdown("---")
        st.markdown("#### How it works")
        cols = st.columns(4)
        labels = ["Transport", "Diet", "Home energy", "Shopping"]
        descs  = [
            "Daily commute distance and vehicle type determine your travel emissions.",
            "Meat production emits 10–50x more CO₂ than plant-based foods.",
            "India's grid is 68% coal — electricity use matters enormously.",
            "Manufacturing new goods embeds significant 'hidden' carbon."
        ]
        for c, l, d in zip(cols, labels, descs):
            with c:
                st.markdown(f"**{l}**")
                st.caption(d)

    else:
        emissions = calculate_emissions(
            transport, km_per_day, diet, electricity_kwh,
            cooking_fuel, cooking_qty, cooking_unit, shopping, household_size
        )

        user_data = {
            "transport_mode":  transport,
            "km_per_day":      km_per_day,
            "diet":            diet,
            "electricity_kwh": electricity_kwh,
            "cooking_fuel":    cooking_fuel,
            "cooking_qty":     cooking_qty,
            "cooking_unit":    cooking_unit,
            "shopping":        shopping,
            "household_size":  household_size,
            "city":            city or "India",
            **emissions
        }

        spinner_msg = {
            "Demo mode (no setup needed)":              "Loading demo analysis...",
            "Ollama + Granite (free forever, offline)": "Running Granite locally via Ollama (may take 30-60s)...",
            "IBM watsonx.ai (free Lite plan)":          "Calling IBM Granite on watsonx.ai...",
            "Hugging Face (free tier)":                 "Calling Granite on Hugging Face...",
        }.get(backend, "Analysing your footprint...")

        with st.spinner(spinner_msg):
            try:
                if backend == "Ollama + Granite (free forever, offline)":
                    analysis = get_llm_analysis_ollama(user_data, model=ollama_model)
                elif backend == "IBM watsonx.ai (free Lite plan)":
                    if not wx_api_key or not wx_project:
                        st.warning("Enter your IBM API key and Project ID to use watsonx.ai.")
                        analysis = get_llm_analysis_mock(user_data)
                    else:
                        analysis = get_llm_analysis_watsonx(user_data, wx_api_key, wx_project)
                elif backend == "Hugging Face (free tier)":
                    if not hf_token:
                        st.warning("Enter your Hugging Face token to use this backend.")
                        analysis = get_llm_analysis_mock(user_data)
                    else:
                        analysis = get_llm_analysis_hf(user_data, hf_token)
                else:
                    analysis = get_llm_analysis_mock(user_data)
            except requests.exceptions.ConnectionError:
                st.error(
                    "Could not connect to Ollama. Make sure it is running (`ollama serve`) "
                    f"and the model is downloaded (`ollama pull {ollama_model}`)."
                )
                analysis = get_llm_analysis_mock(user_data)
            except Exception as e:
                st.warning(f"AI call failed: {e}. Showing demo response.")
                analysis = get_llm_analysis_mock(user_data)

        # Save to history — this is what powers the "My Progress" tab
        save_entry(user_data, analysis)

        # Row 1 — key metrics
        st.markdown('<p class="section-header">Your footprint at a glance</p>', unsafe_allow_html=True)
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("Daily CO₂", f"{emissions['total_daily']:.1f} kg")
        with m2:
            annual_t = emissions['total_annual'] / 1000
            india_delta = emissions['total_annual'] - INDIA_AVERAGE_ANNUAL_KG
            st.metric("Annual CO₂", f"{annual_t:.2f} tCO₂e",
                      delta=f"{india_delta/1000:+.1f}t vs India avg", delta_color="inverse")
        with m3:
            st.metric("Trees to offset", f"{analysis['comparison']['trees_needed']}")
        with m4:
            st.metric("AI Rating", analysis['rating'])

        st.success("✅ Saved to your history — visit **My Progress** next time to see your trend.")
        st.divider()

        # Row 2 — charts
        st.markdown('<p class="section-header">Breakdown & benchmarks</p>', unsafe_allow_html=True)
        chart_col, bench_col = st.columns([1, 1])

        with chart_col:
            categories = ["Transport", "Food", "Energy", "Shopping"]
            values = [emissions['transport_co2']*365, emissions['food_co2']*365,
                      emissions['energy_co2']*365, emissions['shopping_co2']*365]
            fig_pie = go.Figure(go.Pie(
                labels=categories, values=values, hole=0.45,
                marker=dict(colors=["#185FA5","#1D9E75","#D85A30","#7F77DD"], line=dict(color="#ffffff", width=2)),
                textinfo="label+percent",
                hovertemplate="<b>%{label}</b><br>%{value:.0f} kg CO₂e/year<extra></extra>"
            ))
            fig_pie.update_layout(title="Annual emissions by category", height=320,
                                   margin=dict(t=40,b=0,l=0,r=0), showlegend=False,
                                   paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_pie, use_container_width=True)

        with bench_col:
            bench_labels = ["You", "India average", "Global average", "Paris target"]
            bench_values = [emissions['total_annual']/1000, INDIA_AVERAGE_ANNUAL_KG/1000,
                             GLOBAL_AVERAGE_ANNUAL_KG/1000, PARIS_TARGET_ANNUAL_KG/1000]
            fig_bar = go.Figure(go.Bar(
                x=bench_labels, y=bench_values,
                marker_color=["#185FA5","#888780","#D85A30","#1D9E75"],
                text=[f"{v:.1f}t" for v in bench_values], textposition="outside",
                hovertemplate="<b>%{x}</b><br>%{y:.2f} tCO₂e/year<extra></extra>"
            ))
            fig_bar.update_layout(title="Comparison (tCO₂e / year)", height=320,
                                   margin=dict(t=40,b=20,l=0,r=0), yaxis_title="tCO₂e / year",
                                   paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                   yaxis=dict(gridcolor="#F0F0F0"))
            st.plotly_chart(fig_bar, use_container_width=True)

        st.divider()

        # Row 3 — AI analysis
        st.markdown('<p class="section-header">AI-powered analysis</p>', unsafe_allow_html=True)
        ai_left, ai_right = st.columns([1.2, 1])
        with ai_left:
            st.markdown(f"**Summary:** {analysis['summary']}")
            st.markdown(f"**Key insight:** {analysis['breakdown_insight']}")
            st.markdown(f"**Real-world equivalent:** {analysis['comparison']['equivalent']}")
            st.markdown(f"**SDG 13 link:** {analysis['sdg_link']}")
        with ai_right:
            cmp = analysis['comparison']
            st.markdown("**How you compare**")
            st.markdown(f"- vs India average: **{cmp['vs_india_avg']}**")
            st.markdown(f"- vs Global average: **{cmp['vs_global_avg']}**")
            st.markdown(f"- Trees to offset: **{cmp['trees_needed']} trees**")

        st.divider()

        # Row 4 — reduction tips
        st.markdown('<p class="section-header">Your personalised reduction plan</p>', unsafe_allow_html=True)
        total_saving = sum(t['saving_kg_year'] for t in analysis['tips'])
        st.caption(f"Following all 5 tips could save you approximately **{total_saving} kg CO₂e/year** — "
                   f"that's {total_saving/1000:.1f} tonnes, or {int(total_saving/21)} trees' worth of absorption.")
        for tip in analysis['tips']:
            st.markdown(
                f'<div class="tip-card"><strong>{tip["title"]}</strong> — saves ~{tip["saving_kg_year"]} kg CO₂e/year<br>'
                f'<span style="color:#374151">{tip["detail"]}</span></div>',
                unsafe_allow_html=True
            )

        st.divider()

        # Row 5 — SDG alignment
        st.markdown('<p class="section-header">SDG alignment</p>', unsafe_allow_html=True)
        sdg_cols = st.columns(4)
        all_sdgs = [SDG_INFO['primary']] + SDG_INFO['secondary']
        for col, sdg in zip(sdg_cols, all_sdgs):
            with col:
                is_primary = 'target' in sdg
                bg = "#E1F5EE" if is_primary else "#EAF3DE"
                border = "#1D9E75" if is_primary else "#639922"
                label = "Primary SDG" if is_primary else "Secondary SDG"
                target_html = (f'<div style="font-size:11px;color:#5F5E5A;margin-top:4px">{sdg["target"]}</div>'
                                if is_primary else "")
                st.markdown(
                    f'<div style="background:{bg};border-left:3px solid {border};border-radius:0 8px 8px 0;padding:10px 14px;">'
                    f'<div style="font-size:11px;color:#5F5E5A;font-weight:600;margin-bottom:4px">{label}</div>'
                    f'<div style="font-size:16px;font-weight:700;color:#0F6E56">SDG {sdg["number"]}</div>'
                    f'<div style="font-size:13px;color:#27500A;font-weight:600">{sdg["name"]}</div>'
                    f'{target_html}</div>', unsafe_allow_html=True
                )

        st.divider()

        with st.expander("Responsible AI considerations"):
            st.markdown("""
**Fairness:** Emission factors are calibrated for India (CEA 2022, IPCC AR6).
Results may be less accurate for rural contexts or regions using biogas extensively.

**Transparency:** All emission factors are shown in `constants.py`.
The LLM is used only for interpretation and tip generation — the core CO₂ calculation is deterministic Python code.

**Privacy:** Your history is saved only to a local CSV file on this machine — nothing is sent to a server
unless you choose the watsonx.ai or Hugging Face backend, in which case your lifestyle inputs are sent to that provider.

**Limitations:** This tool provides estimates, not certified measurements.
For accurate carbon accounting, consult GRIHA or BEE certified assessors.

**Practicing what it preaches:** see the *AI's Footprint* tab — this app is transparent about
the energy and water cost of the very AI feature you just used.
            """)

        result_df = pd.DataFrame({
            "Category": ["Transport", "Food", "Energy", "Shopping", "TOTAL"],
            "Daily (kg CO2e)": [round(emissions['transport_co2'],3), round(emissions['food_co2'],3),
                                round(emissions['energy_co2'],3), round(emissions['shopping_co2'],3),
                                round(emissions['total_daily'],3)],
            "Annual (kg CO2e)": [round(emissions['transport_co2']*365), round(emissions['food_co2']*365),
                                 round(emissions['energy_co2']*365), round(emissions['shopping_co2']*365),
                                 round(emissions['total_annual'])]
        })
        st.download_button("Download results as CSV", data=result_df.to_csv(index=False),
                            file_name="carbon_footprint_results.csv", mime="text/csv")


# ════════════════════════════════════════════════════════════════════════════
# TAB 2 — TRACK (the missing loop step: progress over time)
# ════════════════════════════════════════════════════════════════════════════
with tab_progress:
    st.markdown('<p class="section-header">Your progress over time</p>', unsafe_allow_html=True)

    history_df = load_history()

    if len(history_df) == 0:
        st.info(
            "No history yet. Go to **My Footprint**, calculate your footprint, and come back here "
            "next week or next month to see whether your changes are working."
        )
    else:
        trend = get_trend_summary(history_df)

        if trend["has_trend"]:
            c1, c2, c3 = st.columns(3)
            with c1:
                st.metric("Entries logged", trend["num_entries"])
            with c2:
                st.metric("First recorded", trend["first_date"])
            with c3:
                arrow = "↓" if trend["improved"] else "↑"
                color = "normal" if trend["improved"] else "inverse"
                st.metric("Change since first entry", f"{arrow} {abs(trend['change_kg']):.1f} kg/day",
                          delta=f"{trend['change_pct']:+.1f}%", delta_color=color)

            if trend["improved"]:
                st.success(f"You've reduced your daily footprint by {abs(trend['change_kg']):.1f} kg CO₂e "
                           f"since {trend['first_date']}. That's real progress — keep it up.")
            else:
                st.warning(f"Your daily footprint has gone up by {trend['change_kg']:.1f} kg CO₂e "
                           f"since {trend['first_date']}. Check the AI tips on the My Footprint tab for ideas.")

        st.divider()

        # Trend line chart
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Scatter(
            x=history_df["timestamp"], y=history_df["total_daily_kg"],
            mode="lines+markers", name="Daily CO₂ (kg)",
            line=dict(color="#1D9E75", width=2), marker=dict(size=8)
        ))
        fig_trend.update_layout(
            title="Daily footprint over time", height=350,
            xaxis_title="Date", yaxis_title="kg CO₂e / day",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(gridcolor="#F0F0F0")
        )
        st.plotly_chart(fig_trend, use_container_width=True)

        # Category breakdown over time (stacked area)
        st.markdown("#### Where your emissions come from, over time")
        fig_stack = go.Figure()
        for col, name, color in [
            ("transport_kg", "Transport", "#185FA5"),
            ("food_kg",      "Food",      "#1D9E75"),
            ("energy_kg",    "Energy",    "#D85A30"),
            ("shopping_kg",  "Shopping",  "#7F77DD"),
        ]:
            fig_stack.add_trace(go.Scatter(
                x=history_df["timestamp"], y=history_df[col], mode="lines",
                name=name, stackgroup="one", line=dict(width=0.5, color=color)
            ))
        fig_stack.update_layout(
            height=320, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            yaxis_title="kg CO₂e / day", yaxis=dict(gridcolor="#F0F0F0")
        )
        st.plotly_chart(fig_stack, use_container_width=True)

        st.divider()
        st.markdown("#### Full history")
        st.dataframe(history_df, use_container_width=True, hide_index=True)

        st.download_button("Download full history as CSV", data=history_df.to_csv(index=False),
                            file_name="my_carbon_history.csv", mime="text/csv")

        st.caption(
            "This is what turns a one-time calculator into a behaviour-change tool — "
            "the 'Track' step in measure → act → track → share. Stored locally in "
            "`footprint_history.csv`, never sent anywhere."
        )


# ════════════════════════════════════════════════════════════════════════════
# TAB 3 — AI'S OWN FOOTPRINT (personal AI usage + general data center context)
# ════════════════════════════════════════════════════════════════════════════
with tab_ai:
    st.markdown('<p class="section-header">The footprint behind the AI helping you</p>', unsafe_allow_html=True)
    st.caption(
        "Responsible AI means being transparent about AI's own cost, not just measuring "
        "everything else. This tab covers your personal AI usage, then the bigger industry picture."
    )

    st.markdown("#### Your daily AI usage")
    u1, u2 = st.columns(2)
    with u1:
        short_q = st.slider("Short AI chat queries per day (ChatGPT, Claude, etc.)", 0, 100, 15)
        long_q  = st.slider("Long/complex queries per day (research, coding, agents)", 0, 30, 3)
    with u2:
        images  = st.slider("AI images generated per day", 0, 50, 2)
        classif = st.slider("Background AI calls per day (spam filters, auto-tag, etc.)", 0, 200, 20)

    ai_usage = {
        "short_queries_per_day": short_q,
        "long_queries_per_day":  long_q,
        "images_per_day":        images,
        "classification_calls_per_day": classif,
    }
    ai_result = calculate_ai_footprint(ai_usage)

    st.divider()

    a1, a2, a3 = st.columns(3)
    with a1:
        st.metric("Daily AI energy", f"{ai_result['daily_wh']:.2f} Wh",
                   help="Watt-hours used by your AI queries today")
    with a2:
        st.metric("Daily AI water use", f"{ai_result['daily_water_ml']:.2f} mL",
                   help="Water used for data center cooling")
    with a3:
        st.metric("Annual AI CO₂", f"{ai_result['annual_co2_kg']:.2f} kg CO₂e",
                   help="Converted using India grid carbon intensity")

    st.info(get_equivalent_comparison(ai_result['daily_wh']))

    if images > short_q and images > 0:
        st.warning(
            f"Your {images} daily images are likely your single biggest AI-related cost — "
            "image generation typically uses 8-30x more energy than a text query."
        )

    st.divider()
    st.markdown("#### The bigger picture: AI data centers industry-wide")
    st.caption("These are *not* personal numbers — they show the scale problem behind every individual query.")

    fact_cols = st.columns(2)
    for i, fact in enumerate(DATACENTER_FACTS):
        with fact_cols[i % 2]:
            st.markdown(
                f'<div class="fact-card"><strong style="font-size:20px;color:#993C1D">{fact["stat"]}</strong><br>'
                f'<strong>{fact["label"]}</strong><br>'
                f'<span style="color:#374151;font-size:13px">{fact["detail"]}</span></div>',
                unsafe_allow_html=True
            )

    st.divider()
    st.markdown("#### What actually moves the needle")
    st.markdown(INFRASTRUCTURE_INSIGHT)

    st.caption(
        "Sources: OpenAI/Sam Altman (June 2025 blog), Google Gemini Apps report (2025), "
        "Luccioni et al. — Hugging Face & Carnegie Mellon (2023/2024), Li et al. (2025), "
        "Google 2023 Environmental Report. All figures are estimates with published methodology caveats."
    )
