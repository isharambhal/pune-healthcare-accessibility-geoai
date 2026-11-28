"""Pune Municipal Corporation (PMC) - Dark-Mode Urban GeoAI Intelligence Platform.

MSc Research Project by Isha Rambhal
Visual System: Dark Slate (#0B131E), Deep Teal (#0F4C5C), Aqua (#14B8A6),
               Mint (#34D399), Soft Blue (#38BDF8), Coral (#F97316).
"""

from pathlib import Path
import folium
from folium import plugins
import geopandas as gpd
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from streamlit_folium import st_folium

# -------------------------------------------------------------
# PAGE CONFIG & SHAREABLE QUERY PARAMS
# -------------------------------------------------------------
st.set_page_config(
    page_title="Pune Healthcare GeoAI • Urban Intelligence",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="collapsed",
)

NAV_PAGES = [
    "🏠 Home",
    "🗺️ Interactive Ward Map",
    "🏥 Healthcare Explorer",
    "📊 Accessibility Dashboard",
    "🎮 Explore Pune (Gamified)",
    "🧪 Planning Simulator",
    "📖 Methodology & About",
]

# Read shareable URL params (?page=...&ward=...)
qp_page = st.query_params.get("page", None)
qp_ward = st.query_params.get("ward", None)

if "nav_page" not in st.session_state:
    st.session_state.nav_page = qp_page if qp_page in NAV_PAGES else NAV_PAGES[0]
if "explored_wards" not in st.session_state:
    st.session_state.explored_wards = set()
if "sim_runs" not in st.session_state:
    st.session_state.sim_runs = 0
if "quiz_best_score" not in st.session_state:
    st.session_state.quiz_best_score = 0
if "selected_ward_map" not in st.session_state:
    st.session_state.selected_ward_map = int(qp_ward) if (qp_ward and str(qp_ward).isdigit()) else 25
if "slide_idx" not in st.session_state:
    st.session_state.slide_idx = 0
if "tour_idx" not in st.session_state:
    st.session_state.tour_idx = 0

# -------------------------------------------------------------
# DARK-MODE GLASSMORPHIC DESIGN SYSTEM (NO SIDEBAR)
# -------------------------------------------------------------
st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet">

<style>
    :root {
        --bg-dark: #0B131E;
        --panel-dark: rgba(17, 30, 46, 0.78);
        --teal: #14B8A6;
        --deep-teal: #0F4C5C;
        --mint: #34D399;
        --aqua: #38BDF8;
        --coral: #F97316;
        --rose: #FB7185;
        --text-light: #F1F5F9;
        --text-muted: #94A3B8;
    }

    /* Hide Sidebar Completely */
    section[data-testid="stSidebar"],
    [data-testid="collapsedControl"],
    button[kind="headerNoPadding"] {
        display: none !important;
    }

    @keyframes zoomInFade {
        from { opacity: 0; transform: scale(0.96) translateY(10px); }
        to { opacity: 1; transform: scale(1) translateY(0); }
    }
    @keyframes badgePop {
        0% { transform: scale(0.94); opacity: 0.5; }
        60% { transform: scale(1.03); }
        100% { transform: scale(1); opacity: 1; }
    }

    .stApp {
        background-color: var(--bg-dark);
        background-image:
            radial-gradient(at 10% 5%, rgba(20, 184, 166, 0.16) 0px, transparent 45%),
            radial-gradient(at 90% 8%, rgba(56, 189, 248, 0.14) 0px, transparent 45%),
            radial-gradient(at 50% 95%, rgba(249, 115, 22, 0.08) 0px, transparent 50%);
        color: var(--text-light);
        font-family: "Inter", -apple-system, BlinkMacSystemFont, sans-serif;
    }
    h1, h2, h3, .hero-title {
        font-family: "Plus Jakarta Sans", "Inter", sans-serif !important;
        color: #F8FAFC !important;
        letter-spacing: -0.02em;
    }

    /* Sticky Glassmorphic Top Navbar */
    .glass-nav-wrap {
        position: sticky;
        top: 0.4rem;
        z-index: 999;
        background: rgba(15, 23, 42, 0.78);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid rgba(56, 189, 248, 0.22);
        border-radius: 16px;
        padding: 8px 14px;
        margin-bottom: 16px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
    }

    /* Hero Card */
    .hero-card {
        position: relative;
        overflow: hidden;
        background: linear-gradient(135deg, #0F4C5C 0%, #115E59 50%, #0E7490 100%);
        border: 1px solid rgba(52, 211, 153, 0.32);
        border-radius: 22px;
        padding: 30px 34px;
        margin-bottom: 18px;
        box-shadow: 0 18px 42px rgba(0, 0, 0, 0.38);
        animation: zoomInFade 0.55s ease-out both;
    }
    .hero-card::after {
        content: "18.5204° N • 73.8567° E • PUNE GEOAI ENGINE";
        position: absolute;
        right: 24px;
        bottom: 14px;
        font-size: 0.70rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        color: rgba(167, 243, 208, 0.65);
    }
    .hero-pill {
        display: inline-block;
        background: rgba(20, 184, 166, 0.25);
        border: 1px solid rgba(52, 211, 153, 0.55);
        color: #A7F3D0;
        font-size: 0.76rem;
        font-weight: 700;
        padding: 4px 12px;
        border-radius: 999px;
        margin-bottom: 10px;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .hero-title { font-size: 2.05rem; font-weight: 800; line-height: 1.2; margin-bottom: 8px; }
    .hero-subtitle { color: #E0F2FE; font-size: 1.02rem; line-height: 1.55; margin-bottom: 0; }

    /* Slideshow Card */
    .slide-card {
        background: rgba(17, 30, 46, 0.85);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(56, 189, 248, 0.28);
        border-left: 5px solid var(--teal);
        border-radius: 18px;
        padding: 22px 26px;
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.32);
        animation: zoomInFade 0.45s ease-out both;
    }

    /* Metric Cards */
    div[data-testid="stMetric"] {
        background: var(--panel-dark);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-top: 4px solid var(--teal);
        border-radius: 16px;
        padding: 14px 16px;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25);
        transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
        animation: zoomInFade 0.45s ease-out both;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-3px) scale(1.01);
        border-color: rgba(52, 211, 153, 0.5);
        box-shadow: 0 12px 28px rgba(20, 184, 166, 0.20);
    }
    div[data-testid="stMetric"] label { color: var(--text-muted) !important; font-weight: 600; font-size: 0.82rem; }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] { color: #F8FAFC !important; font-weight: 800; font-size: 1.5rem; }

    .floating-panel {
        background: rgba(17, 30, 46, 0.86);
        backdrop-filter: blur(14px);
        border: 1px solid rgba(20, 184, 166, 0.35);
        border-radius: 18px;
        padding: 18px 20px;
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35);
        animation: zoomInFade 0.4s ease-out both;
    }
    .empty-state {
        background: rgba(17, 30, 46, 0.78);
        border: 1px dashed #38BDF8;
        border-radius: 18px;
        padding: 32px 24px;
        text-align: center;
        margin: 16px 0;
    }
    .badge-unlocked {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.22) 0%, rgba(56, 189, 248, 0.22) 100%);
        border: 1px solid #34D399;
        border-radius: 16px;
        padding: 14px 16px;
        margin-bottom: 10px;
        animation: badgePop 0.45s ease-out both;
    }
    .badge-locked {
        background: rgba(30, 41, 59, 0.55);
        border: 1px dashed #475569;
        border-radius: 16px;
        padding: 14px 16px;
        margin-bottom: 10px;
        opacity: 0.7;
    }

    .stButton>button {
        background: linear-gradient(90deg, #0F4C5C 0%, #14B8A6 100%);
        color: #FFFFFF;
        border-radius: 12px;
        border: 1px solid rgba(52, 211, 153, 0.35);
        padding: 8px 16px;
        font-weight: 600;
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 20px rgba(20, 184, 166, 0.30);
        color: #FFFFFF;
    }

    iframe {
        width: 100% !important;
        border-radius: 18px;
        border: 1px solid rgba(56, 189, 248, 0.25);
        box-shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
    }

    @media (max-width: 768px) {
        .hero-card { padding: 20px 18px; }
        .hero-title { font-size: 1.4rem; }
        .hero-subtitle { font-size: 0.9rem; }
        div[data-testid="stMetric"] { padding: 10px 12px; }
        div[data-testid="stMetric"] div[data-testid="stMetricValue"] { font-size: 1.25rem; }
    }
    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: 0.01ms !important;
        }
    }
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------------------
# DATA LOADING
# -------------------------------------------------------------
PROJECT_DIR = Path(__file__).resolve().parent
ACC_DIR = PROJECT_DIR / "data/processed/accessibility"


