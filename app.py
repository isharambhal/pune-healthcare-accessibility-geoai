"""Pune Municipal Corporation (PMC) - GeoAI Healthcare Accessibility Decision Support System (DSS).

MSc Research Project by Isha Rambhal
Design System: Modern Vibrant Geospatial Dashboard (Teal, Emerald, Aqua, Soft Blue & Coral)
Features: 100m Population-Weighted Multimodal Analysis, MCLP Location Optimisation,
          E2SFCA, Moran's I / Gi* Hotspots, What-If Simulator, & Gamified Explorer.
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
from streamlit_folium import st_folium

# -------------------------------------------------------------
# PAGE CONFIG & SESSION STATE (GAMIFICATION)
# -------------------------------------------------------------
st.set_page_config(
    page_title="PMC Healthcare GeoAI DSS",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "explored_wards" not in st.session_state:
    st.session_state.explored_wards = set()
if "sim_runs" not in st.session_state:
    st.session_state.sim_runs = 0
if "quiz_best_score" not in st.session_state:
    st.session_state.quiz_best_score = 0

# -------------------------------------------------------------
# MODERN RESPONSIVE CSS DESIGN SYSTEM
# -------------------------------------------------------------
st.markdown("""
<style>
    /* Global Canvas & Typography */
    .stApp {
        background-color: #F8FAFC;
        color: #0F172A;
        font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #F0FDFA 0%, #ECFEFF 100%) !important;
        border-right: 1px solid #CCFBF1;
    }

    /* Hero Banner */
    .hero-card {
        background: linear-gradient(135deg, #0D9488 0%, #0891B2 55%, #10B981 100%);
        color: #FFFFFF;
        border-radius: 18px;
        padding: 26px 30px;
        margin-bottom: 22px;
        box-shadow: 0 10px 25px rgba(13, 148, 136, 0.18);
    }
    .hero-title {
        font-size: 1.9rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        margin-bottom: 6px;
        color: #FFFFFF;
    }
    .hero-subtitle {
        font-size: 1.02rem;
        color: #E0F2FE;
        margin-bottom: 0;
        line-height: 1.5;
    }

    /* Metric Cards */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #0D9488;
        border-radius: 14px;
        padding: 14px 16px;
        box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 20px rgba(13, 148, 136, 0.12);
    }
    div[data-testid="stMetric"] label {
        color: #475569 !important;
        font-weight: 600;
        font-size: 0.84rem;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #0F172A !important;
        font-weight: 800;
        font-size: 1.55rem;
    }

    /* Insight & Badge Cards */
    .story-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 18px 20px;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
        height: 100%;
    }
    .badge-card {
        background: linear-gradient(135deg, #F0FDFA 0%, #E0F2FE 100%);
        border: 1px solid #99F6E4;
        border-radius: 14px;
        padding: 14px 16px;
        margin-bottom: 10px;
    }
    .badge-locked {
        background: #F1F5F9;
        border: 1px dashed #CBD5E1;
        border-radius: 14px;
        padding: 14px 16px;
        margin-bottom: 10px;
        opacity: 0.72;
    }

    /* Buttons */
    .stButton>button {
        background: linear-gradient(90deg, #0D9488 0%, #0891B2 100%);
        color: #FFFFFF;
        border-radius: 10px;
        border: none;
        padding: 8px 18px;
        font-weight: 600;
        transition: opacity 0.2s ease, transform 0.15s ease;
    }
    .stButton>button:hover {
        opacity: 0.92;
        transform: translateY(-1px);
        color: #FFFFFF;
    }

    /* Responsive Maps & Mobile Tweaks */
    iframe {
        width: 100% !important;
        border-radius: 14px;
        border: 1px solid #CBD5E1;
    }
    @media (max-width: 768px) {
        .hero-card { padding: 18px 18px; border-radius: 14px; }
        .hero-title { font-size: 1.35rem; }
        .hero-subtitle { font-size: 0.9rem; }
        div[data-testid="stMetric"] { padding: 10px 12px; }
        div[data-testid="stMetric"] div[data-testid="stMetricValue"] { font-size: 1.25rem; }
    }
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------------------
# DATA PATHS & CACHED LOADER
# -------------------------------------------------------------
PROJECT_DIR = Path(__file__).resolve().parent
ACC_DIR = PROJECT_DIR / "data/processed/accessibility"

DATA_ACCESSIBILITY_GPKG = ACC_DIR / "ward_healthcare_accessibility_index.gpkg"
DATA_ACCESSIBILITY_CSV = ACC_DIR / "ward_healthcare_accessibility_index.csv"
DATA_2SFCA_CSV = ACC_DIR / "ward_2sfca_accessibility.csv"
DATA_MULTIMODAL_WARD_CSV = ACC_DIR / "ward_multimodal_population_accessibility.csv"
DATA_MULTIMODAL_THRESH_CSV = ACC_DIR / "city_multimodal_thresholds.csv"
DATA_OPTIMAL_CSV = ACC_DIR / "optimal_facility_locations.csv"
DATA_GRID500_CSV = ACC_DIR / "underserved_grid_500m.csv"

DATA_ROUTES_GPKG = PROJECT_DIR / "data/processed/routing/ward_nearest_facility_routes.gpkg"
DATA_FACILITIES_GPKG = PROJECT_DIR / "data/processed/healthcare/healthcare_inventory_clean.gpkg"
DATA_ROUTING_CSV = PROJECT_DIR / "data/processed/routing/ward_healthcare_accessibility_distances.csv"


@st.cache_data
def load_data():
    """Load precomputed accessibility indices, E2SFCA, multimodal, MCLP, routes, and facilities."""
    wards_gdf = gpd.read_file(DATA_ACCESSIBILITY_GPKG)
    table_df = pd.read_csv(DATA_ACCESSIBILITY_CSV)
    routes_gdf = gpd.read_file(DATA_ROUTES_GPKG)
    fac_gdf = gpd.read_file(DATA_FACILITIES_GPKG)
    fac_primary = fac_gdf[fac_gdf["is_primary_facility"]].copy()

    if DATA_ROUTING_CSV.exists() and "nearest_hospital_name" not in table_df.columns:
        r_df = pd.read_csv(DATA_ROUTING_CSV)
        cols = [c for c in ["ward_id", "nearest_hospital_name", "nearest_clinic_name"] if c in r_df.columns]
        table_df = table_df.merge(r_df[cols], on="ward_id", how="left")

    if DATA_2SFCA_CSV.exists():
        e2_df = pd.read_csv(DATA_2SFCA_CSV)[
            ["ward_id", "e2sfca_all_per_10k", "e2sfca_hosp_per_10k", "e2sfca_score_100", "e2sfca_rank"]
        ]
        table_df = table_df.merge(e2_df, on="ward_id", how="left")
        wards_gdf = wards_gdf.merge(e2_df, on="ward_id", how="left")

    if DATA_MULTIMODAL_WARD_CSV.exists():
        mm_df = pd.read_csv(DATA_MULTIMODAL_WARD_CSV)
        table_df = table_df.merge(mm_df, on="ward_id", how="left")
        wards_gdf = wards_gdf.merge(
            mm_df[["ward_id", "pct_pop_within_15m_walk_hosp", "pct_pop_within_15m_walk_prim", "pop_beyond_15m_walk_prim"]],
            on="ward_id",
            how="left",
        )

    thresh_df = pd.read_csv(DATA_MULTIMODAL_THRESH_CSV) if DATA_MULTIMODAL_THRESH_CSV.exists() else pd.DataFrame()
    opt_df = pd.read_csv(DATA_OPTIMAL_CSV) if DATA_OPTIMAL_CSV.exists() else pd.DataFrame()
    grid500_df = pd.read_csv(DATA_GRID500_CSV) if DATA_GRID500_CSV.exists() else pd.DataFrame()

    return wards_gdf, table_df, routes_gdf, fac_primary, thresh_df, opt_df, grid500_df


wards_gdf, table_df, routes_gdf, fac_primary, thresh_df, opt_df, grid500_df = load_data()

# Compute earned badges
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
# SIDEBAR NAVIGATION & EXPLORER PASSPORT
# -------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🏥 PMC Healthcare GeoAI")
    st.caption("Pune Municipal Corporation • 2025 Wards")
    st.divider()

    page = st.radio(
        "Explore Platform",
        [
            "🏠 Home & Overview",
            "🗺️ Interactive Accessibility Maps",
            "👥 Population & Multimodal Explorer",
            "🚨 Underserved Areas & Optimisation",
            "🔍 Ward Explorer & Routing",
            "⚖️ Ward Comparison Matrix",
            "🏥 Healthcare Directory",
            "📈 Equity & E2SFCA Analytics",
            "🧪 What-If Planning Simulator",
            "🎮 Gamified Explorer & Quiz",
            "📖 Methodology & About",
        ],
        index=0,
    )

    st.divider()
    st.markdown("#### 🧭 Explorer Passport")
    explored_n = len(st.session_state.explored_wards)
    st.progress(min(explored_n / 41.0, 1.0), text=f"{explored_n} / 41 Wards Explored")
    st.caption(f"🏅 Badges Unlocked: **{earned_count} / {len(badges_status)}**")

    st.divider()
    st.markdown("#### 📌 Quick Study Facts")
    st.markdown(
        f"- **Wards:** `41 Prabhags (479.94 km²)`\n"
        f"- **100m Grid Pop:** `3.07M (WorldPop 2025)`\n"
        f"- **Primary Facilities:** `{len(fac_primary):,}`\n"
        f"- **Moran's I:** `0.4661 (p = 0.001)`"
    )
    st.caption("MSc GeoAI Research • Isha Rambhal")


# -------------------------------------------------------------
# 1. HOME & OVERVIEW
# -------------------------------------------------------------
if page == "🏠 Home & Overview":
    st.markdown("""
    <div class="hero-card">
        <div class="hero-title">🏥 Pune Healthcare Accessibility GeoAI</div>
        <div class="hero-subtitle">
            An interactive, population-weighted spatial Decision Support System (DSS) for Pune Municipal Corporation —
            combining 100 m WorldPop grids, multimodal road-network routing, E2SFCA, and facility location optimisation.
        </div>
    </div>
    """, unsafe_allow_html=True)

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Electoral Wards", "41", "2025 Boundary")
    k2.metric("Population (100m Grid)", "3.07M", "50,390 Grid Cells")
    k3.metric("Primary Facilities", f"{len(fac_primary):,}", "Deduplicated OSM")
    k4.metric("15-Min Drive Coverage", "100.0%", "All Wards Reached")
    k5.metric("15-Min Walk Gap (Hosp)", "30.8%", "945,861 Residents", delta_color="inverse")

    st.write("")
    c_left, c_right = st.columns([1.15, 0.85])

    with c_left:
        st.markdown("### 🌍 Why This Research Matters")
        st.markdown("""
        Urban healthcare looks accessible when measured only by car — **100% of Pune residents live within a 15-minute drive** of a hospital.
        However, when evaluated across **50,390 WorldPop 100 m population cells** on the **walking street network (4.5 km/h)**:
        - **945,861 residents (30.82%)** live **beyond a 15-minute walk** to the nearest hospital.
        - **671,351 residents (21.87%)** live **beyond a 15-minute walk** to *any* primary care clinic or hospital.
        - **10 optimal new primary care hubs** identified via **Maximal Covering Location Problem (MCLP)** can restore 15-minute pedestrian access to **132,511 underserved residents (+19.75%)**.
        """)
        with st.expander("💡 GIS Concept: What is Spatial Accessibility?"):
            st.write(
                "Spatial accessibility measures how easily residents can reach healthcare facilities along real road networks, "
                "balancing **supply** (clinics, hospitals), **demand** (population density), and **travel impedance** (driving or walking time)."
            )

    with c_right:
        st.markdown("### 🏥 Facility Mix Across Pune")
        cat_counts = fac_primary["facility_category"].value_counts().reset_index()
        cat_counts.columns = ["Category", "Count"]
        fig_pie = px.pie(
            cat_counts.head(6),
            values="Count",
            names="Category",
            hole=0.48,
            color_discrete_sequence=["#0D9488", "#10B981", "#06B6D4", "#38BDF8", "#F97316", "#94A3B8"],
        )
        fig_pie.update_layout(
            margin=dict(l=10, r=10, t=10, b=10),
            height=280,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_pie, width="stretch")

    st.divider()
    s1, s2, s3 = st.columns(3)
    with s1:
        st.info("🌟 **Core Hub (Ward 25):** Highest Composite HAI (`97.7 / 100`) with dense central hospital & clinic clusters.")
    with s2:
        st.warning("🚶 **Pedestrian Gap:** Peripheral wards (e.g., Wards 41, 40, 33, 3, 1) carry the highest walking travel times.")
    with s3:
        st.success("🎯 **Actionable Planning:** 14 High-Priority wards & 10 MCLP candidate sites guide targeted municipal investment.")


# -------------------------------------------------------------
# 2. INTERACTIVE ACCESSIBILITY MAPS
# -------------------------------------------------------------
elif page == "🗺️ Interactive Accessibility Maps":
    st.header("🗺️ Interactive Pune Healthcare & Spatial Hotspot Maps")
    st.write("Switch layers to explore composite accessibility, 30-minute E2SFCA catchment scores, pedestrian coverage, and Getis-Ord $G_i^*$ clusters.")

    ctrl_col, map_col = st.columns([1, 3.1])
    with ctrl_col:
        map_theme = st.selectbox(
            "Select Thematic Map Layer",
            [
                "Composite Accessibility (HAI 0-100)",
                "Enhanced 2SFCA (E2SFCA 0-100)",
                "15-Min Walk Primary Care Coverage (%)",
                "Getis-Ord Gi* Hotspots & Coldspots",
                "Planning Priority Tiers",
            ],
        )
        show_facilities = st.checkbox("Overlay Healthcare Facilities", value=False)
        show_routes = st.checkbox("Overlay Nearest Hospital Routes", value=False)

        with st.expander("📖 Layer Guide"):
            st.caption(
                "- **HAI (0-100):** Combines per-capita facility supply and road-network proximity.\n"
                "- **E2SFCA (0-100):** Accounts for cross-ward sharing within a 30-min Gaussian catchment.\n"
                "- **Getis-Ord Gi*:** Identifies statistically significant high-access Hotspots and low-access Coldspots."
            )

    with map_col:
        m = folium.Map(location=[18.5204, 73.8567], zoom_start=11, tiles="OpenStreetMap")

        if map_theme == "Composite Accessibility (HAI 0-100)":
            def style_fn(f):
                s = f["properties"]["HAI_score_100"]
                c = "#0D9488" if s >= 75 else "#10B981" if s >= 55 else "#F59E0B" if s >= 35 else "#FB7185"
                return {"fillColor": c, "color": "#1E293B", "weight": 1.2, "fillOpacity": 0.72}
        elif map_theme == "Enhanced 2SFCA (E2SFCA 0-100)":
            def style_fn(f):
                s = f["properties"].get("e2sfca_score_100", 0.0) or 0.0
                c = "#0D9488" if s >= 75 else "#10B981" if s >= 55 else "#F59E0B" if s >= 35 else "#FB7185"
                return {"fillColor": c, "color": "#1E293B", "weight": 1.2, "fillOpacity": 0.72}
        elif map_theme == "15-Min Walk Primary Care Coverage (%)":
            def style_fn(f):
                s = f["properties"].get("pct_pop_within_15m_walk_prim", 0.0) or 0.0
                c = "#0D9488" if s >= 90 else "#38BDF8" if s >= 70 else "#F59E0B" if s >= 50 else "#FB7185"
                return {"fillColor": c, "color": "#1E293B", "weight": 1.2, "fillOpacity": 0.72}
        elif map_theme == "Getis-Ord Gi* Hotspots & Coldspots":
            def style_fn(f):
                cl = f["properties"]["spatial_cluster"]
                c = "#0D9488" if "Hotspot" in cl else "#FB7185" if "Coldspot" in cl else "#CBD5E1"
                return {"fillColor": c, "color": "#1E293B", "weight": 1.2, "fillOpacity": 0.72}
        else:
            def style_fn(f):
                t = f["properties"]["priority_tier"]
                c = "#FB7185" if t == "High Priority" else "#F59E0B" if t == "Medium Priority" else "#10B981"
                return {"fillColor": c, "color": "#1E293B", "weight": 1.2, "fillOpacity": 0.72}

        folium.GeoJson(
            wards_gdf,
            name="PMC 2025 Wards",
            style_function=style_fn,
            tooltip=folium.GeoJsonTooltip(
                fields=["ward_id", "HAI_score_100", "e2sfca_score_100", "pct_pop_within_15m_walk_prim", "spatial_cluster", "priority_tier"],
                aliases=["Ward:", "HAI Score:", "E2SFCA Score:", "15m Walk Primary (%):", "Cluster:", "Priority:"],
                localize=True,
            ),
        ).add_to(m)

        if show_routes:
            folium.GeoJson(
                routes_gdf[routes_gdf["target_type"] == "hospital"],
                name="Hospital Routes",
                style_function=lambda x: {"color": "#F97316", "weight": 2.5, "opacity": 0.85},
            ).add_to(m)

        if show_facilities:
            cluster = plugins.MarkerCluster(name="Healthcare Facilities").add_to(m)
            for _, r in fac_primary.head(350).iterrows():
                col = "#F97316" if r["facility_category"] == "hospital" else "#0D9488"
                folium.CircleMarker(
                    location=[r["representative_lat"], r["representative_lon"]],
                    radius=4,
                    color=col,
                    fill=True,
                    fill_opacity=0.85,
                    popup=f"<b>{r['display_name']}</b><br>{r['facility_category']}",
                ).add_to(cluster)

        folium.LayerControl().add_to(m)
        st_folium(m, width="100%", height=550)


# -------------------------------------------------------------
# 3. POPULATION & MULTIMODAL EXPLORER
# -------------------------------------------------------------
elif page == "👥 Population & Multimodal Explorer":
    st.header("👥 Population Density & Multimodal Accessibility (100 m Grid)")
    st.write(
        "Comparing **Driving** (OSM road speeds) vs. **Walking (4.5 km/h)** across **50,390 populated 100 m WorldPop cells** (`3,069,126` residents)."
    )

    if thresh_df.empty:
        st.warning("Multimodal threshold data not found.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        w15_h = thresh_df[(thresh_df["mode"] == "Walking (4.5 km/h)") & (thresh_df["target"] == "Hospital") & (thresh_df["threshold_min"] == 15)].iloc[0]
        w15_p = thresh_df[(thresh_df["mode"] == "Walking (4.5 km/h)") & (thresh_df["target"] == "Primary Care (Hospital/Clinic)") & (thresh_df["threshold_min"] == 15)].iloc[0]
        c1.metric("15-Min Drive (Hospital)", "100.0%", "Universal Vehicle Access")
        c2.metric("15-Min Walk (Hospital)", f"{w15_h['pct_within']:.1f}%", f"{w15_h['pop_beyond']:,.0f} beyond 15m")
        c3.metric("15-Min Walk (Primary Care)", f"{w15_p['pct_within']:.1f}%", f"{w15_p['pop_beyond']:,.0f} beyond 15m")
        c4.metric("Evaluated 100m Cells", "50,390", "WorldPop 2025")

        st.divider()
        col_a, col_b = st.columns(2)

        with col_a:
            st.subheader("📈 Population Coverage by Travel-Time Threshold")
            thresh_df["Series"] = thresh_df["mode"] + " → " + thresh_df["target"]
            fig_cov = px.line(
                thresh_df,
                x="threshold_min",
                y="pct_within",
                color="Series",
                markers=True,
                color_discrete_sequence=["#0D9488", "#06B6D4", "#F97316", "#FB7185"],
                labels={"threshold_min": "Travel Time Threshold (Minutes)", "pct_within": "% of PMC Population Covered"},
            )
            fig_cov.update_layout(height=400, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_cov, width="stretch")

        with col_b:
            st.subheader("🚶 Ward Population Beyond 15-Min Walk (Primary Care)")
            if "pop_beyond_15m_walk_prim" in table_df.columns:
                top_beyond = table_df.sort_values("pop_beyond_15m_walk_prim", ascending=False).head(15).copy()
                top_beyond["Ward"] = "Ward " + top_beyond["ward_id"].astype(str)
                fig_b = px.bar(
                    top_beyond,
                    x="pop_beyond_15m_walk_prim",
                    y="Ward",
                    orientation="h",
                    color="priority_tier",
                    color_discrete_map={"High Priority": "#FB7185", "Medium Priority": "#F59E0B", "Low Priority": "#10B981"},
                    labels={"pop_beyond_15m_walk_prim": "Residents >15 Min Walk", "Ward": ""},
                )
                fig_b.update_layout(height=400, yaxis=dict(autorange="reversed"), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_b, width="stretch")


# -------------------------------------------------------------
# 4. UNDERSERVED AREAS & LOCATION OPTIMISATION
# -------------------------------------------------------------
elif page == "🚨 Underserved Areas & Optimisation":
    st.header("🚨 Underserved Areas & Healthcare Location Optimisation (MCLP)")
    st.write(
        "Using the **Maximal Covering Location Problem (MCLP)** on the walking street network, "
        "we identify the **Top 10 optimal sites** for new primary healthcare facilities to cover residents currently >15 minutes walk away."
    )

    if opt_df.empty or grid500_df.empty:
        st.warning("Optimisation outputs not found.")
    else:
        o1, o2, o3 = st.columns(3)
        o1.metric("Total Underserved (>15m Walk)", "670,998", "21,337 grid cells")
        o2.metric("Optimal Sites Identified", f"{len(opt_df)}", "Greedy MCLP")
        o3.metric("Population Newly Covered", f"{opt_df['cumulative_covered_pop'].iloc[-1]:,.0f}", f"{opt_df['pct_underserved_recovered'].iloc[-1]:.2f}% recovered")

        m_col, c_col = st.columns([1.3, 1])
        with m_col:
            st.subheader("🗺️ Underserved 500 m Hotspots & Top 10 Optimal Sites")
            m_opt = folium.Map(location=[18.5204, 73.8567], zoom_start=11, tiles="OpenStreetMap")

            folium.GeoJson(
                wards_gdf,
                name="PMC Wards",
                style_function=lambda x: {"fillColor": "#E2E8F0", "color": "#475569", "weight": 1, "fillOpacity": 0.2},
            ).add_to(m_opt)

            for _, g in grid500_df.head(250).iterrows():
                folium.CircleMarker(
                    location=[g["lat"], g["lon"]],
                    radius=max(3, min(10, g["underserved_pop"] / 600)),
                    color="#FB7185",
                    fill=True,
                    fill_opacity=0.45,
                    tooltip=f"Ward {int(g['ward_id'])}: {g['underserved_pop']:,.0f} residents >15m walk",
                ).add_to(m_opt)

            for _, s in opt_df.iterrows():
                folium.Marker(
                    location=[s["lat"], s["lon"]],
                    icon=folium.Icon(color="green", icon="plus", prefix="fa"),
                    tooltip=f"Rank #{int(s['site_rank'])} Optimal Site (Ward {int(s['ward_id'])}) — Covers +{s['newly_covered_pop']:,.0f} residents",
                ).add_to(m_opt)

            st_folium(m_opt, width="100%", height=480)

        with c_col:
            st.subheader("📈 Cumulative Coverage Gain")
            fig_gain = px.area(
                opt_df,
                x="site_rank",
                y="cumulative_covered_pop",
                markers=True,
                color_discrete_sequence=["#0D9488"],
                labels={"site_rank": "Number of New Facilities Built", "cumulative_covered_pop": "Newly Covered Residents"},
            )
            fig_gain.update_layout(height=250, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_gain, width="stretch")

            st.dataframe(
                opt_df[["site_rank", "ward_id", "newly_covered_pop", "pct_underserved_recovered"]],
                height=230,
                width="stretch",
            )


# -------------------------------------------------------------
# 5. WARD EXPLORER & ROUTING
# -------------------------------------------------------------
elif page == "🔍 Ward Explorer & Routing":
    st.header("🔍 Ward-Level Deep Dive & Route Explorer")

    selected_ward_id = st.selectbox(
        "Select Ward to Inspect (adds to your Explorer Passport!)",
        options=sorted(table_df["ward_id"].unique()),
        format_func=lambda x: f"Ward {x} (Rank #{int(table_df.loc[table_df['ward_id'] == x, 'HAI_rank'].values[0])} | {table_df.loc[table_df['ward_id'] == x, 'priority_tier'].values[0]})",
    )
    st.session_state.explored_wards.add(int(selected_ward_id))

    w_row = table_df[table_df["ward_id"] == selected_ward_id].iloc[0]
    w_geom = wards_gdf[wards_gdf["ward_id"] == selected_ward_id].iloc[0].geometry
    w_routes = routes_gdf[routes_gdf["ward_id"] == selected_ward_id]
    w_facs = fac_primary[fac_primary["ward_id"] == selected_ward_id]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("HAI Score", f"{w_row['HAI_score_100']:.1f} / 100", f"Rank #{int(w_row['HAI_rank'])}")
    c2.metric("E2SFCA Score", f"{w_row.get('e2sfca_score_100', 0.0):.1f} / 100", f"Rank #{int(w_row.get('e2sfca_rank', 0))}")
    c3.metric("15-Min Walk (Primary)", f"{w_row.get('pct_pop_within_15m_walk_prim', 0.0):.1f}%", f"{w_row.get('pop_beyond_15m_walk_prim', 0.0):,.0f} beyond 15m")
    c4.metric("Priority Tier", w_row["priority_tier"], w_row["spatial_cluster"])

    col_d, col_m = st.columns([1, 1.15])
    with col_d:
        st.subheader("🏥 Local Supply & Road Network Routing")
        st.markdown(f"""
        - **Population (WorldPop):** `{w_row['pop_area_weighted']:,.0f}` (`{w_row['density_per_km2']:,.0f}/km²`)
        - **Active Facilities in Ward:** `{int(w_row['count_total_facilities'])}` (`{int(w_row['count_hospitals'])}` hospitals, `{int(w_row['count_clinics'])}` clinics)
        - **Nearest Hospital:** `{w_row.get('nearest_hospital_name', 'N/A')}` (`{w_row.get('nearest_hospital_dist_km', 0):.2f} km`, `{w_row.get('nearest_hospital_time_min', 0):.1f} min` drive)
        - **Nearest Clinic:** `{w_row.get('nearest_clinic_name', 'N/A')}` (`{w_row.get('nearest_clinic_dist_km', 0):.2f} km`, `{w_row.get('nearest_clinic_time_min', 0):.1f} min` drive)
        - **Pop-Weighted Mean Walk to Hospital:** `{w_row.get('pop_w_mean_walk_hosp_min', 0):.1f} min`
        """)

    with col_m:
        centroid = w_geom.centroid
        m_ward = folium.Map(location=[centroid.y, centroid.x], zoom_start=13, tiles="OpenStreetMap")
        folium.GeoJson(w_geom, style_function=lambda x: {"color": "#0F172A", "weight": 2.5, "fillColor": "#0D9488", "fillOpacity": 0.22}).add_to(m_ward)
        for _, rt in w_routes.iterrows():
            c = "#F97316" if rt["target_type"] == "hospital" else "#0D9488"
            folium.GeoJson(rt.geometry, tooltip=f"{rt['facility_name']} ({rt['distance_km']} km)", style_function=lambda x, col=c: {"color": col, "weight": 4.5, "opacity": 0.9}).add_to(m_ward)
        for _, fc in w_facs.iterrows():
            folium.CircleMarker(location=[fc["representative_lat"], fc["representative_lon"]], radius=5, color="#0891B2", fill=True, fill_opacity=0.9, tooltip=fc["display_name"]).add_to(m_ward)
        st_folium(m_ward, width="100%", height=380)


# -------------------------------------------------------------
# 6. WARD COMPARISON MATRIX
# -------------------------------------------------------------
elif page == "⚖️ Ward Comparison Matrix":
    st.header("⚖️ Multi-Ward Comparative Analysis")
    selected_wards = st.multiselect("Select 2 to 4 Wards", options=sorted(table_df["ward_id"].unique()), default=[25, 40, 12, 41])

    if len(selected_wards) < 2:
        st.warning("Select at least 2 wards to compare.")
    else:
        comp_df = table_df[table_df["ward_id"].isin(selected_wards)].copy()
        cols = st.columns(len(selected_wards))
        for idx, wid in enumerate(selected_wards):
            row = comp_df[comp_df["ward_id"] == wid].iloc[0]
            with cols[idx]:
                st.markdown(f"### Ward {wid}")
                st.metric("HAI Score", f"{row['HAI_score_100']:.1f}", f"Rank #{int(row['HAI_rank'])}")
                st.metric("15m Walk (Prim)", f"{row.get('pct_pop_within_15m_walk_prim', 0):.1f}%")
                st.metric("Hospital Dist", f"{row['nearest_hospital_dist_km']:.2f} km")

        comp_df["Ward"] = "Ward " + comp_df["ward_id"].astype(str)
        fig_bar = px.bar(
            comp_df,
            x="Ward",
            y=["HAI_score_100", "e2sfca_score_100", "pct_pop_within_15m_walk_prim"],
            barmode="group",
            color_discrete_sequence=["#0D9488", "#06B6D4", "#10B981"],
            title="HAI vs. E2SFCA vs. 15-Min Walk Primary Coverage (%)",
        )
        fig_bar.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_bar, width="stretch")


# -------------------------------------------------------------
# 7. HEALTHCARE DIRECTORY
# -------------------------------------------------------------
elif page == "🏥 Healthcare Directory":
    st.header("🏥 Pune Healthcare Facilities Directory")
    f1, f2, f3 = st.columns(3)
    with f1:
        cat_filter = st.multiselect("Facility Category", options=sorted(fac_primary["facility_category"].dropna().unique()), default=["hospital", "clinic"])
    with f2:
        ward_filter = st.selectbox("Ward", options=["All Wards"] + sorted(fac_primary["ward_id"].dropna().unique().astype(int).tolist()))
    with f3:
        search_q = st.text_input("Search Name", placeholder="e.g. Sassoon, Sahyadri, Clinic...")

    filtered = fac_primary.copy()
    if cat_filter:
        filtered = filtered[filtered["facility_category"].isin(cat_filter)]
    if ward_filter != "All Wards":
        filtered = filtered[filtered["ward_id"] == ward_filter]
    if search_q:
        filtered = filtered[filtered["display_name"].str.contains(search_q, case=False, na=False)]

    st.write(f"Showing **{len(filtered)}** matching facilities:")
    m_dir = folium.Map(location=[18.5204, 73.8567], zoom_start=11, tiles="OpenStreetMap")
    cl = plugins.MarkerCluster().add_to(m_dir)
    for _, r in filtered.head(400).iterrows():
        folium.CircleMarker(
            location=[r["representative_lat"], r["representative_lon"]],
            radius=4.5,
            color="#F97316" if r["facility_category"] == "hospital" else "#0D9488",
            fill=True,
            fill_opacity=0.85,
            tooltip=f"{r['display_name']} ({r['facility_category']})",
        ).add_to(cl)
    st_folium(m_dir, width="100%", height=400)

    cols_show = ["display_name", "facility_category", "ward_id", "representative_lat", "representative_lon", "source_key"]
    st.dataframe(filtered[cols_show], height=330, width="stretch")


# -------------------------------------------------------------
# 8. EQUITY & E2SFCA ANALYTICS
# -------------------------------------------------------------
elif page == "📈 Equity & E2SFCA Analytics":
    st.header("📈 Spatial Equity, E2SFCA & Priority Matrix")
    t1, t2, t3, t4 = st.tabs(["📉 Lorenz Curve", "🔬 E2SFCA vs. HAI", "📊 41-Ward Ranking", "📋 Priority Matrix"])

    with t1:
        lor = table_df.sort_values("facilities_per_10k").copy()
        lor["cum_pop"] = lor["pop_area_weighted"].cumsum() / lor["pop_area_weighted"].sum()
        lor["cum_fac"] = lor["count_total_facilities"].cumsum() / lor["count_total_facilities"].sum()
        fig_l = go.Figure()
        fig_l.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Equality Line", line=dict(dash="dash", color="#94A3B8")))
        fig_l.add_trace(go.Scatter(x=lor["cum_pop"], y=lor["cum_fac"], mode="lines+markers", name="Pune Distribution", line=dict(color="#0D9488", width=3)))
        fig_l.update_layout(height=420, xaxis_title="Cumulative Population", yaxis_title="Cumulative Facilities", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_l, width="stretch")

    with t2:
        if "e2sfca_score_100" in table_df.columns:
            fig_e2 = px.scatter(
                table_df,
                x="HAI_score_100",
                y="e2sfca_score_100",
                color="priority_tier",
                size="pop_area_weighted",
                hover_name="ward_id",
                color_discrete_map={"High Priority": "#FB7185", "Medium Priority": "#F59E0B", "Low Priority": "#10B981"},
                title=f"HAI vs. E2SFCA (Pearson r = {table_df['HAI_score_100'].corr(table_df['e2sfca_score_100']):.4f})",
            )
            fig_e2.add_shape(type="line", x0=0, y0=0, x1=100, y1=100, line=dict(dash="dash", color="#94A3B8"))
            fig_e2.update_layout(height=450, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_e2, width="stretch")

    with t3:
        rdf = table_df.sort_values("HAI_score_100", ascending=True).copy()
        rdf["Ward"] = "Ward " + rdf["ward_id"].astype(str)
        fig_r = px.bar(rdf, x="HAI_score_100", y="Ward", orientation="h", color="priority_tier", color_discrete_map={"High Priority": "#FB7185", "Medium Priority": "#F59E0B", "Low Priority": "#10B981"})
        fig_r.update_layout(height=820, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_r, width="stretch")

    with t4:
        p_cols = ["ward_id", "priority_tier", "planning_priority_score", "HAI_score_100", "e2sfca_score_100", "pct_pop_within_15m_walk_prim", "nearest_hospital_dist_km", "pop_area_weighted"]
        avail_cols = [c for c in p_cols if c in table_df.columns]
        st.dataframe(table_df[avail_cols].sort_values("planning_priority_score", ascending=False), height=500, width="stretch")


# -------------------------------------------------------------
# 9. WHAT-IF PLANNING SIMULATOR
# -------------------------------------------------------------
elif page == "🧪 What-If Planning Simulator":
    st.header("🧪 Interactive What-If Planning Simulator")
    st.write("Test adding new public clinics or hospitals in any ward — or apply one of the **Top 10 MCLP Optimal Sites** — to see before/after accessibility.")

    c1, c2 = st.columns([1, 1.6])
    with c1:
        target_ward = st.selectbox(
            "Target Ward",
            options=table_df.sort_values("planning_priority_score", ascending=False)["ward_id"].values,
            format_func=lambda x: f"Ward {x} ({table_df.loc[table_df['ward_id'] == x, 'priority_tier'].values[0]})",
        )
        fac_type = st.radio("Facility Type", ["Primary Health Centre / Clinic (Tier 1)", "Community Hospital (Tier 2)"])
        num_fac = st.slider("Facilities to Add", 1, 5, 1)
        if st.button("🚀 Run Scenario Simulation"):
            st.session_state.sim_runs += 1

    with c2:
        row = table_df[table_df["ward_id"] == target_ward].iloc[0]
        added_w = (1.5 if "Hospital" in fac_type else 1.0) * num_fac
        old_sup = row["supply_per_10k"]
        new_sup = old_sup + (added_w / row["pop_area_weighted"]) * 10000.0
        min_s, max_s = table_df["supply_per_10k"].min(), table_df["supply_per_10k"].max()
        new_sup_score = 100.0 * (new_sup - min_s) / (max_s - min_s)
        old_hai = row["HAI_score_100"]
        new_hai = 0.5 * new_sup_score + 0.5 * row["proximity_score_100"]

        m1, m2, m3 = st.columns(3)
        m1.metric("Before HAI", f"{old_hai:.2f}")
        m2.metric("After HAI", f"{new_hai:.2f}", f"+{new_hai - old_hai:.2f} pts")
        m3.metric("Supply / 10k", f"{new_sup:.2f}", f"+{new_sup - old_sup:.2f}")

        if not opt_df.empty and target_ward in opt_df["ward_id"].values:
            opt_match = opt_df[opt_df["ward_id"] == target_ward].iloc[0]
            st.info(
                f"📍 **MCLP Optimisation Bonus:** Ward {target_ward} contains **Optimal Site #{int(opt_match['site_rank'])}**, "
                f"capable of bringing **+{opt_match['newly_covered_pop']:,.0f} residents** within a 15-minute walk!"
            )


# -------------------------------------------------------------
# 10. GAMIFIED EXPLORER & QUIZ
# -------------------------------------------------------------
elif page == "🎮 Gamified Explorer & Quiz":
    st.header("🎮 Pune Healthcare Explorer & GeoAI Challenge")
    st.write("Learn spatial accessibility concepts, unlock achievement badges, and explore all 41 wards.")

    st.subheader("🏅 Your Achievement Badges")
    b_cols = st.columns(len(badges_status))
    for i, (title, desc, unlocked) in enumerate(badges_status):
        with b_cols[i]:
            cls = "badge-card" if unlocked else "badge-locked"
            status_txt = "✅ Unlocked" if unlocked else "🔒 Locked"
            st.markdown(f'<div class="{cls}"><b>{title}</b><br><small>{desc}</small><br><b>{status_txt}</b></div>', unsafe_allow_html=True)

    st.divider()
    st.subheader("🎓 5-Question GeoAI & Urban Health Quiz")
    q1 = st.radio("1. Which travel mode reveals that 30.8% of Pune residents lack 15-minute hospital access?", ["Driving (Free-Flow)", "Walking (4.5 km/h)"])
    q2 = st.radio("2. What does a positive Getis-Ord Gi* z-score (Hotspot) indicate?", ["Statistically significant clustering of high accessibility", "Random facility placement"])
    q3 = st.radio("3. Why does Ward 7 rank #2 in E2SFCA despite fewer internal clinics?", ["Cross-boundary catchment sharing with adjacent central wards", "Larger land area"])
    q4 = st.radio("4. What problem does MCLP (Maximal Covering Location Problem) solve?", ["Maximizing newly covered underserved population per facility", "Sorting hospital names alphabetically"])
    q5 = st.radio("5. Roughly how many underserved residents do the Top 10 MCLP sites bring within a 15-min walk?", ["~132,500 residents (19.8% of underserved)", "~5,000 residents"])

    if st.button("✅ Check Quiz Answers"):
        score = sum([
            q1 == "Walking (4.5 km/h)",
            q2 == "Statistically significant clustering of high accessibility",
            q3 == "Cross-boundary catchment sharing with adjacent central wards",
            q4 == "Maximizing newly covered underserved population per facility",
            q5 == "~132,500 residents (19.8% of underserved)",
        ])
        st.session_state.quiz_best_score = max(st.session_state.quiz_best_score, score)
        if score >= 4:
            st.balloons()
            st.success(f"🎉 Score: **{score} / 5**! You unlocked the **🎓 GeoAI Scholar** badge!")
        else:
            st.info(f"Score: **{score} / 5** — review the hints in the Methodology & Multimodal pages and try again!")


# -------------------------------------------------------------
# 11. METHODOLOGY & ABOUT
# -------------------------------------------------------------
else:
    st.header("📖 Methodology, Data Sources & About")
    st.markdown("""
    ### 1. Research Framework
    - **Title:** GeoAI-Based Assessment of Urban Healthcare Accessibility and Decision Support System for Pune Municipal Corporation Using GIS and Network Analysis.
    - **Author:** Isha Rambhal (MSc Research Project).
    - **Primary Boundary:** PMC 2025 Electoral Wards (41 Prabhags, 479.94 km²).

    ### 2. Analytical Methods
    - **100 m Population-Weighted Multimodal Routing:** Evaluates **50,390 WorldPop 2025 cells** along directed driving and undirected walking (`4.5 km/h`) road networks (`41,350` nodes, `94,351` edges).
    - **Enhanced 2SFCA (E2SFCA):** 30-minute Gaussian road-network catchment ($r = 0.7141, \\rho = 0.7382$ vs. HAI).
    - **Maximal Covering Location Problem (MCLP):** Greedy road-network optimisation identifying the Top 10 optimal sites for new primary care centres.
    - **Spatial Statistics:** Global Moran's I (`0.4661`, $p = 0.0010$) and Local Getis-Ord $G_i^*$ (7 Hotspots, 12 Coldspots).

    ### 3. Data Sources & Attribution
    - **Boundaries:** OpenCity PMC 2025 Electoral Wards.
    - **Population:** WorldPop India 2025 (100 m gridded population).
    - **Road Network & Facilities:** © OpenStreetMap contributors (ODbL).
    """)

st.divider()
st.caption("PMC Healthcare Accessibility GeoAI DSS • Designed for Desktop, Tablet & Mobile")
