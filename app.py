"""Pune Municipal Corporation (PMC) - Urban Healthcare Intelligence Platform.

MSc Research Project by Isha Rambhal
Visual System: Deep Teal (#0F4C5C), Mint (#A7F3D0), Sage Green (#6B9080),
               Warm Cream (#FAF8F5), Soft Blue (#E0F2FE), Coral (#F97316).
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
# PAGE CONFIG & SESSION STATE
# -------------------------------------------------------------
st.set_page_config(
    page_title="Pune Healthcare Intelligence • GeoAI DSS",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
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

if "nav_page" not in st.session_state:
    st.session_state.nav_page = NAV_PAGES[0]
if "explored_wards" not in st.session_state:
    st.session_state.explored_wards = set()
if "sim_runs" not in st.session_state:
    st.session_state.sim_runs = 0
if "quiz_best_score" not in st.session_state:
    st.session_state.quiz_best_score = 0
if "selected_ward_map" not in st.session_state:
    st.session_state.selected_ward_map = 25

# -------------------------------------------------------------
# URBAN INTELLIGENCE DESIGN SYSTEM & LIGHTWEIGHT ANIMATIONS
# -------------------------------------------------------------
st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet">

<style>
    :root {
        --deep-teal: #0F4C5C;
        --teal-mid: #1B6B7B;
        --mint: #10B981;
        --mint-soft: #D1FAE5;
        --sage: #6B9080;
        --cream: #FAF8F5;
        --soft-blue: #E0F2FE;
        --coral: #F97316;
        --coral-rose: #FB7185;
        --ink: #0F2933;
        --muted: #475569;
    }

    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(14px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @keyframes badgePop {
        0% { transform: scale(0.95); opacity: 0.5; }
        60% { transform: scale(1.03); }
        100% { transform: scale(1); opacity: 1; }
    }

    .stApp {
        background-color: var(--cream);
        background-image:
            radial-gradient(at 8% 4%, rgba(167, 243, 208, 0.28) 0px, transparent 45%),
            radial-gradient(at 92% 6%, rgba(224, 242, 254, 0.48) 0px, transparent 45%),
            radial-gradient(at 50% 96%, rgba(107, 144, 128, 0.10) 0px, transparent 50%);
        color: var(--ink);
        font-family: "Inter", -apple-system, BlinkMacSystemFont, sans-serif;
    }
    h1, h2, h3, .hero-title {
        font-family: "Plus Jakarta Sans", "Inter", sans-serif !important;
        color: var(--deep-teal);
        letter-spacing: -0.02em;
    }

    /* Glassmorphic Floating Navbar Container */
    .glass-nav-wrap {
        position: sticky;
        top: 0.5rem;
        z-index: 999;
        background: rgba(255, 255, 255, 0.72);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(15, 76, 92, 0.12);
        border-radius: 16px;
        padding: 8px 14px;
        margin-bottom: 16px;
        box-shadow: 0 8px 24px rgba(15, 76, 92, 0.08);
    }

    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(239, 246, 245, 0.95) 0%, rgba(224, 242, 254, 0.95) 100%) !important;
        border-right: 1px solid #CBE4E0;
    }

    /* Hero Card with Subtle GeoAI Grid Overlay */
    .hero-card {
        position: relative;
        overflow: hidden;
        background: linear-gradient(135deg, #0F4C5C 0%, #1B6B7B 48%, #2A9D8F 100%);
        color: #FFFFFF;
        border-radius: 22px;
        padding: 32px 36px;
        margin-bottom: 18px;
        box-shadow: 0 18px 38px rgba(15, 76, 92, 0.20);
        animation: fadeInUp 0.55s ease-out both;
    }
    .hero-card::after {
        content: "18.5204° N  •  73.8567° E  •  GEOAI URBAN ENGINE";
        position: absolute;
        right: 24px;
        bottom: 16px;
        font-size: 0.70rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        color: rgba(209, 250, 229, 0.55);
    }
    .hero-pill {
        display: inline-block;
        background: rgba(167, 243, 208, 0.22);
        border: 1px solid rgba(167, 243, 208, 0.55);
        color: #D1FAE5;
        font-size: 0.78rem;
        font-weight: 700;
        padding: 4px 12px;
        border-radius: 999px;
        margin-bottom: 10px;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .hero-title {
        color: #FFFFFF !important;
        font-size: 2.05rem;
        font-weight: 800;
        line-height: 1.2;
        margin-bottom: 8px;
    }
    .hero-subtitle {
        color: #E0F2FE;
        font-size: 1.02rem;
        line-height: 1.55;
        margin-bottom: 0;
    }

    /* Metric & Content Cards */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 4px solid var(--deep-teal);
        border-radius: 16px;
        padding: 14px 16px;
        box-shadow: 0 4px 14px rgba(15, 76, 92, 0.05);
        transition: transform 0.22s ease, box-shadow 0.22s ease;
        animation: fadeInUp 0.45s ease-out both;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        box-shadow: 0 12px 24px rgba(15, 76, 92, 0.12);
    }
    div[data-testid="stMetric"] label {
        color: var(--muted) !important;
        font-weight: 600;
        font-size: 0.82rem;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: var(--deep-teal) !important;
        font-weight: 800;
        font-size: 1.55rem;
    }

    .info-card {
        background: rgba(255, 255, 255, 0.78);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.85);
        border-radius: 18px;
        padding: 20px 22px;
        box-shadow: 0 8px 24px rgba(15, 76, 92, 0.06);
        transition: transform 0.22s ease, box-shadow 0.22s ease;
        animation: fadeInUp 0.55s ease-out both;
    }
    .empty-state {
        background: rgba(255, 255, 255, 0.82);
        backdrop-filter: blur(10px);
        border: 1px dashed #6B9080;
        border-radius: 18px;
        padding: 32px 24px;
        text-align: center;
        margin: 16px 0;
    }
    .info-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 24px rgba(15, 76, 92, 0.09);
    }

    .badge-unlocked {
        background: linear-gradient(135deg, #D1FAE5 0%, #E0F2FE 100%);
        border: 1px solid #6EE7B7;
        border-radius: 16px;
        padding: 14px 16px;
        margin-bottom: 10px;
        animation: badgePop 0.45s ease-out both;
    }
    .badge-locked {
        background: #F1F5F9;
        border: 1px dashed #CBD5E1;
        border-radius: 16px;
        padding: 14px 16px;
        margin-bottom: 10px;
        opacity: 0.72;
    }

    /* Buttons */
    .stButton>button {
        background: linear-gradient(90deg, #0F4C5C 0%, #1B6B7B 100%);
        color: #FFFFFF;
        border-radius: 12px;
        border: none;
        padding: 9px 20px;
        font-weight: 600;
        box-shadow: 0 4px 12px rgba(15, 76, 92, 0.18);
        transition: transform 0.18s ease, box-shadow 0.18s ease, opacity 0.18s ease;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 18px rgba(15, 76, 92, 0.24);
        color: #FFFFFF;
    }

    iframe {
        width: 100% !important;
        border-radius: 16px;
        border: 1px solid #CBD5E1;
    }

    /* Mobile & Tablet Responsiveness */
    @media (max-width: 768px) {
        .hero-card { padding: 20px 18px; border-radius: 16px; }
        .hero-title { font-size: 1.4rem; }
        .hero-subtitle { font-size: 0.9rem; }
        div[data-testid="stMetric"] { padding: 10px 12px; }
        div[data-testid="stMetric"] div[data-testid="stMetricValue"] { font-size: 1.25rem; }
    }

    /* Reduced Motion Accessibility */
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


@st.cache_data(show_spinner="Loading Pune geospatial intelligence layers...")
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
earned_count = sum(1 for _, _, ok in badges_status if ok)

# -------------------------------------------------------------
# SIDEBAR NAVIGATION
# -------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🏥 Pune Urban Health")
    st.caption("GeoAI Accessibility Intelligence • PMC 2025")
    st.divider()

    selected_nav = st.radio(
        "Navigate Platform",
        NAV_PAGES,
        index=NAV_PAGES.index(st.session_state.nav_page),
    )
    st.session_state.nav_page = selected_nav

    st.divider()
    st.markdown("#### 🧭 Explorer Passport")
    explored_n = len(st.session_state.explored_wards)
    st.progress(min(explored_n / 41.0, 1.0), text=f"{explored_n} / 41 Wards Explored")
    st.caption(f"🏅 Badges Unlocked: **{earned_count} / {len(badges_status)}**")

    st.divider()
    st.caption("MSc GeoAI Research • Isha Rambhal")


# -------------------------------------------------------------
# FLOATING GLASSMORPHIC TOP NAVBAR
# -------------------------------------------------------------
st.markdown('<div class="glass-nav-wrap">', unsafe_allow_html=True)
nav_cols = st.columns(len(NAV_PAGES))
SHORT_LABELS = ["🏠 Home", "🗺️ Ward Map", "🏥 Explorer", "📊 Dashboard", "🎮 Gamified", "🧪 Simulator", "📖 About"]
for idx, (col, full_name, short_lbl) in enumerate(zip(nav_cols, NAV_PAGES, SHORT_LABELS)):
    with col:
        btn_type = "primary" if st.session_state.nav_page == full_name else "secondary"
        if st.button(short_lbl, key=f"top_nav_{idx}", type=btn_type, width="stretch"):
            st.session_state.nav_page = full_name
            st.rerun()
st.markdown('</div>', unsafe_allow_html=True)
selected_nav = st.session_state.nav_page


def render_animated_kpis():
    """Render lightweight HTML/JS count-up KPI cards with reduced-motion fallback."""
    html = """
    <style>
      .kpi-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; font-family: Inter, sans-serif; }
      .kpi-box {
        background: #FFFFFF; border: 1px solid #E2E8F0; border-top: 4px solid #0F4C5C;
        border-radius: 16px; padding: 14px 16px; box-shadow: 0 4px 14px rgba(15,76,92,0.06);
      }
      .kpi-box.coral { border-top-color: #F97316; }
      .kpi-box.mint { border-top-color: #10B981; }
      .kpi-lbl { font-size: 12px; font-weight: 600; color: #475569; margin-bottom: 4px; }
      .kpi-val { font-size: 24px; font-weight: 800; color: #0F4C5C; }
      .kpi-box.coral .kpi-val { color: #EA580C; }
      .kpi-sub { font-size: 11px; color: #64748B; margin-top: 2px; }
      @media (max-width: 768px) {
        .kpi-grid { grid-template-columns: repeat(2, 1fr); }
        .kpi-val { font-size: 20px; }
      }
    </style>
    <div class="kpi-grid">
      <div class="kpi-box"><div class="kpi-lbl">Electoral Wards</div><div class="kpi-val" data-target="41" data-suffix="">41</div><div class="kpi-sub">PMC 2025 Boundary</div></div>
      <div class="kpi-box mint"><div class="kpi-lbl">100m Grid Population</div><div class="kpi-val" data-target="3.07" data-decimals="2" data-suffix="M">3.07M</div><div class="kpi-sub">50,390 WorldPop Cells</div></div>
      <div class="kpi-box"><div class="kpi-lbl">Primary Facilities</div><div class="kpi-val" data-target="1221" data-comma="1">1,221</div><div class="kpi-sub">Deduplicated OSM</div></div>
      <div class="kpi-box coral"><div class="kpi-lbl">15-Min Walk Gap</div><div class="kpi-val" data-target="30.8" data-decimals="1" data-suffix="%">30.8%</div><div class="kpi-sub">945,861 beyond hospital walk</div></div>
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
# 1. LANDING PAGE
# =============================================================
if selected_nav == "🏠 Home":
    st.markdown("""
    <div class="hero-card">
        <div class="hero-pill">Urban Healthcare Intelligence • Pune Municipal Corporation</div>
        <div class="hero-title">Mapping Every Resident's Path to Care Across Pune</div>
        <div class="hero-subtitle">
            Combining <b>50,390 WorldPop 100 m population cells</b>, <b>41,350 road network nodes</b>,
            <b>E2SFCA catchment modeling</b>, and <b>MCLP location optimisation</b> to uncover where healthcare is thriving—and where pedestrians are left behind.
        </div>
    </div>
    """, unsafe_allow_html=True)

    render_animated_kpis()

    q1, q2, q3, _ = st.columns([1.2, 1.1, 1.1, 1.0])
    with q1:
        if st.button("🗺️ Explore Pune Map →", type="primary"):
            st.session_state.nav_page = "🗺️ Interactive Ward Map"
            st.rerun()
    with q2:
        if st.button("🧪 Launch Simulator"):
            st.session_state.nav_page = "🧪 Planning Simulator"
            st.rerun()
    with q3:
        if st.button("🎮 Take GeoAI Quiz"):
            st.session_state.nav_page = "🎮 Explore Pune (Gamified)"
            st.rerun()

    st.write("")
    c_map, c_story = st.columns([1.25, 1])

    with c_map:
        st.subheader("📍 Live Pune Accessibility Overview (HAI 0–100)")
        m_home = folium.Map(location=[18.5204, 73.8567], zoom_start=11, tiles="OpenStreetMap")
        folium.GeoJson(
            wards_gdf,
            name="HAI Score",
            style_function=lambda f: {
                "fillColor": "#0F4C5C" if f["properties"]["HAI_score_100"] >= 75 else "#10B981" if f["properties"]["HAI_score_100"] >= 55 else "#6B9080" if f["properties"]["HAI_score_100"] >= 35 else "#F97316",
                "color": "#FFFFFF",
                "weight": 1.2,
                "fillOpacity": 0.78,
            },
            highlight_function=lambda x: {"weight": 3, "color": "#0F4C5C", "fillOpacity": 0.9},
            tooltip=folium.GeoJsonTooltip(
                fields=["ward_id", "HAI_score_100", "priority_tier", "pct_pop_within_15m_walk_prim"],
                aliases=["Ward:", "HAI Score:", "Priority:", "15m Walk Primary (%):"],
            ),
        ).add_to(m_home)

        # Pulsing marker on Top #1 Optimal MCLP Site (Ward 41)
        if not opt_df.empty:
            top1 = opt_df.iloc[0]
            folium.Marker(
                location=[top1["lat"], top1["lon"]],
                icon=folium.DivIcon(html="""
                    <div style="position:relative;width:18px;height:18px;">
                      <div style="position:absolute;width:18px;height:18px;border-radius:50%;background:#F97316;opacity:0.45;animation:pulse 1.8s infinite;"></div>
                      <div style="position:absolute;top:4px;left:4px;width:10px;height:10px;border-radius:50%;background:#EA580C;border:2px solid #fff;"></div>
                    </div>
                    <style>@keyframes pulse{0%{transform:scale(1);opacity:.6}70%{transform:scale(2.2);opacity:0}100%{transform:scale(2.2);opacity:0}}</style>
                """),
                tooltip=f"Top MCLP Priority Site #1 (Ward {int(top1['ward_id'])}) • +{top1['newly_covered_pop']:,.0f} residents",
            ).add_to(m_home)

        st_folium(m_home, width="100%", height=380)

    with c_story:
        st.subheader("✨ Key Urban Insights")
        st.markdown("""
        <div class="info-card" style="margin-bottom:12px;">
          <b>🚗 Vehicle vs. 🚶 Pedestrian Reality</b><br>
          <span style="color:#475569;">100% of residents can drive to a hospital within 15 minutes, yet <b>30.82% (945,861 people)</b> live beyond a 15-minute walk.</span>
        </div>
        <div class="info-card" style="margin-bottom:12px;">
          <b>🔬 Statistically Clustered Core</b><br>
          <span style="color:#475569;">Global Moran's I = <b>0.4661</b> (p = 0.001) confirms strong spatial clustering: 7 central Hotspots vs. 12 peripheral Coldspots.</span>
        </div>
        <div class="info-card">
          <b>🎯 Data-Driven Optimisation</b><br>
          <span style="color:#475569;">Adding just <b>10 optimal primary care hubs</b> restores 15-minute walking access for <b>132,511 underserved residents</b>.</span>
        </div>
        """, unsafe_allow_html=True)


# =============================================================
# 2. INTERACTIVE WARD MAP
# =============================================================
elif selected_nav == "🗺️ Interactive Ward Map":
    st.header("🗺️ Interactive Ward Accessibility & Network Map")
    st.write("Click any ward on the map or use quick actions below to inspect its local healthcare profile and unlock Explorer Passport progress.")

    qa1, qa2, qa3, _ = st.columns([1.1, 1.2, 1.0, 1.7])
    with qa1:
        if st.button("🌟 Top Hub (Ward 25)"):
            st.session_state.selected_ward_map = 25
    with qa2:
        if st.button("⚠️ High Priority (Ward 40)"):
            st.session_state.selected_ward_map = 40
    with qa3:
        if st.button("📍 MCLP #1 (Ward 41)"):
            st.session_state.selected_ward_map = 41

    ctrl_col, map_col = st.columns([1, 2.9])

    with ctrl_col:
        map_theme = st.selectbox(
            "Choropleth Layer",
            [
                "Composite Accessibility (HAI 0-100)",
                "Enhanced 2SFCA (E2SFCA 0-100)",
                "15-Min Walk Primary Care (%)",
                "Population Density (/km²)",
                "Getis-Ord Gi* Hotspots",
                "Planning Priority Tiers",
            ],
        )
        fac_cats = st.multiselect(
            "Overlay Facility Categories",
            options=sorted(fac_primary["facility_category"].dropna().unique()),
            default=[],
            help="Select categories to display clustered facility markers on the map.",
        )
        show_routes = st.checkbox("Show Nearest Hospital Routes", value=False)
        show_underserved = st.checkbox("Show 500m Underserved Walk Grid", value=False)

        manual_ward = st.selectbox(
            "Quick-Select Ward",
            options=sorted(table_df["ward_id"].unique()),
            index=sorted(table_df["ward_id"].unique()).index(st.session_state.selected_ward_map),
            format_func=lambda x: f"Ward {x}",
        )
        st.session_state.selected_ward_map = int(manual_ward)

    with map_col:
        m = folium.Map(location=[18.5204, 73.8567], zoom_start=11, tiles="OpenStreetMap")

        if map_theme == "Composite Accessibility (HAI 0-100)":
            def style_fn(f):
                s = f["properties"]["HAI_score_100"]
                c = "#0F4C5C" if s >= 75 else "#10B981" if s >= 55 else "#6B9080" if s >= 35 else "#F97316"
                return {"fillColor": c, "color": "#FFFFFF", "weight": 1.2, "fillOpacity": 0.74}
        elif map_theme == "Enhanced 2SFCA (E2SFCA 0-100)":
            def style_fn(f):
                s = f["properties"].get("e2sfca_score_100", 0.0) or 0.0
                c = "#0F4C5C" if s >= 75 else "#10B981" if s >= 55 else "#6B9080" if s >= 35 else "#F97316"
                return {"fillColor": c, "color": "#FFFFFF", "weight": 1.2, "fillOpacity": 0.74}
        elif map_theme == "15-Min Walk Primary Care (%)":
            def style_fn(f):
                s = f["properties"].get("pct_pop_within_15m_walk_prim", 0.0) or 0.0
                c = "#0F4C5C" if s >= 90 else "#0284C7" if s >= 70 else "#F59E0B" if s >= 50 else "#FB7185"
                return {"fillColor": c, "color": "#FFFFFF", "weight": 1.2, "fillOpacity": 0.74}
        elif map_theme == "Population Density (/km²)":
            def style_fn(f):
                d = f["properties"]["density_per_km2"]
                c = "#0F4C5C" if d >= 25000 else "#1B6B7B" if d >= 15000 else "#6B9080" if d >= 7000 else "#E0F2FE"
                return {"fillColor": c, "color": "#334155", "weight": 1.2, "fillOpacity": 0.74}
        elif map_theme == "Getis-Ord Gi* Hotspots":
            def style_fn(f):
                cl = f["properties"]["spatial_cluster"]
                c = "#10B981" if "Hotspot" in cl else "#FB7185" if "Coldspot" in cl else "#CBD5E1"
                return {"fillColor": c, "color": "#FFFFFF", "weight": 1.2, "fillOpacity": 0.74}
        else:
            def style_fn(f):
                t = f["properties"]["priority_tier"]
                c = "#FB7185" if t == "High Priority" else "#F59E0B" if t == "Medium Priority" else "#10B981"
                return {"fillColor": c, "color": "#FFFFFF", "weight": 1.2, "fillOpacity": 0.74}

        folium.GeoJson(
            wards_gdf,
            name="PMC Wards",
            style_function=style_fn,
            highlight_function=lambda x: {"weight": 3, "color": "#0F4C5C", "fillOpacity": 0.9},
            tooltip=folium.GeoJsonTooltip(
                fields=["ward_id", "HAI_score_100", "e2sfca_score_100", "pct_pop_within_15m_walk_prim", "priority_tier"],
                aliases=["Ward:", "HAI:", "E2SFCA:", "15m Walk (%):", "Priority:"],
            ),
        ).add_to(m)

        if show_routes:
            folium.GeoJson(
                routes_gdf[routes_gdf["target_type"] == "hospital"],
                name="Hospital Routes",
                style_function=lambda x: {"color": "#F97316", "weight": 2.5, "opacity": 0.85},
            ).add_to(m)

        if show_underserved and not grid500_df.empty:
            for _, g in grid500_df.head(200).iterrows():
                folium.CircleMarker(
                    location=[g["lat"], g["lon"]],
                    radius=max(3, min(9, g["underserved_pop"] / 650)),
                    color="#FB7185",
                    fill=True,
                    fill_opacity=0.45,
                    tooltip=f"Ward {int(g['ward_id'])}: {g['underserved_pop']:,.0f} residents >15m walk",
                ).add_to(m)

        if fac_cats:
            sub_fac = fac_primary[fac_primary["facility_category"].isin(fac_cats)]
            cl = plugins.MarkerCluster(name="Facilities").add_to(m)
            for _, r in sub_fac.head(400).iterrows():
                folium.CircleMarker(
                    location=[r["representative_lat"], r["representative_lon"]],
                    radius=4,
                    color="#F97316" if r["facility_category"] == "hospital" else "#0F4C5C",
                    fill=True,
                    fill_opacity=0.85,
                    tooltip=f"{r['display_name']} ({r['facility_category']})",
                ).add_to(cl)

        folium.LayerControl().add_to(m)
        map_out = st_folium(m, width="100%", height=500, key="interactive_ward_map")

        if map_out and map_out.get("last_active_drawing"):
            props = map_out["last_active_drawing"].get("properties", {})
            if "ward_id" in props:
                st.session_state.selected_ward_map = int(props["ward_id"])

    active_wid = st.session_state.selected_ward_map
    st.session_state.explored_wards.add(active_wid)
    w_row = table_df[table_df["ward_id"] == active_wid].iloc[0]

    st.divider()
    st.subheader(f"📌 Selected Ward Profile: Ward {active_wid}")
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("HAI Score", f"{w_row['HAI_score_100']:.1f}", f"Rank #{int(w_row['HAI_rank'])}")
    m2.metric("E2SFCA Score", f"{w_row.get('e2sfca_score_100', 0):.1f}", f"Rank #{int(w_row.get('e2sfca_rank', 0))}")
    m3.metric("Population", f"{w_row['pop_area_weighted']:,.0f}", f"{w_row['density_per_km2']:,.0f}/km²")
    m4.metric("15m Walk (Primary)", f"{w_row.get('pct_pop_within_15m_walk_prim', 0):.1f}%", f"{w_row.get('pop_beyond_15m_walk_prim', 0):,.0f} beyond")
    m5.metric("Nearest Hospital", f"{w_row['nearest_hospital_dist_km']:.2f} km", w_row.get("nearest_hospital_name", "N/A"))


# =============================================================
# 3. HEALTHCARE EXPLORER
# =============================================================
elif selected_nav == "🏥 Healthcare Explorer":
    st.header("🏥 Pune Healthcare Facilities Explorer")
    st.write("Search and filter all **1,221 verified primary healthcare facilities** extracted and deduplicated from OpenStreetMap.")

    f1, f2, f3 = st.columns(3)
    with f1:
        cat_filter = st.multiselect("Facility Categories", options=sorted(fac_primary["facility_category"].dropna().unique()), default=["hospital", "clinic"])
    with f2:
        ward_filter = st.selectbox("Filter by Ward", options=["All Wards"] + sorted(fac_primary["ward_id"].dropna().unique().astype(int).tolist()))
    with f3:
        search_q = st.text_input("Search Facility Name", placeholder="e.g. Sassoon, Sahyadri, Dispensary...")

    filtered = fac_primary.copy()
    if cat_filter:
        filtered = filtered[filtered["facility_category"].isin(cat_filter)]
    if ward_filter != "All Wards":
        filtered = filtered[filtered["ward_id"] == ward_filter]
    if search_q:
        filtered = filtered[filtered["display_name"].str.contains(search_q, case=False, na=False)]

    if filtered.empty:
        st.markdown(
            '<div class="empty-state"><h3>🔍 No matching healthcare facilities found</h3>'
            '<p>Try clearing your search term or selecting additional facility categories.</p></div>',
            unsafe_allow_html=True,
        )
    else:
        st.caption(f"Displaying **{len(filtered):,}** matching facilities (map renders up to 450 clustered markers for mobile speed).")
        m_dir = folium.Map(location=[18.5204, 73.8567], zoom_start=11, tiles="OpenStreetMap")
        cl = plugins.MarkerCluster().add_to(m_dir)
        for _, r in filtered.head(450).iterrows():
            folium.CircleMarker(
                location=[r["representative_lat"], r["representative_lon"]],
                radius=4.5,
                color="#F97316" if r["facility_category"] == "hospital" else "#0F4C5C",
                fill=True,
                fill_opacity=0.85,
                tooltip=f"<b>{r['display_name']}</b><br>{r['facility_category']} • Ward {int(r['ward_id'])}",
            ).add_to(cl)
        st_folium(m_dir, width="100%", height=410)

        cols_show = ["display_name", "facility_category", "ward_id", "representative_lat", "representative_lon", "source_key"]
        st.dataframe(filtered[cols_show], height=330, width="stretch")
        st.download_button("📥 Download Filtered Facilities (CSV)", data=filtered[cols_show].to_csv(index=False).encode("utf-8"), file_name="pune_healthcare_filtered.csv", mime="text/csv")


# =============================================================
# 4. ACCESSIBILITY DASHBOARD
# =============================================================
elif selected_nav == "📊 Accessibility Dashboard":
    st.header("📊 Urban Healthcare Accessibility Dashboard")
    t_mm, t_comp, t_eq, t_und = st.tabs(["🚶 Multimodal (Walk vs Drive)", "⚖️ Ward Comparisons", "🔬 Equity & E2SFCA", "🚨 Underserved & Priority"])

    with t_mm:
        if not thresh_df.empty:
            thresh_df["Series"] = thresh_df["mode"] + " → " + thresh_df["target"]
            fig_cov = px.line(
                thresh_df,
                x="threshold_min",
                y="pct_within",
                color="Series",
                markers=True,
                color_discrete_sequence=["#0F4C5C", "#0284C7", "#F97316", "#FB7185"],
                labels={"threshold_min": "Travel Time Threshold (Minutes)", "pct_within": "% Population Covered"},
                title="Population Covered Across 5–30 Minute Thresholds (50,390 WorldPop 100m Cells)",
            )
            fig_cov.update_layout(height=420, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_cov, width="stretch")

    with t_comp:
        selected_wards = st.multiselect("Compare 2 to 4 Wards", options=sorted(table_df["ward_id"].unique()), default=[25, 40, 12, 41])
        if len(selected_wards) >= 2:
            comp_df = table_df[table_df["ward_id"].isin(selected_wards)].copy()
            comp_df["Ward"] = "Ward " + comp_df["ward_id"].astype(str)
            fig_bar = px.bar(
                comp_df,
                x="Ward",
                y=["HAI_score_100", "e2sfca_score_100", "pct_pop_within_15m_walk_prim"],
                barmode="group",
                color_discrete_sequence=["#0F4C5C", "#0284C7", "#10B981"],
                title="HAI vs. E2SFCA vs. 15-Min Walk Primary Coverage (%)",
            )
            fig_bar.update_layout(height=420, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_bar, width="stretch")
        else:
            st.warning("Select at least 2 wards.")

    with t_eq:
        c_l, c_r = st.columns(2)
        with c_l:
            lor = table_df.sort_values("facilities_per_10k").copy()
            lor["cum_pop"] = lor["pop_area_weighted"].cumsum() / lor["pop_area_weighted"].sum()
            lor["cum_fac"] = lor["count_total_facilities"].cumsum() / lor["count_total_facilities"].sum()
            fig_l = go.Figure()
            fig_l.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Equality", line=dict(dash="dash", color="#94A3B8")))
            fig_l.add_trace(go.Scatter(x=lor["cum_pop"], y=lor["cum_fac"], mode="lines+markers", name="Pune", line=dict(color="#0F4C5C", width=3)))
            fig_l.update_layout(title="Lorenz Inequality Curve", height=400, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_l, width="stretch")
        with c_r:
            if "e2sfca_score_100" in table_df.columns:
                fig_e2 = px.scatter(
                    table_df,
                    x="HAI_score_100",
                    y="e2sfca_score_100",
                    color="priority_tier",
                    size="pop_area_weighted",
                    hover_name="ward_id",
                    color_discrete_map={"High Priority": "#FB7185", "Medium Priority": "#F59E0B", "Low Priority": "#10B981"},
                    title=f"HAI vs. E2SFCA (r = {table_df['HAI_score_100'].corr(table_df['e2sfca_score_100']):.4f})",
                )
                fig_e2.update_layout(height=400, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_e2, width="stretch")

    with t_und:
        if "pop_beyond_15m_walk_prim" in table_df.columns:
            top_u = table_df.sort_values("pop_beyond_15m_walk_prim", ascending=False).head(15).copy()
            top_u["Ward"] = "Ward " + top_u["ward_id"].astype(str)
            fig_u = px.bar(
                top_u,
                x="pop_beyond_15m_walk_prim",
                y="Ward",
                orientation="h",
                color="priority_tier",
                color_discrete_map={"High Priority": "#FB7185", "Medium Priority": "#F59E0B", "Low Priority": "#10B981"},
                title="Top 15 Wards by Population Beyond 15-Min Walk (Primary Care)",
            )
            fig_u.update_layout(height=440, yaxis=dict(autorange="reversed"), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_u, width="stretch")
        p_cols = [c for c in ["ward_id", "priority_tier", "planning_priority_score", "HAI_score_100", "e2sfca_score_100", "pct_pop_within_15m_walk_prim", "pop_beyond_15m_walk_prim"] if c in table_df.columns]
        st.dataframe(table_df[p_cols].sort_values("planning_priority_score", ascending=False), height=340, width="stretch")


# =============================================================
# 5. GAMIFIED EXPLORE PUNE
# =============================================================
elif selected_nav == "🎮 Explore Pune (Gamified)":
    st.header("🎮 Explore Pune: Challenges, Badges & GeoAI Quiz")
    st.write("Learn urban healthcare geography interactively, track the wards you inspect, and unlock all 5 achievement badges.")

    st.subheader("🏅 Achievement Badges")
    b_cols = st.columns(len(badges_status))
    for i, (title, desc, unlocked) in enumerate(badges_status):
        with b_cols[i]:
            cls = "badge-unlocked" if unlocked else "badge-locked"
            st.markdown(f'<div class="{cls}"><b>{title}</b><br><small>{desc}</small><br><b>{"✅ Unlocked" if unlocked else "🔒 Locked"}</b></div>', unsafe_allow_html=True)

    st.divider()
    c_ch, c_qz = st.columns([1, 1.3])
    with c_ch:
        st.subheader("🧭 Ward Discovery Challenges")
        st.markdown(f"- **Explore 5 Wards:** `{min(len(st.session_state.explored_wards), 5)} / 5`")
        st.markdown(f"- **Inspect a Central Hotspot (e.g., Ward 24, 25, 26, 27):** `{'Done ✅' if st.session_state.explored_wards & HOTSPOT_WARDS else 'Pending'}`")
        st.markdown(f"- **Inspect a High-Priority Ward (e.g., Ward 40, 41, 33, 3):** `{'Done ✅' if st.session_state.explored_wards & HIGH_PRIORITY_WARDS else 'Pending'}`")
        if st.button("📍 Go Inspect Wards on Map"):
            st.session_state.nav_page = "🗺️ Interactive Ward Map"
            st.rerun()

    with c_qz:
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
# 6. HEALTHCARE PLANNING SIMULATOR
# =============================================================
elif selected_nav == "🧪 Planning Simulator":
    st.header("🧪 Healthcare Planning & MCLP Optimisation Simulator")
    st.write("Compare **before-and-after accessibility** when adding proposed facilities, and inspect the **Top 10 MCLP optimal locations**.")

    c_sim, c_opt = st.columns([1.05, 1.25])
    with c_sim:
        st.subheader("Before / After Ward Scenario")
        target_ward = st.selectbox(
            "Select Target Ward",
            options=table_df.sort_values("planning_priority_score", ascending=False)["ward_id"].values,
            format_func=lambda x: f"Ward {x} ({table_df.loc[table_df['ward_id'] == x, 'priority_tier'].values[0]})",
        )
        fac_type = st.radio("Proposed Facility", ["Primary Health Centre / Clinic (Tier 1)", "Community Hospital (Tier 2)"])
        num_fac = st.slider("Number of Facilities to Add", 1, 5, 1)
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
            go.Bar(name="Before", x=["HAI Score", "Supply / 10k"], y=[old_hai, old_sup], marker_color="#94A3B8"),
            go.Bar(name="After", x=["HAI Score", "Supply / 10k"], y=[new_hai, new_sup], marker_color="#10B981"),
        ])
        fig_ba.update_layout(barmode="group", height=250, margin=dict(t=20, b=20), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_ba, width="stretch")

    with c_opt:
        st.subheader("📍 Top 10 MCLP Optimal Sites (15-Min Walk)")
        if not opt_df.empty:
            m_opt = folium.Map(location=[18.5204, 73.8567], zoom_start=11, tiles="OpenStreetMap")
            folium.GeoJson(wards_gdf, style_function=lambda x: {"fillColor": "#E0F2FE", "color": "#475569", "weight": 1, "fillOpacity": 0.25}).add_to(m_opt)
            for _, s in opt_df.iterrows():
                folium.Marker(
                    location=[s["lat"], s["lon"]],
                    icon=folium.DivIcon(html=f"""
                        <div style="background:#0F4C5C;color:#fff;border:2px solid #A7F3D0;border-radius:50%;width:24px;height:24px;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:800;box-shadow:0 2px 6px rgba(0,0,0,0.3);">
                          {int(s['site_rank'])}
                        </div>
                    """),
                    tooltip=f"Site #{int(s['site_rank'])} (Ward {int(s['ward_id'])}) • +{s['newly_covered_pop']:,.0f} residents",
                ).add_to(m_opt)
            st_folium(m_opt, width="100%", height=340)
            st.dataframe(opt_df[["site_rank", "ward_id", "newly_covered_pop", "cumulative_covered_pop", "pct_underserved_recovered"]], height=220, width="stretch")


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
st.caption("Pune Healthcare Intelligence • Responsive Urban GeoAI Platform")