@st.cache_data(show_spinner="Loading Pune GeoAI layers...")
def load_data():
    """Load precomputed HAI, E2SFCA, 100m multimodal, MCLP, routes, and facility layers."""
    wards_gdf = gpd.read_file(ACC_DIR / "ward_healthcare_accessibility_index.gpkg")
    table_df = pd.read_csv(ACC_DIR / "ward_healthcare_accessibility_index.csv")
    routes_gdf = gpd.read_file(PROJECT_DIR / "data/processed/routing/ward_nearest_facility_routes.gpkg")
    fac_gdf = gpd.read_file(PROJECT_DIR / "data/processed/healthcare/healthcare_inventory_clean.gpkg")
    fac_primary = fac_gdf[fac_gdf["is_primary_facility"]].copy()

    r_csv = PROJECT_DIR / "data/processed/routing/ward_healthcare_accessibility_distances.csv"
    if r_csv.exists() and "nearest_hospital_name" not in table_df.columns:
        r_df = pd.read_csv(r_csv)
        cols = [c for c in ["ward_id", "nearest_hospital_name", "nearest_clinic_name"] if c in r_df.columns]
        table_df = table_df.merge(r_df[cols], on="ward_id", how="left")

    e2_csv = ACC_DIR / "ward_2sfca_accessibility.csv"
    if e2_csv.exists():
        e2_df = pd.read_csv(e2_csv)[["ward_id", "e2sfca_all_per_10k", "e2sfca_hosp_per_10k", "e2sfca_score_100", "e2sfca_rank"]]
        table_df = table_df.merge(e2_df, on="ward_id", how="left")
        wards_gdf = wards_gdf.merge(e2_df, on="ward_id", how="left")

    mm_csv = ACC_DIR / "ward_multimodal_population_accessibility.csv"
    if mm_csv.exists():
        mm_df = pd.read_csv(mm_csv)
        table_df = table_df.merge(mm_df, on="ward_id", how="left")
        wards_gdf = wards_gdf.merge(
            mm_df[["ward_id", "pct_pop_within_15m_walk_hosp", "pct_pop_within_15m_walk_prim", "pop_beyond_15m_walk_prim"]],
            on="ward_id",
            how="left",
        )

    thresh_csv = ACC_DIR / "city_multimodal_thresholds.csv"
    opt_csv = ACC_DIR / "optimal_facility_locations.csv"
    grid500_csv = ACC_DIR / "underserved_grid_500m.csv"

    thresh_df = pd.read_csv(thresh_csv) if thresh_csv.exists() else pd.DataFrame()
    opt_df = pd.read_csv(opt_csv) if opt_csv.exists() else pd.DataFrame()
    grid500_df = pd.read_csv(grid500_csv) if grid500_csv.exists() else pd.DataFrame()

    return wards_gdf, table_df, routes_gdf, fac_primary, thresh_df, opt_df, grid500_df


wards_gdf, table_df, routes_gdf, fac_primary, thresh_df, opt_df, grid500_df = load_data()

HOTSPOT_WARDS = set(table_df[table_df["spatial_cluster"].str.contains("Hotspot", na=False)]["ward_id"].astype(int))
HIGH_PRIORITY_WARDS = set(table_df[table_df["priority_tier"] == "High Priority"]["ward_id"].astype(int))

badges_status = [
    ("🏙️ Core Investigator", "Inspect a central Hotspot ward", bool(st.session_state.explored_wards & HOTSPOT_WARDS)),
    ("🌄 Equity Champion", "Inspect a High-Priority outer ward", bool(st.session_state.explored_wards & HIGH_PRIORITY_WARDS)),
    ("🧭 City Explorer", "Explore 5 or more PMC wards", len(st.session_state.explored_wards) >= 5),
    ("🧪 Urban Planner", "Run a What-If planning scenario", st.session_state.sim_runs >= 1),
    ("🎓 GeoAI Scholar", "Score 4/5 or higher on the GeoAI Quiz", st.session_state.quiz_best_score >= 4),
]

# -------------------------------------------------------------
# FLOATING STICKY TOP NAVBAR + FLOATING GEOAI ASSISTANT
# -------------------------------------------------------------
st.markdown('<div class="glass-nav-wrap">', unsafe_allow_html=True)
nav_cols = st.columns([1, 1, 1, 1, 1, 1, 1, 1.0, 1.15])
SHORT_LABELS = ["🏠 Home", "🗺️ Big Map", "🏥 Explorer", "📊 Dashboard", "🎮 Gamified", "🧪 Simulator", "📖 About"]
for idx, (col, full_name, short_lbl) in enumerate(zip(nav_cols[:-2], NAV_PAGES, SHORT_LABELS)):
    with col:
        btn_type = "primary" if st.session_state.nav_page == full_name else "secondary"
        if st.button(short_lbl, key=f"top_nav_{idx}", type=btn_type, width="stretch"):
            st.session_state.nav_page = full_name
            st.query_params["page"] = full_name
            st.rerun()

with nav_cols[-2]:
    with st.popover("⌘K Jump", width="stretch"):
        jump_ward = st.selectbox("Jump to Ward on Map", options=sorted(table_df["ward_id"].unique()), format_func=lambda x: f"Ward {x}", key="cmd_k_ward")
        if st.button("Go to Ward →", key="cmd_k_go"):
            st.session_state.selected_ward_map = int(jump_ward)
            st.session_state.nav_page = "🗺️ Interactive Ward Map"
            st.query_params["page"] = "🗺️ Interactive Ward Map"
            st.query_params["ward"] = str(jump_ward)
            st.rerun()

with nav_cols[-1]:
    with st.popover("🤖 GeoAI Assistant", width="stretch"):
        st.markdown("**Ask Pune GeoAI** *(grounded in verified results)*")
        q_text = st.text_input("Ask about a ward or metric (e.g. `Ward 40`, `walking`, `MCLP`, `Moran`):", key="geoai_q")
        if q_text:
            ql = q_text.lower()
            if "ward" in ql:
                digits = [int(s) for s in ql.split() if s.isdigit()]
                if digits and digits[0] in table_df["ward_id"].values:
                    wr = table_df[table_df["ward_id"] == digits[0]].iloc[0]
                    st.success(
                        f"**Ward {digits[0]}:** HAI `{wr['HAI_score_100']:.1f}` (Rank #{int(wr['HAI_rank'])}), "
                        f"E2SFCA `{wr.get('e2sfca_score_100', 0):.1f}`, Priority `{wr['priority_tier']}`, "
                        f"Nearest Hospital `{wr['nearest_hospital_dist_km']:.2f} km` ({wr.get('nearest_hospital_name', 'N/A')})."
                    )
                else:
                    st.info("Specify a ward number from `1` to `41` (e.g., `Ward 40`).")
            elif "walk" in ql or "gap" in ql or "multimodal" in ql:
                st.info("**100m Multimodal Result:** 100% of residents are within a 15-min drive of a hospital, but **30.82% (945,861)** live beyond a 15-min walk to a hospital and **21.87% (671,351)** beyond a 15-min walk to any primary care.")
            elif "mclp" in ql or "opt" in ql or "site" in ql:
                st.info("**MCLP Optimisation:** Top 10 optimal sites (led by Wards 41, 14, 40, 33) bring **+132,511 underserved residents (19.75%)** within a 15-min walk.")
            elif "moran" in ql or "cluster" in ql or "hotspot" in ql:
                st.info("**Spatial Statistics:** Global Moran's I = **0.4661** (p = 0.0010), revealing **7 central Hotspots** and **12 peripheral Coldspots**.")
            else:
                st.info("Try asking about `Ward 40`, `walking gap`, `MCLP`, or `Moran's I`.")
st.markdown('</div>', unsafe_allow_html=True)
selected_nav = st.session_state.nav_page


def render_animated_kpis():
    """Render dark-mode count-up KPI cards with reduced-motion fallback."""
    html = """
    <style>
      body { margin: 0; background: transparent; font-family: Inter, sans-serif; }
      .kpi-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; }
      .kpi-box {
        background: rgba(17, 30, 46, 0.85); border: 1px solid rgba(56, 189, 248, 0.25);
        border-top: 4px solid #14B8A6; border-radius: 16px; padding: 14px 16px;
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.3);
      }
      .kpi-box.coral { border-top-color: #F97316; }
      .kpi-box.mint { border-top-color: #34D399; }
      .kpi-lbl { font-size: 12px; font-weight: 600; color: #94A3B8; margin-bottom: 4px; }
      .kpi-val { font-size: 24px; font-weight: 800; color: #F8FAFC; }
      .kpi-box.coral .kpi-val { color: #FB923C; }
      .kpi-sub { font-size: 11px; color: #CBD5E1; margin-top: 2px; }
      @media (max-width: 768px) {
        .kpi-grid { grid-template-columns: repeat(2, 1fr); }
        .kpi-val { font-size: 20px; }
      }
    </style>
    <div class="kpi-grid">
      <div class="kpi-box"><div class="kpi-lbl">Electoral Wards</div><div class="kpi-val" data-target="41">41</div><div class="kpi-sub">PMC 2025 Boundary</div></div>
      <div class="kpi-box mint"><div class="kpi-lbl">100m Grid Population</div><div class="kpi-val" data-target="3.07" data-decimals="2" data-suffix="M">3.07M</div><div class="kpi-sub">50,390 WorldPop Cells</div></div>
      <div class="kpi-box"><div class="kpi-lbl">Primary Facilities</div><div class="kpi-val" data-target="1221" data-comma="1">1,221</div><div class="kpi-sub">Deduplicated OSM</div></div>
      <div class="kpi-box coral"><div class="kpi-lbl">15-Min Walk Gap</div><div class="kpi-val" data-target="30.8" data-decimals="1" data-suffix="%">30.8%</div><div class="kpi-sub">945,861 beyond hospital</div></div>
      <div class="kpi-box mint"><div class="kpi-lbl">MCLP Recovery (10 Sites)</div><div class="kpi-val" data-target="132511" data-comma="1" data-prefix="+">+132,511</div><div class="kpi-sub">Residents within 15m walk</div></div>
    </div>
    <script>
      const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (!reduceMotion) {
        document.querySelectorAll('.kpi-val').forEach(el => {
          const target = parseFloat(el.dataset.target);
          const dec = parseInt(el.dataset.decimals || '0');
          const prefix = el.dataset.prefix || '';
          const suffix = el.dataset.suffix || '';
          const useComma = el.dataset.comma === '1';
          const dur = 850;
          const start = performance.now();
          function step(now) {
            const p = Math.min((now - start) / dur, 1);
            const eased = 1 - Math.pow(1 - p, 3);
            const cur = target * eased;
            let txt = dec > 0 ? cur.toFixed(dec) : Math.round(cur).toString();
            if (useComma) txt = Number(txt).toLocaleString('en-US');
            el.textContent = prefix + txt + suffix;
            if (p < 1) requestAnimationFrame(step);
          }
          requestAnimationFrame(step);
        });
      }
    </script>
    """
    components.html(html, height=130)


# =============================================================
# 1. HOME (HERO + SLIDESHOW + BIG PREVIEW MAP)
# =============================================================
if selected_nav == "🏠 Home":
    st.markdown("""
    <div class="hero-card">
        <div class="hero-pill">Urban Healthcare Intelligence • Pune Municipal Corporation</div>
        <div class="hero-title">Mapping Every Resident's Path to Care Across Pune</div>
        <div class="hero-subtitle">
            Combining <b>50,390 WorldPop 100 m population cells</b>, <b>41,350 road network nodes</b>,
            <b>E2SFCA catchment modeling</b>, and <b>MCLP location optimisation</b> to uncover spatial healthcare equity.
        </div>
    </div>
    """, unsafe_allow_html=True)

    render_animated_kpis()

    q1, q2, q3, _ = st.columns([1.2, 1.1, 1.1, 1.0])
    with q1:
        if st.button("🗺️ Open Full Interactive Map →", type="primary"):
            st.session_state.nav_page = "🗺️ Interactive Ward Map"
            st.rerun()
    with q2:
        if st.button("🧪 Launch Planning Simulator"):
            st.session_state.nav_page = "🧪 Planning Simulator"
            st.rerun()
    with q3:
        if st.button("🎮 Take GeoAI Quiz"):
            st.session_state.nav_page = "🎮 Explore Pune (Gamified)"
            st.rerun()

    st.write("")

    # Interactive Insights Slideshow
    SLIDES = [
        ("🚗 vs. 🚶 Multimodal Reality", "100% of Pune residents live within a 15-minute drive of a hospital, yet 30.82% (945,861 people) live beyond a 15-minute walk."),
        ("🔬 Spatial Clustering (Moran's I = 0.4661)", "Statistically significant clustering (p = 0.0010): 7 central core Hotspots enjoy dense healthcare, while 12 outer-ring wards form Coldspots."),
        ("🏥 Cross-Boundary Catchments (E2SFCA)", "Enhanced 2SFCA (r = 0.7141 vs. HAI) reveals how central wards like Ward 7 benefit from adjacent facilities within a 30-min drive."),
        ("🎯 MCLP Location Optimisation", "Building just 10 optimal primary care hubs (led by Wards 41, 14, 40, 33) restores 15-minute pedestrian access to +132,511 residents."),
    ]
    s_prev, s_body, s_next = st.columns([0.5, 5.0, 0.5])
    with s_prev:
        if st.button("◀", key="slide_prev"):
            st.session_state.slide_idx = (st.session_state.slide_idx - 1) % len(SLIDES)
    with s_body:
        s_title, s_desc = SLIDES[st.session_state.slide_idx]
        st.markdown(
            f'<div class="slide-card"><small style="color:#38BDF8;font-weight:700;">GEOAI INSIGHT SLIDE {st.session_state.slide_idx + 1} / {len(SLIDES)}</small>'
            f'<h4 style="margin:4px 0 6px 0;color:#F8FAFC;">{s_title}</h4>'
            f'<p style="margin:0;color:#CBD5E1;">{s_desc}</p></div>',
            unsafe_allow_html=True,
        )
    with s_next:
        if st.button("▶", key="slide_next"):
            st.session_state.slide_idx = (st.session_state.slide_idx + 1) % len(SLIDES)

    st.write("")
    st.subheader("📍 Live Pune Accessibility Map (HAI 0–100)")
    m_home = folium.Map(location=[18.5204, 73.8567], zoom_start=12, tiles="OpenStreetMap")
    folium.GeoJson(
        wards_gdf,
        name="HAI Score",
        style_function=lambda f: {
            "fillColor": "#14B8A6" if f["properties"]["HAI_score_100"] >= 75 else "#34D399" if f["properties"]["HAI_score_100"] >= 55 else "#38BDF8" if f["properties"]["HAI_score_100"] >= 35 else "#F97316",
            "color": "#0B131E",
            "weight": 1.3,
            "fillOpacity": 0.78,
        },
        highlight_function=lambda x: {"weight": 3.5, "color": "#FFFFFF", "fillOpacity": 0.92},
        tooltip=folium.GeoJsonTooltip(
            fields=["ward_id", "HAI_score_100", "priority_tier", "pct_pop_within_15m_walk_prim"],
            aliases=["Ward:", "HAI Score:", "Priority:", "15m Walk Primary (%):"],
        ),
    ).add_to(m_home)

    if not opt_df.empty:
        top1 = opt_df.iloc[0]
        folium.Marker(
            location=[top1["lat"], top1["lon"]],
            icon=folium.DivIcon(html="""
                <div style="position:relative;width:20px;height:20px;">
                  <div style="position:absolute;width:20px;height:20px;border-radius:50%;background:#F97316;opacity:0.5;animation:pulse 1.8s infinite;"></div>
                  <div style="position:absolute;top:5px;left:5px;width:10px;height:10px;border-radius:50%;background:#FB923C;border:2px solid #fff;"></div>
                </div>
                <style>@keyframes pulse{0%{transform:scale(1);opacity:.65}70%{transform:scale(2.4);opacity:0}100%{transform:scale(2.4);opacity:0}}</style>
            """),
            tooltip=f"Top MCLP Priority Site #1 (Ward {int(top1['ward_id'])}) • +{top1['newly_covered_pop']:,.0f} residents",
        ).add_to(m_home)

    st_folium(m_home, width="100%", height=540)


# =============================================================
# 2. INTERACTIVE WARD MAP (BIG MAP + GUIDED TOUR + LINKED CHART)
# =============================================================
elif selected_nav == "🗺️ Interactive Ward Map":
    st.header("🗺️ Interactive Pune Ward Explorer & Guided Tour")

    # Guided Tour Bar + Quick Actions
    TOUR_STOPS = [
        (25, "Stop 1: Ward 25 (Core Hub) — Rank #1 HAI (97.7), dense central hospitals."),
        (7, "Stop 2: Ward 7 (Catchment Beneficiary) — Jumps to Rank #2 in E2SFCA via adjacent wards."),
        (40, "Stop 3: Ward 40 (Highest Priority) — Outer-ring coldspot with 3.44 km hospital distance."),
        (41, "Stop 4: Ward 41 (MCLP #1 Site) — Top candidate for a new clinic (+17,358 residents covered)."),
    ]
    t1, t2, t3, t4 = st.columns([1.1, 1.1, 1.1, 2.7])
    with t1:
        if st.button("🧭 Next Tour Stop"):
            st.session_state.tour_idx = (st.session_state.tour_idx + 1) % len(TOUR_STOPS)
            st.session_state.selected_ward_map = TOUR_STOPS[st.session_state.tour_idx][0]
    with t2:
        if st.button("🌟 Top Hub (W25)"):
            st.session_state.selected_ward_map = 25
    with t3:
        if st.button("⚠️ Priority (W40)"):
            st.session_state.selected_ward_map = 40
    with t4:
        st.info(TOUR_STOPS[st.session_state.tour_idx][1])

    # Compact Filter Strip Above Big Map
    f1, f2, f3, f4, f5 = st.columns([1.4, 1.3, 0.9, 0.9, 1.0])
    with f1:
        map_theme = st.selectbox(
            "Map Layer",
            [
                "Composite Accessibility (HAI 0-100)",
                "Enhanced 2SFCA (E2SFCA 0-100)",
                "15-Min Walk Primary Care (%)",
                "Population Density (/km²)",
                "Getis-Ord Gi* Hotspots",
                "Planning Priority Tiers",
            ],
        )
    with f2:
        fac_cats = st.multiselect("Facility Markers", options=sorted(fac_primary["facility_category"].dropna().unique()), default=[])
    with f3:
        show_routes = st.checkbox("Hospital Routes", value=False)
    with f4:
        show_underserved = st.checkbox("500m Grid", value=False)
    with f5:
        compare_dual = st.checkbox("Dual-Map Swipe", value=False, help="Side-by-side synced HAI vs. E2SFCA comparison")

    # Zoom to selected ward centroid!
    active_wid = st.session_state.selected_ward_map
    sel_geom = wards_gdf[wards_gdf["ward_id"] == active_wid].iloc[0].geometry
    c_pt = sel_geom.centroid

    m = folium.Map(location=[c_pt.y, c_pt.x], zoom_start=12, tiles="OpenStreetMap")

    if map_theme == "Composite Accessibility (HAI 0-100)":
        def style_fn(f):
            s = f["properties"]["HAI_score_100"]
            c = "#14B8A6" if s >= 75 else "#34D399" if s >= 55 else "#38BDF8" if s >= 35 else "#F97316"
            return {"fillColor": c, "color": "#0B131E", "weight": 1.3, "fillOpacity": 0.74}
    elif map_theme == "Enhanced 2SFCA (E2SFCA 0-100)":
        def style_fn(f):
            s = f["properties"].get("e2sfca_score_100", 0.0) or 0.0
            c = "#14B8A6" if s >= 75 else "#34D399" if s >= 55 else "#38BDF8" if s >= 35 else "#F97316"
            return {"fillColor": c, "color": "#0B131E", "weight": 1.3, "fillOpacity": 0.74}
    elif map_theme == "15-Min Walk Primary Care (%)":
        def style_fn(f):
            s = f["properties"].get("pct_pop_within_15m_walk_prim", 0.0) or 0.0
            c = "#14B8A6" if s >= 90 else "#38BDF8" if s >= 70 else "#F59E0B" if s >= 50 else "#FB7185"
            return {"fillColor": c, "color": "#0B131E", "weight": 1.3, "fillOpacity": 0.74}
    elif map_theme == "Population Density (/km²)":
        def style_fn(f):
            d = f["properties"]["density_per_km2"]
            c = "#14B8A6" if d >= 25000 else "#0284C7" if d >= 15000 else "#6B9080" if d >= 7000 else "#1E293B"
            return {"fillColor": c, "color": "#94A3B8", "weight": 1.3, "fillOpacity": 0.76}
    elif map_theme == "Getis-Ord Gi* Hotspots":
        def style_fn(f):
            cl = f["properties"]["spatial_cluster"]
            c = "#34D399" if "Hotspot" in cl else "#FB7185" if "Coldspot" in cl else "#475569"
            return {"fillColor": c, "color": "#0B131E", "weight": 1.3, "fillOpacity": 0.76}
    else:
        def style_fn(f):
            t = f["properties"]["priority_tier"]
            c = "#FB7185" if t == "High Priority" else "#F59E0B" if t == "Medium Priority" else "#34D399"
            return {"fillColor": c, "color": "#0B131E", "weight": 1.3, "fillOpacity": 0.76}

    folium.GeoJson(
        wards_gdf,
        name="PMC Wards",
        style_function=style_fn,
        highlight_function=lambda x: {"weight": 3.5, "color": "#FFFFFF", "fillOpacity": 0.92},
        tooltip=folium.GeoJsonTooltip(
            fields=["ward_id", "HAI_score_100", "e2sfca_score_100", "pct_pop_within_15m_walk_prim", "priority_tier"],
            aliases=["Ward:", "HAI:", "E2SFCA:", "15m Walk (%):", "Priority:"],
        ),
    ).add_to(m)

    # Highlight active ward boundary
    folium.GeoJson(
        sel_geom,
        name="Selected Ward",
        style_function=lambda x: {"fillColor": "transparent", "color": "#FFFFFF", "weight": 3.5},
    ).add_to(m)

    if show_routes:
        folium.GeoJson(routes_gdf[routes_gdf["target_type"] == "hospital"], name="Hospital Routes", style_function=lambda x: {"color": "#F97316", "weight": 2.5, "opacity": 0.85}).add_to(m)

    if show_underserved and not grid500_df.empty:
        for _, g in grid500_df.head(200).iterrows():
            folium.CircleMarker(location=[g["lat"], g["lon"]], radius=max(3, min(9, g["underserved_pop"] / 650)), color="#FB7185", fill=True, fill_opacity=0.45, tooltip=f"Ward {int(g['ward_id'])}: {g['underserved_pop']:,.0f} >15m walk").add_to(m)

    if fac_cats:
        sub_fac = fac_primary[fac_primary["facility_category"].isin(fac_cats)]
        cl = plugins.MarkerCluster(name="Facilities").add_to(m)
        for _, r in sub_fac.head(400).iterrows():
            folium.CircleMarker(location=[r["representative_lat"], r["representative_lon"]], radius=4, color="#F97316" if r["facility_category"] == "hospital" else "#14B8A6", fill=True, fill_opacity=0.85, tooltip=f"{r['display_name']} ({r['facility_category']})").add_to(cl)

    folium.LayerControl().add_to(m)

    if compare_dual:
        st.caption("🔀 **Synced Dual-Map Comparison:** Left = Composite HAI (0–100) • Right = Enhanced 2SFCA (30-min Gaussian Catchment)")
        dm = plugins.DualMap(location=[c_pt.y, c_pt.x], zoom_start=12, tiles="OpenStreetMap")
        folium.GeoJson(
            wards_gdf,
            style_function=lambda f: {
                "fillColor": "#14B8A6" if f["properties"]["HAI_score_100"] >= 75 else "#34D399" if f["properties"]["HAI_score_100"] >= 55 else "#38BDF8" if f["properties"]["HAI_score_100"] >= 35 else "#F97316",
                "color": "#0B131E", "weight": 1.2, "fillOpacity": 0.75,
            },
            tooltip=folium.GeoJsonTooltip(fields=["ward_id", "HAI_score_100"], aliases=["Ward:", "HAI:"]),
        ).add_to(dm.m1)
        folium.GeoJson(
            wards_gdf,
            style_function=lambda f: {
                "fillColor": "#14B8A6" if (f["properties"].get("e2sfca_score_100") or 0) >= 75 else "#34D399" if (f["properties"].get("e2sfca_score_100") or 0) >= 55 else "#38BDF8" if (f["properties"].get("e2sfca_score_100") or 0) >= 35 else "#F97316",
                "color": "#0B131E", "weight": 1.2, "fillOpacity": 0.75,
            },
            tooltip=folium.GeoJsonTooltip(fields=["ward_id", "e2sfca_score_100"], aliases=["Ward:", "E2SFCA:"]),
        ).add_to(dm.m2)
        st_folium(dm, width="100%", height=560, key="dual_ward_map")
        map_out = None
    else:
        map_out = st_folium(m, width="100%", height=640, key="big_ward_map")

    if map_out and map_out.get("last_active_drawing"):
        props = map_out["last_active_drawing"].get("properties", {})
        if "ward_id" in props:
            st.session_state.selected_ward_map = int(props["ward_id"])
            st.query_params["ward"] = str(st.session_state.selected_ward_map)

    active_wid = st.session_state.selected_ward_map
    st.session_state.explored_wards.add(active_wid)
    w_row = table_df[table_df["ward_id"] == active_wid].iloc[0]

    # Floating Info Panel + Map-Linked Chart
    p_col, ch_col = st.columns([1.15, 1])
    with p_col:
        st.markdown(
            f'<div class="floating-panel"><h3 style="margin-top:0;">📌 Ward {active_wid} Intelligence Panel</h3>'
            f'<p style="color:#CBD5E1;margin-bottom:8px;">Priority: <b>{w_row["priority_tier"]}</b> • Cluster: <b>{w_row["spatial_cluster"]}</b></p>'
            f'<p style="color:#CBD5E1;margin:0;">Nearest Hospital: <b>{w_row.get("nearest_hospital_name", "N/A")}</b> ({w_row["nearest_hospital_dist_km"]:.2f} km / {w_row["nearest_hospital_time_min"]:.1f} min drive)</p></div>',
            unsafe_allow_html=True,
        )
        m1, m2, m3 = st.columns(3)
        m1.metric("HAI Score", f"{w_row['HAI_score_100']:.1f}", f"Rank #{int(w_row['HAI_rank'])}")
        m2.metric("E2SFCA Score", f"{w_row.get('e2sfca_score_100', 0):.1f}", f"Rank #{int(w_row.get('e2sfca_rank', 0))}")
        m3.metric("15m Walk (Prim)", f"{w_row.get('pct_pop_within_15m_walk_prim', 0):.1f}%", f"{w_row.get('pop_beyond_15m_walk_prim', 0):,.0f} beyond")

        ward_report_md = (
            f"# PMC Ward {active_wid} — Healthcare Accessibility Report\n"
            f"- **Priority Tier:** {w_row['priority_tier']}\n"
            f"- **Spatial Cluster (Gi*):** {w_row['spatial_cluster']}\n"
            f"- **Composite HAI Score:** {w_row['HAI_score_100']:.2f} / 100 (Rank #{int(w_row['HAI_rank'])})\n"
            f"- **E2SFCA Score:** {w_row.get('e2sfca_score_100', 0):.2f} / 100 (Rank #{int(w_row.get('e2sfca_rank', 0))})\n"
            f"- **Population (WorldPop 2025):** {w_row['pop_area_weighted']:,.0f}\n"
            f"- **15-Min Walk Primary Coverage:** {w_row.get('pct_pop_within_15m_walk_prim', 0):.1f}%\n"
            f"- **Nearest Hospital:** {w_row.get('nearest_hospital_name', 'N/A')} ({w_row['nearest_hospital_dist_km']:.2f} km)\n"
        )
        st.download_button(f"📥 Download Ward {active_wid} Report (.md)", data=ward_report_md.encode("utf-8"), file_name=f"pmc_ward_{active_wid}_report.md", mime="text/markdown")

    with ch_col:
        fig_linked = go.Figure(data=[
            go.Bar(
                x=["HAI Score", "E2SFCA Score", "15m Walk %"],
                y=[w_row["HAI_score_100"], w_row.get("e2sfca_score_100", 0), w_row.get("pct_pop_within_15m_walk_prim", 0)],
                marker_color=["#14B8A6", "#38BDF8", "#34D399"],
            )
        ])
        fig_linked.update_layout(title=f"Ward {active_wid} Accessibility Profile", height=260, margin=dict(t=35, b=20), template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_linked, width="stretch")


# =============================================================
# 3. HEALTHCARE EXPLORER
# =============================================================
elif selected_nav == "🏥 Healthcare Explorer":
    st.header("🏥 Pune Healthcare Facilities Explorer")
    f1, f2, f3 = st.columns(3)
    with f1:
        cat_filter = st.multiselect("Facility Categories", options=sorted(fac_primary["facility_category"].dropna().unique()), default=["hospital", "clinic"])
    with f2:
        ward_filter = st.selectbox("Filter by Ward", options=["All Wards"] + sorted(fac_primary["ward_id"].dropna().unique().astype(int).tolist()))
    with f3:
        search_q = st.text_input("Search Facility Name", placeholder="e.g. Sassoon, Sahyadri, Clinic...")

    filtered = fac_primary.copy()
    if cat_filter:
        filtered = filtered[filtered["facility_category"].isin(cat_filter)]
    if ward_filter != "All Wards":
        filtered = filtered[filtered["ward_id"] == ward_filter]
    if search_q:
        filtered = filtered[filtered["display_name"].str.contains(search_q, case=False, na=False)]

    if filtered.empty:
        st.markdown('<div class="empty-state"><h3>🔍 No matching facilities found</h3><p>Clear your search query or select more categories.</p></div>', unsafe_allow_html=True)
    else:
        st.caption(f"Showing **{len(filtered):,}** verified facilities.")
        m_dir = folium.Map(location=[18.5204, 73.8567], zoom_start=12, tiles="OpenStreetMap")
        cl = plugins.MarkerCluster().add_to(m_dir)
        for _, r in filtered.head(450).iterrows():
            folium.CircleMarker(location=[r["representative_lat"], r["representative_lon"]], radius=4.5, color="#F97316" if r["facility_category"] == "hospital" else "#14B8A6", fill=True, fill_opacity=0.85, tooltip=f"<b>{r['display_name']}</b><br>{r['facility_category']}").add_to(cl)
        st_folium(m_dir, width="100%", height=500)

        cols_show = ["display_name", "facility_category", "ward_id", "representative_lat", "representative_lon", "source_key"]
        st.dataframe(filtered[cols_show], height=320, width="stretch")
        st.download_button("📥 Download Filtered Facilities (CSV)", data=filtered[cols_show].to_csv(index=False).encode("utf-8"), file_name="pune_healthcare_filtered.csv", mime="text/csv")

    with st.expander("📍 Near Me: Find 5 Closest Facilities to Any Ward Center"):
        nm_ward = st.selectbox("Select Your Ward", options=sorted(table_df["ward_id"].unique()), format_func=lambda x: f"Ward {x}", key="near_me_ward")
        nm_geom = wards_gdf[wards_gdf["ward_id"] == nm_ward].iloc[0].geometry.centroid
        d_lat = np.radians(fac_primary["representative_lat"].values - nm_geom.y)
        d_lon = np.radians(fac_primary["representative_lon"].values - nm_geom.x)
        a = np.sin(d_lat / 2) ** 2 + np.cos(np.radians(nm_geom.y)) * np.cos(np.radians(fac_primary["representative_lat"].values)) * np.sin(d_lon / 2) ** 2
        fac_tmp = fac_primary[["display_name", "facility_category", "ward_id"]].copy()
        fac_tmp["approx_dist_km"] = np.round(6371.0 * 2 * np.arcsin(np.sqrt(a)), 2)
        fac_tmp["est_walk_min (4.5 km/h)"] = np.round(fac_tmp["approx_dist_km"] / 4.5 * 60.0, 1)
        st.dataframe(fac_tmp.sort_values("approx_dist_km").head(5), width="stretch")


# =============================================================
# 4. ACCESSIBILITY DASHBOARD
# =============================================================
elif selected_nav == "📊 Accessibility Dashboard":
    st.header("📊 Urban Healthcare Accessibility Dashboard")
    t_mm, t_comp, t_eq, t_und = st.tabs(["🚶 Multimodal (Walk vs Drive)", "⚖️ Ward Comparisons", "🔬 Equity & E2SFCA", "🚨 Underserved & Reports"])

    with t_mm:
        if not thresh_df.empty:
            thresh_df["Series"] = thresh_df["mode"] + " → " + thresh_df["target"]
            fig_cov = px.line(thresh_df, x="threshold_min", y="pct_within", color="Series", markers=True, color_discrete_sequence=["#14B8A6", "#38BDF8", "#F97316", "#FB7185"], title="Population Covered Across 5–30 Minute Thresholds (50,390 WorldPop 100m Cells)")
            fig_cov.update_layout(height=440, template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_cov, width="stretch")

    with t_comp:
        selected_wards = st.multiselect("Compare 2 to 4 Wards", options=sorted(table_df["ward_id"].unique()), default=[25, 40, 12, 41])
        if len(selected_wards) >= 2:
            comp_df = table_df[table_df["ward_id"].isin(selected_wards)].copy()
            comp_df["Ward"] = "Ward " + comp_df["ward_id"].astype(str)
            fig_bar = px.bar(comp_df, x="Ward", y=["HAI_score_100", "e2sfca_score_100", "pct_pop_within_15m_walk_prim"], barmode="group", color_discrete_sequence=["#14B8A6", "#38BDF8", "#34D399"], title="HAI vs. E2SFCA vs. 15-Min Walk Primary Coverage (%)")
            fig_bar.update_layout(height=420, template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_bar, width="stretch")

    with t_eq:
        c_l, c_r = st.columns(2)
        with c_l:
            lor = table_df.sort_values("facilities_per_10k").copy()
            lor["cum_pop"] = lor["pop_area_weighted"].cumsum() / lor["pop_area_weighted"].sum()
            lor["cum_fac"] = lor["count_total_facilities"].cumsum() / lor["count_total_facilities"].sum()
            fig_l = go.Figure()
            fig_l.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Equality", line=dict(dash="dash", color="#64748B")))
            fig_l.add_trace(go.Scatter(x=lor["cum_pop"], y=lor["cum_fac"], mode="lines+markers", name="Pune", line=dict(color="#14B8A6", width=3)))
            fig_l.update_layout(title="Lorenz Inequality Curve", height=400, template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_l, width="stretch")
        with c_r:
            if "e2sfca_score_100" in table_df.columns:
                fig_e2 = px.scatter(table_df, x="HAI_score_100", y="e2sfca_score_100", color="priority_tier", size="pop_area_weighted", hover_name="ward_id", color_discrete_map={"High Priority": "#FB7185", "Medium Priority": "#F59E0B", "Low Priority": "#34D399"}, title=f"HAI vs. E2SFCA (r = {table_df['HAI_score_100'].corr(table_df['e2sfca_score_100']):.4f})")
                fig_e2.update_layout(height=400, template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_e2, width="stretch")

    with t_und:
        p_cols = [c for c in ["ward_id", "priority_tier", "planning_priority_score", "HAI_score_100", "e2sfca_score_100", "pct_pop_within_15m_walk_prim", "pop_beyond_15m_walk_prim"] if c in table_df.columns]
        report_df = table_df[p_cols].sort_values("planning_priority_score", ascending=False)
        st.dataframe(report_df, height=400, width="stretch")
        st.download_button("📥 Download Full 41-Ward Priority Report (CSV)", data=report_df.to_csv(index=False).encode("utf-8"), file_name="pmc_healthcare_priority_report.csv", mime="text/csv")


# =============================================================
# 5. GAMIFIED EXPLORE PUNE
# =============================================================
elif selected_nav == "🎮 Explore Pune (Gamified)":
    st.header("🎮 Explore Pune: Challenges, Badges & GeoAI Quiz")
    st.progress(min(len(st.session_state.explored_wards) / 41.0, 1.0), text=f"Explorer Passport: {len(st.session_state.explored_wards)} / 41 Wards Inspected")

    b_cols = st.columns(len(badges_status))
    for i, (title, desc, unlocked) in enumerate(badges_status):
        with b_cols[i]:
            cls = "badge-unlocked" if unlocked else "badge-locked"
            st.markdown(f'<div class="{cls}"><b>{title}</b><br><small>{desc}</small><br><b>{"✅ Unlocked" if unlocked else "🔒 Locked"}</b></div>', unsafe_allow_html=True)

    st.divider()
    st.subheader("🎓 5-Question GeoAI Challenge")
    q1 = st.radio("1. Which travel mode reveals that 30.8% of Pune residents lack 15-min hospital access?", ["Driving (Free-Flow)", "Walking (4.5 km/h)"])
    q2 = st.radio("2. What does a positive Getis-Ord Gi* Hotspot indicate?", ["Statistically significant clustering of high accessibility", "Random facility distribution"])
    q3 = st.radio("3. Why does Ward 7 jump to Rank #2 in E2SFCA?", ["Cross-boundary catchment sharing with adjacent central wards", "Larger geographic area"])
    q4 = st.radio("4. What does MCLP (Maximal Covering Location Problem) optimise?", ["Maximizing newly covered underserved residents per new facility", "Minimizing hospital name length"])
    q5 = st.radio("5. How many underserved residents do the Top 10 MCLP sites bring within a 15-min walk?", ["132,511 residents (19.75% of underserved)", "5,000 residents"])

    if st.button("✅ Submit Quiz Answers"):
        score = sum([
            q1 == "Walking (4.5 km/h)",
            q2 == "Statistically significant clustering of high accessibility",
            q3 == "Cross-boundary catchment sharing with adjacent central wards",
            q4 == "Maximizing newly covered underserved residents per new facility",
            q5 == "132,511 residents (19.75% of underserved)",
        ])
        st.session_state.quiz_best_score = max(st.session_state.quiz_best_score, score)
        if score >= 4:
            st.balloons()
            st.success(f"🎉 Score: **{score} / 5** — **🎓 GeoAI Scholar** badge unlocked!")
        else:
            st.info(f"Score: **{score} / 5** — check the Accessibility Dashboard hints and try again!")


# =============================================================
# 6. PLANNING SIMULATOR
# =============================================================
elif selected_nav == "🧪 Planning Simulator":
    st.header("🧪 Healthcare Planning & MCLP Optimisation Simulator")
    c_sim, c_opt = st.columns([1.05, 1.35])

    with c_sim:
        st.subheader("Before / After Ward Scenario")
        target_ward = st.selectbox("Target Ward", options=table_df.sort_values("planning_priority_score", ascending=False)["ward_id"].values, format_func=lambda x: f"Ward {x} ({table_df.loc[table_df['ward_id'] == x, 'priority_tier'].values[0]})")
        fac_type = st.radio("Proposed Facility", ["Primary Health Centre / Clinic (Tier 1)", "Community Hospital (Tier 2)"])
        num_fac = st.slider("Facilities to Add", 1, 5, 1)
        if st.button("🚀 Simulate Scenario"):
            st.session_state.sim_runs += 1

        row = table_df[table_df["ward_id"] == target_ward].iloc[0]
        added_w = (1.5 if "Hospital" in fac_type else 1.0) * num_fac
        old_sup = row["supply_per_10k"]
        new_sup = old_sup + (added_w / row["pop_area_weighted"]) * 10000.0
        min_s, max_s = table_df["supply_per_10k"].min(), table_df["supply_per_10k"].max()
        new_hai = 0.5 * (100.0 * (new_sup - min_s) / (max_s - min_s)) + 0.5 * row["proximity_score_100"]
        old_hai = row["HAI_score_100"]

        m1, m2, m3 = st.columns(3)
        m1.metric("Before HAI", f"{old_hai:.2f}")
        m2.metric("After HAI", f"{new_hai:.2f}", f"+{new_hai - old_hai:.2f} pts")
        m3.metric("Supply / 10k", f"{new_sup:.2f}", f"+{new_sup - old_sup:.2f}")

        fig_ba = go.Figure(data=[
            go.Bar(name="Before", x=["HAI Score", "Supply / 10k"], y=[old_hai, old_sup], marker_color="#64748B"),
            go.Bar(name="After", x=["HAI Score", "Supply / 10k"], y=[new_hai, new_sup], marker_color="#14B8A6"),
        ])
        fig_ba.update_layout(barmode="group", height=270, margin=dict(t=20, b=20), template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_ba, width="stretch")

        with st.expander("⚖️ HAI Weight Sensitivity Analysis (Supply vs. Proximity)"):
            w_sup = st.slider("Supply Capacity Weight (w_s)", 0.0, 1.0, 0.5, 0.05, help="Baseline HAI uses 0.50 Supply + 0.50 Proximity.")
            sens_df = table_df[["ward_id", "HAI_score_100", "HAI_rank", "supply_score_100", "proximity_score_100"]].copy()
            sens_df["HAI_custom"] = w_sup * sens_df["supply_score_100"] + (1.0 - w_sup) * sens_df["proximity_score_100"]
            sens_df["custom_rank"] = sens_df["HAI_custom"].rank(ascending=False, method="min").astype(int)
            rho = sens_df["HAI_rank"].corr(sens_df["custom_rank"], method="spearman")
            st.metric("Rank Stability vs. Baseline (Spearman ρ)", f"{rho:.4f}")
            st.dataframe(sens_df[["ward_id", "HAI_rank", "custom_rank", "HAI_score_100", "HAI_custom"]].sort_values("custom_rank").head(10), height=220, width="stretch")

    with c_opt:
        st.subheader("📍 Top 10 MCLP Optimal Sites (15-Min Walk)")
        if not opt_df.empty:
            m_opt = folium.Map(location=[18.5204, 73.8567], zoom_start=12, tiles="OpenStreetMap")
            folium.GeoJson(wards_gdf, style_function=lambda x: {"fillColor": "#1E293B", "color": "#64748B", "weight": 1.2, "fillOpacity": 0.3}).add_to(m_opt)
            for _, s in opt_df.iterrows():
                folium.Marker(
                    location=[s["lat"], s["lon"]],
                    icon=folium.DivIcon(html=f"""
                        <div style="background:#14B8A6;color:#0B131E;border:2px solid #FFFFFF;border-radius:50%;width:26px;height:26px;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:800;box-shadow:0 2px 8px rgba(0,0,0,0.45);">
                          {int(s['site_rank'])}
                        </div>
                    """),
                    tooltip=f"Site #{int(s['site_rank'])} (Ward {int(s['ward_id'])}) • +{s['newly_covered_pop']:,.0f} residents",
                ).add_to(m_opt)
            st_folium(m_opt, width="100%", height=440)
            st.download_button("📥 Download MCLP Optimal Sites (CSV)", data=opt_df.to_csv(index=False).encode("utf-8"), file_name="pmc_mclp_optimal_sites.csv", mime="text/csv")


# =============================================================
# 7. METHODOLOGY & ABOUT
# =============================================================
else:
    st.header("📖 Methodology, Data Sources & About")
    st.markdown("""
    ### 1. Research Overview
    - **Title:** GeoAI-Based Assessment of Urban Healthcare Accessibility and Decision Support System for Pune Municipal Corporation Using GIS and Network Analysis.
    - **Author:** Isha Rambhal (MSc Research Project).
    - **Study Area:** Pune Municipal Corporation (PMC) 2025 Electoral Wards (41 Prabhags, 479.94 km²).

    ### 2. Core Analytical Pipeline
    1. **100 m Population-Weighted Multimodal Network Analysis:** Evaluated `50,390` WorldPop 2025 cells across directed driving (`OSM speeds`) and undirected walking (`4.5 km/h`) graphs (`41,350` nodes, `94,351` edges).
    2. **Composite Healthcare Accessibility Index (HAI):** Combines weighted facility supply per 10,000 residents and Dijkstra shortest-path network proximity.
    3. **Enhanced 2SFCA (E2SFCA):** 30-minute Gaussian road-network catchment ($r = 0.7141, \\rho = 0.7382$ vs. HAI).
    4. **GeoAI Spatial Statistics:** Global Moran's I (`0.4661`, $p = 0.0010$) and Local Getis-Ord $G_i^*$ (`7` Hotspots, `12` Coldspots).
    5. **Maximal Covering Location Problem (MCLP):** Greedy road-network optimisation identifying 10 optimal sites covering `+132,511` underserved residents.

    ### 3. Data Attribution
    - **Boundaries:** OpenCity PMC 2025 Electoral Wards.
    - **Population:** WorldPop India 2025 (100 m gridded population).
    - **Road Network & Facilities:** © OpenStreetMap contributors (ODbL).
    """)

st.divider()
st.caption("Pune Healthcare Intelligence • Dark-Mode GeoAI Platform")
