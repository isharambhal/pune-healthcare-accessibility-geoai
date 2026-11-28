"""Pune Municipal Corporation (PMC) - GeoAI Healthcare Accessibility Decision Support System (DSS).

MSc Research Project Application
Author: Isha Rambhal
Design Theme: Modern Minimal Geospatial Dashboard (Soft Sage Green, Muted Teal, Warm Cream & Slate)
Stack: Streamlit, GeoPandas, Folium, Plotly, OSMnx, PySAL/ESDA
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

# Page configuration
st.set_page_config(
    page_title="PMC Healthcare Accessibility GeoAI DSS",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling (Soft Sage Green, Muted Teal, Warm Cream & Slate)
st.markdown("""
<style>
    /* Main Background & Clean Typography */
    .stApp {
        background-color: #FAFAF7;
        color: #24333C;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }

    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #F0F4F1 !important;
        border-right: 1px solid #DCE4DE;
    }

    /* Metric Card Styling */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E1E8E4;
        border-radius: 12px;
        padding: 14px 18px;
        box-shadow: 0 2px 8px rgba(42, 66, 54, 0.04);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 14px rgba(42, 66, 54, 0.08);
    }
    div[data-testid="stMetric"] label {
        color: #556B60 !important;
        font-weight: 600;
        font-size: 0.85rem;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #2A4840 !important;
        font-weight: 700;
        font-size: 1.6rem;
    }

    /* Custom Header Cards */
    .hero-card {
        background: linear-gradient(135deg, #E6EFE9 0%, #DCE8E2 100%);
        border: 1px solid #C8DCD1;
        border-radius: 14px;
        padding: 22px 28px;
        margin-bottom: 24px;
    }
    .hero-title {
        color: #1F3830;
        font-size: 1.85rem;
        font-weight: 700;
        margin-bottom: 6px;
    }
    .hero-subtitle {
        color: #4A6357;
        font-size: 1.05rem;
        margin-bottom: 0px;
    }

    /* Section Cards */
    .content-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8E4;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 20px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.03);
    }

    /* Buttons */
    .stButton>button {
        background-color: #4A7C82;
        color: white;
        border-radius: 8px;
        border: none;
        padding: 8px 18px;
        font-weight: 600;
        transition: background-color 0.2s ease;
    }
    .stButton>button:hover {
        background-color: #365C61;
        color: white;
    }

    /* Map Responsive Sizing */
    iframe {
        width: 100% !important;
        border-radius: 12px;
        border: 1px solid #DDE4E0;
    }
</style>
""", unsafe_allow_html=True)

PROJECT_DIR = Path(__file__).resolve().parent

DATA_ACCESSIBILITY_GPKG = PROJECT_DIR / "data/processed/accessibility/ward_healthcare_accessibility_index.gpkg"
DATA_ACCESSIBILITY_CSV = PROJECT_DIR / "data/processed/accessibility/ward_healthcare_accessibility_index.csv"
DATA_2SFCA_CSV = PROJECT_DIR / "data/processed/accessibility/ward_2sfca_accessibility.csv"
DATA_ROUTES_GPKG = PROJECT_DIR / "data/processed/routing/ward_nearest_facility_routes.gpkg"
DATA_FACILITIES_GPKG = PROJECT_DIR / "data/processed/healthcare/healthcare_inventory_clean.gpkg"
DATA_ROUTING_CSV = PROJECT_DIR / "data/processed/routing/ward_healthcare_accessibility_distances.csv"


@st.cache_data
def load_data():
    """Load precomputed accessibility indices, E2SFCA scores, routes, and facility data."""
    wards_gdf = gpd.read_file(DATA_ACCESSIBILITY_GPKG)
    table_df = pd.read_csv(DATA_ACCESSIBILITY_CSV)
    routes_gdf = gpd.read_file(DATA_ROUTES_GPKG)
    fac_gdf = gpd.read_file(DATA_FACILITIES_GPKG)
    fac_primary = fac_gdf[fac_gdf["is_primary_facility"]].copy()

    # Defensive check: ensure nearest facility names are merged
    if DATA_ROUTING_CSV.exists() and "nearest_hospital_name" not in table_df.columns:
        r_df = pd.read_csv(DATA_ROUTING_CSV)
        cols_to_merge = [c for c in ["ward_id", "nearest_hospital_name", "nearest_clinic_name"] if c in r_df.columns]
        table_df = table_df.merge(r_df[cols_to_merge], on="ward_id", how="left")

    # Merge Enhanced 2SFCA (E2SFCA) scores if available
    if DATA_2SFCA_CSV.exists():
        e2_df = pd.read_csv(DATA_2SFCA_CSV)[
            ["ward_id", "e2sfca_all_per_10k", "e2sfca_hosp_per_10k", "e2sfca_score_100", "e2sfca_rank"]
        ]
        table_df = table_df.merge(e2_df, on="ward_id", how="left")
        wards_gdf = wards_gdf.merge(e2_df, on="ward_id", how="left")

    return wards_gdf, table_df, routes_gdf, fac_primary


# Load cached datasets
wards_gdf, table_df, routes_gdf, fac_primary = load_data()

# Sidebar Navigation
with st.sidebar:
    st.markdown("### 🏥 PMC GeoAI DSS")
    st.markdown("*Urban Healthcare Accessibility*")
    st.caption("Pune Municipal Corporation (2025 Extent)")
    st.divider()

    page = st.radio(
        "Navigation Menu",
        [
            "🏠 Overview & Dashboard",
            "🗺️ Spatial Maps & Hotspots",
            "🔍 Ward Explorer & Routing",
            "⚖️ Ward Comparison Matrix",
            "🏥 Healthcare Directory",
            "📈 Inequality Analytics",
            "📋 Municipal Priority Matrix",
            "🧪 'What-If' Simulator",
            "📖 Methodology & Research"
        ],
        index=0
    )

    st.divider()
    st.markdown("#### 📌 Key Project Metrics")
    st.markdown(f"- **Wards:** `41 Electoral Prabhags`")
    st.markdown(f"- **Area:** `479.94 km²`")
    st.markdown(f"- **Population:** `{table_df['pop_area_weighted'].sum():,.0f}`")
    st.markdown(f"- **Active Facilities:** `{len(fac_primary):,}`")
    st.markdown(f"- **Moran's I:** `0.4661 (p = 0.001)`")
    st.markdown(f"- **Network Routes:** `100% Solved`")
    st.caption("Developed by Isha Rambhal | MSc Project")


# -------------------------------------------------------------
# PAGE 1: OVERVIEW & DASHBOARD
# -------------------------------------------------------------
if page == "🏠 Overview & Dashboard":
    st.markdown("""
    <div class="hero-card">
        <div class="hero-title">🏥 Pune Healthcare Accessibility Decision Support System</div>
        <div class="hero-subtitle">GeoAI-Based Assessment of Spatial Disparities & Planning Prioritization for Pune Municipal Corporation (PMC)</div>
    </div>
    """, unsafe_allow_html=True)

    # Headline KPI Cards
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Electoral Wards", "41", "100% Evaluated")
    k2.metric("Total Population", f"{table_df['pop_area_weighted'].sum():,.0f}", "WorldPop 2025")
    k3.metric("Primary Facilities", f"{len(fac_primary):,}", "100% Deduplicated")
    k4.metric("Avg Hospital Distance", f"{table_df['nearest_hospital_dist_km'].mean():.2f} km", "Road Network")
    k5.metric("Spatial Clustering", "Moran's I: 0.47", "p < 0.001 (Clustered)")

    st.write("")
    c_left, c_right = st.columns([1.1, 0.9])

    with c_left:
        st.markdown("### 📌 Executive Research Summary")
        st.markdown("""
        This research provides a quantitative, spatial assessment of urban healthcare accessibility inequalities across the **41 newly delimited electoral wards of Pune Municipal Corporation (2025 boundary)**.
        
        Using **OpenStreetMap network topology**, **WorldPop high-resolution gridded population**, and **GeoAI spatial statistics**, this platform addresses key urban planning questions:
        - **Where are healthcare facilities concentrated?** Dense historical core wards (Peths) vs. expansive peri-urban fringes.
        - **How far must residents travel?** Shortest driving distances & travel times over 94,351 road edges.
        - **Which wards need urgent intervention?** Identification of statistically significant coldspots and 14 high-priority underserved wards.
        """)

    with c_right:
        st.markdown("### 🏥 Facility Distribution by Tier")
        cat_counts = fac_primary["facility_category"].value_counts().reset_index()
        cat_counts.columns = ["Category", "Count"]

        fig_pie = px.pie(
            cat_counts.head(6),
            values="Count",
            names="Category",
            hole=0.45,
            color_discrete_sequence=["#4A7C82", "#7D9D8B", "#B5C99A", "#97A97C", "#87986A", "#CBD5C0"]
        )
        fig_pie.update_layout(
            margin=dict(l=10, r=10, t=10, b=10),
            height=260,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(fig_pie, width="stretch")

    st.divider()

    # Three Quick Summary Cards
    q1, q2, q3 = st.columns(3)
    with q1:
        st.markdown("#### 🌟 Top Accessible Hub")
        st.info("**Ward 25 (Shivajinagar / Core):** Ranked #1 with an HAI score of `97.7 / 100`. Nearest hospital is only `0.11 km` away.")
    with q2:
        st.markdown("#### ⚠️ Most Underserved")
        st.error("**Ward 40 & Ward 41 (Outer Ring):** Highest planning priority. Nearest hospital travel distance exceeds `3.4 km` with sparse clinic availability.")
    with q3:
        st.markdown("#### 🎯 Decision Support")
        st.success("**14 High-Priority Wards** identified for immediate capital allocation of primary health centres and municipal dispensaries.")


# -------------------------------------------------------------
# PAGE 2: SPATIAL MAPS & HOTSPOTS
# -------------------------------------------------------------
elif page == "🗺️ Spatial Maps & Hotspots":
    st.header("🗺️ Interactive Spatial Accessibility & Hotspot Analysis")
    st.write(
        "Explore spatial inequality across Pune. Toggle between the **Composite Healthcare Accessibility Index (HAI)**, "
        "**Getis-Ord Gi* Spatial Hotspots**, and **Planning Priority Tiers**."
    )

    ctrl_col, map_col = st.columns([1, 3.2])

    with ctrl_col:
        st.subheader("Map Layer Selection")
        map_theme = st.selectbox(
            "Select Thematic Layer",
            [
                "Composite Accessibility (HAI 0-100)",
                "Enhanced 2SFCA (E2SFCA 0-100)",
                "Getis-Ord Gi* Hotspots & Coldspots",
                "Planning Priority Tiers"
            ]
        )

        st.divider()
        st.markdown("#### Overlays")
        show_facilities = st.checkbox("Show Healthcare Facilities (Points)", value=False)
        show_routes = st.checkbox("Show Nearest Hospital Routes (Lines)", value=False)

        st.caption("ℹ️ Click any ward polygon on the map to view instant popups with detailed travel times and accessibility rankings.")

    with map_col:
        pune_center = [18.5204, 73.8567]
        m = folium.Map(location=pune_center, zoom_start=11, tiles="OpenStreetMap")

        # Dynamic Color Logic
        if map_theme == "Composite Accessibility (HAI 0-100)":
            def style_fn(feature):
                s = feature["properties"]["HAI_score_100"]
                c = "#2B83BA" if s >= 75 else "#ABDDA4" if s >= 55 else "#FDAE61" if s >= 35 else "#D7191C"
                return {"fillColor": c, "color": "#333333", "weight": 1.2, "fillOpacity": 0.72}

        elif map_theme == "Enhanced 2SFCA (E2SFCA 0-100)":
            def style_fn(feature):
                s = feature["properties"].get("e2sfca_score_100", 0.0) or 0.0
                c = "#2B83BA" if s >= 75 else "#ABDDA4" if s >= 55 else "#FDAE61" if s >= 35 else "#D7191C"
                return {"fillColor": c, "color": "#333333", "weight": 1.2, "fillOpacity": 0.72}

        elif map_theme == "Getis-Ord Gi* Hotspots & Coldspots":
            def style_fn(feature):
                cl = feature["properties"]["spatial_cluster"]
                c = "#D7191C" if "Hotspot" in cl else "#2B83BA" if "Coldspot" in cl else "#DCE2DE"
                return {"fillColor": c, "color": "#333333", "weight": 1.2, "fillOpacity": 0.72}

        else:  # Planning Priority Tiers
            def style_fn(feature):
                t = feature["properties"]["priority_tier"]
                c = "#D7191C" if t == "High Priority" else "#FDAE61" if t == "Medium Priority" else "#2B83BA"
                return {"fillColor": c, "color": "#333333", "weight": 1.2, "fillOpacity": 0.72}

        folium.GeoJson(
            wards_gdf,
            name="PMC Wards",
            style_function=style_fn,
            tooltip=folium.GeoJsonTooltip(
                fields=["ward_id", "HAI_score_100", "HAI_rank", "spatial_cluster", "priority_tier", "nearest_hospital_dist_km"],
                aliases=["Ward ID:", "HAI Score (0-100):", "City Rank:", "Spatial Cluster:", "Priority Tier:", "Nearest Hospital (km):"],
                localize=True
            )
        ).add_to(m)

        # Route Overlay
        if show_routes:
            hosp_routes = routes_gdf[routes_gdf["target_type"] == "hospital"]
            folium.GeoJson(
                hosp_routes,
                name="Hospital Routes",
                style_function=lambda x: {"color": "#D7191C", "weight": 2.5, "opacity": 0.8}
            ).add_to(m)

        # Facilities Overlay
        if show_facilities:
            marker_cluster = plugins.MarkerCluster(name="Healthcare Sites").add_to(m)
            for _, r in fac_primary.head(300).iterrows():
                col = "#D7191C" if r["facility_category"] == "hospital" else "#4A7C82"
                folium.CircleMarker(
                    location=[r["representative_lat"], r["representative_lon"]],
                    radius=4,
                    color=col,
                    fill=True,
                    fill_opacity=0.8,
                    popup=f"<b>{r['display_name']}</b><br>Type: {r['facility_category']}"
                ).add_to(marker_cluster)

        folium.LayerControl().add_to(m)
        st_folium(m, width="100%", height=560)


# -------------------------------------------------------------
# PAGE 3: WARD EXPLORER & ROUTING
# -------------------------------------------------------------
elif page == "🔍 Ward Explorer & Routing":
    st.header("🔍 Ward-Level Deep Dive & Route Visualization")

    selected_ward_id = st.selectbox(
        "Select Ward to Inspect",
        options=sorted(table_df["ward_id"].unique()),
        format_func=lambda x: f"Ward {x} (Rank #{table_df.loc[table_df['ward_id'] == x, 'HAI_rank'].values[0]} | Priority: {table_df.loc[table_df['ward_id'] == x, 'priority_tier'].values[0]})"
    )

    w_row = table_df[table_df["ward_id"] == selected_ward_id].iloc[0]
    w_geom = wards_gdf[wards_gdf["ward_id"] == selected_ward_id].iloc[0].geometry
    w_routes = routes_gdf[routes_gdf["ward_id"] == selected_ward_id]
    w_facs = fac_primary[fac_primary["ward_id"] == selected_ward_id]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Accessibility Score (HAI)", f"{w_row['HAI_score_100']:.1f} / 100", f"Rank #{int(w_row['HAI_rank'])}")
    c2.metric("Planning Priority Tier", w_row["priority_tier"], f"Score: {w_row['planning_priority_score']:.1f}")
    c3.metric("Ward Population", f"{w_row['pop_area_weighted']:,.0f}", f"Density: {w_row['density_per_km2']:,.0f}/km²")
    c4.metric("Spatial Hotspot Status", w_row["spatial_cluster"])

    st.write("")
    col_d, col_m = st.columns([1, 1.1])

    with col_d:
        st.subheader("🏥 Local Healthcare Profile")
        st.markdown(f"""
        - **Total Active Facilities in Ward:** `{int(w_row['count_total_facilities'])}` sites
          - **Hospitals:** `{int(w_row['count_hospitals'])}`
          - **Primary Clinics / Doctors:** `{int(w_row['count_clinics'])}`
          - **Support Services (Pharmacies/Labs):** `{int(w_row['count_support_services'])}`
        - **Facilities per 10,000 residents:** `{w_row['facilities_per_10k']:.2f}` (City avg: `4.63`)
        
        #### 🚗 Closest Facility Road Network Routing:
        - **Nearest Hospital:** `{w_row.get('nearest_hospital_name', 'Identified Hospital')}`
          - Driving Distance: **`{w_row.get('nearest_hospital_dist_km', 0.0):.2f} km`**
          - Travel Time: **`{w_row.get('nearest_hospital_time_min', 0.0):.1f} min`**
        - **Nearest Clinic:** `{w_row.get('nearest_clinic_name', 'Identified Clinic')}`
          - Driving Distance: **`{w_row.get('nearest_clinic_dist_km', 0.0):.2f} km`**
          - Travel Time: **`{w_row.get('nearest_clinic_time_min', 0.0):.1f} min`**
        """)

    with col_m:
        st.subheader("🗺️ Ward Boundary & Nearest Driving Routes")
        centroid = w_geom.centroid
        m_ward = folium.Map(location=[centroid.y, centroid.x], zoom_start=13, tiles="OpenStreetMap")

        folium.GeoJson(
            w_geom,
            name="Ward Boundary",
            style_function=lambda x: {"color": "#24333C", "weight": 2.5, "fillColor": "#7D9D8B", "fillOpacity": 0.25}
        ).add_to(m_ward)

        for _, rt in w_routes.iterrows():
            c = "#D7191C" if rt["target_type"] == "hospital" else "#4A7C82"
            folium.GeoJson(
                rt.geometry,
                tooltip=f"Route to {rt['target_type'].title()}: {rt['facility_name']} ({rt['distance_km']} km)",
                style_function=lambda x, col=c: {"color": col, "weight": 4.5, "opacity": 0.9}
            ).add_to(m_ward)

        for _, fc in w_facs.iterrows():
            folium.CircleMarker(
                location=[fc["representative_lat"], fc["representative_lon"]],
                radius=5,
                color="#D7191C" if fc["facility_category"] == "hospital" else "#4A7C82",
                fill=True,
                fill_opacity=0.9,
                tooltip=f"{fc['display_name']} ({fc['facility_category']})"
            ).add_to(m_ward)

        st_folium(m_ward, width="100%", height=400)


# -------------------------------------------------------------
# PAGE 4: WARD COMPARISON MATRIX
# -------------------------------------------------------------
elif page == "⚖️ Ward Comparison Matrix":
    st.header("⚖️ Multi-Ward Comparative Analysis")
    st.write(
        "Compare 2 to 4 wards side-by-side across key demographics, healthcare supply, and road network travel times."
    )

    selected_wards = st.multiselect(
        "Select Wards to Compare",
        options=sorted(table_df["ward_id"].unique()),
        default=[25, 40, 12, 41]
    )

    if len(selected_wards) < 2:
        st.warning("Please select at least 2 wards to view comparison.")
    else:
        comp_df = table_df[table_df["ward_id"].isin(selected_wards)].copy()

        # Side-by-side metric columns
        cols = st.columns(len(selected_wards))
        for idx, wid in enumerate(selected_wards):
            row = comp_df[comp_df["ward_id"] == wid].iloc[0]
            with cols[idx]:
                st.markdown(f"### Ward {wid}")
                st.metric("HAI Score", f"{row['HAI_score_100']:.1f}", f"Rank #{int(row['HAI_rank'])}")
                st.metric("Priority Tier", row["priority_tier"])
                st.metric("Population", f"{row['pop_area_weighted']:,.0f}")
                st.metric("Hospital Dist", f"{row['nearest_hospital_dist_km']:.2f} km")
                st.metric("Clinics Count", f"{int(row['count_clinics'])}")

        st.divider()

        # Comparative Bar Charts
        st.subheader("📊 Comparative Radar / Bar Comparison")
        comp_metrics = comp_df[["ward_id", "HAI_score_100", "supply_per_10k", "nearest_hospital_dist_km", "nearest_clinic_dist_km"]].copy()
        comp_metrics["ward_label"] = comp_metrics["ward_id"].apply(lambda x: f"Ward {x}")

        fig_bar = px.bar(
            comp_metrics,
            x="ward_label",
            y=["HAI_score_100", "supply_per_10k"],
            barmode="group",
            title="Healthcare Accessibility Index vs. Supply Ratio",
            color_discrete_sequence=["#4A7C82", "#7D9D8B"]
        )
        fig_bar.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_bar, width="stretch")


# -------------------------------------------------------------
# PAGE 5: HEALTHCARE DIRECTORY
# -------------------------------------------------------------
elif page == "🏥 Healthcare Directory":
    st.header("🏥 Healthcare Facilities Directory")
    st.write("Browse and filter all **1,221 verified primary healthcare facilities** across Pune Municipal Corporation.")

    f_col1, f_col2, f_col3 = st.columns(3)
    with f_col1:
        cat_filter = st.multiselect(
            "Filter by Facility Category",
            options=sorted(fac_primary["facility_category"].dropna().unique()),
            default=["hospital", "clinic"]
        )
    with f_col2:
        ward_filter = st.selectbox(
            "Filter by Ward",
            options=["All Wards"] + sorted(fac_primary["ward_id"].dropna().unique().astype(int).tolist())
        )
    with f_col3:
        search_query = st.text_input("Search by Name", placeholder="e.g. Sassoon, Apollo, Clinic...")

    filtered_fac = fac_primary.copy()
    if cat_filter:
        filtered_fac = filtered_fac[filtered_fac["facility_category"].isin(cat_filter)]
    if ward_filter != "All Wards":
        filtered_fac = filtered_fac[filtered_fac["ward_id"] == ward_filter]
    if search_query:
        filtered_fac = filtered_fac[filtered_fac["display_name"].str.contains(search_query, case=False, na=False)]

    st.write(f"Showing **{len(filtered_fac)}** matching facilities:")

    # Map of filtered facilities
    m_dir = folium.Map(location=[18.5204, 73.8567], zoom_start=11, tiles="OpenStreetMap")
    cluster = plugins.MarkerCluster(name="Filtered Facilities").add_to(m_dir)

    for _, r in filtered_fac.head(400).iterrows():
        col = "#D7191C" if r["facility_category"] == "hospital" else "#4A7C82"
        folium.CircleMarker(
            location=[r["representative_lat"], r["representative_lon"]],
            radius=4.5,
            color=col,
            fill=True,
            fill_opacity=0.85,
            tooltip=f"<b>{r['display_name']}</b><br>Type: {r['facility_category']}<br>Ward: {r['ward_id']}"
        ).add_to(cluster)

    st_folium(m_dir, width="100%", height=420)

    # Table View
    cols_to_show = ["display_name", "facility_category", "ward_id", "representative_lat", "representative_lon", "source_key"]
    st.dataframe(filtered_fac[cols_to_show].rename(columns={
        "display_name": "Facility Name",
        "facility_category": "Category",
        "ward_id": "Ward ID",
        "representative_lat": "Latitude",
        "representative_lon": "Longitude"
    }), height=350, width="stretch")

    csv_data = filtered_fac[cols_to_show].to_csv(index=False).encode("utf-8")
    st.download_button("📥 Download Filtered Facilities (CSV)", data=csv_data, file_name="pune_filtered_healthcare.csv", mime="text/csv")


# -------------------------------------------------------------
# PAGE 6: INEQUALITY ANALYTICS
# -------------------------------------------------------------
elif page == "📈 Inequality Analytics":
    st.header("📈 Spatial Inequality & Population Analytics")
    st.write("Quantitative assessment of healthcare distribution equality across Pune Municipal Corporation.")

    tab_lorenz, tab_scatter, tab_rank, tab_e2sfca = st.tabs([
        "📉 Lorenz Inequality Curve",
        "🔍 Distance vs. Population",
        "📊 Full 41-Ward Ranking",
        "🔬 E2SFCA vs. HAI Comparison"
    ])

    with tab_lorenz:
        st.subheader("Lorenz Curve of Healthcare Distribution")
        st.markdown(
            "The Lorenz curve plots cumulative population against cumulative healthcare facilities. "
            "The further the curve bows away from the 45° equality diagonal, the greater the spatial inequality."
        )

        lorenz_df = table_df.sort_values("facilities_per_10k").copy()
        lorenz_df["cum_pop"] = lorenz_df["pop_area_weighted"].cumsum() / lorenz_df["pop_area_weighted"].sum()
        lorenz_df["cum_fac"] = lorenz_df["count_total_facilities"].cumsum() / lorenz_df["count_total_facilities"].sum()

        fig_lor = go.Figure()
        fig_lor.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Perfect Equality Line", line=dict(dash="dash", color="#7D9D8B")))
        fig_lor.add_trace(go.Scatter(x=lorenz_df["cum_pop"], y=lorenz_df["cum_fac"], mode="lines+markers", name="Pune Healthcare Distribution", line=dict(color="#4A7C82", width=3)))

        fig_lor.update_layout(
            xaxis_title="Cumulative Share of Population",
            yaxis_title="Cumulative Share of Healthcare Facilities",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=450
        )
        st.plotly_chart(fig_lor, width="stretch")

    with tab_scatter:
        st.subheader("Driving Distance to Hospital vs. Population Density")
        fig_scat = px.scatter(
            table_df,
            x="density_per_km2",
            y="nearest_hospital_dist_km",
            size="pop_area_weighted",
            color="priority_tier",
            hover_name="ward_id",
            hover_data=["HAI_score_100", "spatial_cluster"],
            color_discrete_map={"High Priority": "#D7191C", "Medium Priority": "#FDAE61", "Low Priority": "#4A7C82"},
            title="Hospital Network Distance vs. Ward Population Density"
        )
        fig_scat.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=480)
        st.plotly_chart(fig_scat, width="stretch")

    with tab_rank:
        st.subheader("Complete 41-Ward Healthcare Accessibility Ranking (HAI)")
        rank_df = table_df.sort_values("HAI_score_100", ascending=True).copy()
        rank_df["ward_label"] = "Ward " + rank_df["ward_id"].astype(str)
        rank_fig = px.bar(
            rank_df,
            x="HAI_score_100",
            y="ward_label",
            orientation="h",
            color="priority_tier",
            color_discrete_map={"High Priority": "#D7191C", "Medium Priority": "#FDAE61", "Low Priority": "#4A7C82"},
            labels={"HAI_score_100": "Healthcare Accessibility Index (0-100)", "ward_label": "Ward"}
        )
        rank_fig.update_layout(height=850, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(rank_fig, width="stretch")

    with tab_e2sfca:
        st.subheader("Enhanced Two-Step Floating Catchment Area (E2SFCA) vs. HAI")
        if "e2sfca_score_100" not in table_df.columns:
            st.warning("E2SFCA dataset not found. Run `src/analysis/compute_2sfca_accessibility.py` first.")
        else:
            st.markdown(
                "E2SFCA models **cross-boundary healthcare sharing** within a **30-minute road-network catchment** "
                "using Gaussian distance decay, accounting for both facility supply and competing ward demand."
            )
            e1, e2, e3 = st.columns(3)
            e1.metric("Pearson Correlation (r)", f"{table_df['HAI_score_100'].corr(table_df['e2sfca_score_100']):.4f}", "p < 0.0001")
            e2.metric("Spearman Rank (ρ)", f"{table_df['HAI_score_100'].corr(table_df['e2sfca_score_100'], method='spearman'):.4f}", "Strong Agreement")
            e3.metric("Catchment Threshold", "30 min", "Gaussian Road Decay")

            fig_e2 = px.scatter(
                table_df,
                x="HAI_score_100",
                y="e2sfca_score_100",
                color="priority_tier",
                size="pop_area_weighted",
                hover_name="ward_id",
                hover_data=["HAI_rank", "e2sfca_rank", "e2sfca_all_per_10k"],
                color_discrete_map={"High Priority": "#D7191C", "Medium Priority": "#FDAE61", "Low Priority": "#4A7C82"},
                labels={
                    "HAI_score_100": "Composite HAI Score (0-100)",
                    "e2sfca_score_100": "E2SFCA Score (0-100)"
                },
                title="HAI vs. E2SFCA Accessibility Scores Across 41 PMC Wards"
            )
            fig_e2.add_shape(type="line", x0=0, y0=0, x1=100, y1=100, line=dict(dash="dash", color="#7D9D8B"))
            fig_e2.update_layout(height=480, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_e2, width="stretch")

            comp_e2 = table_df[[
                "ward_id", "priority_tier", "HAI_score_100", "HAI_rank",
                "e2sfca_score_100", "e2sfca_rank", "e2sfca_all_per_10k", "e2sfca_hosp_per_10k"
            ]].copy()
            comp_e2["rank_shift (HAI - E2SFCA)"] = comp_e2["HAI_rank"] - comp_e2["e2sfca_rank"]
            st.dataframe(comp_e2.sort_values("e2sfca_rank"), height=380, width="stretch")


# -------------------------------------------------------------
# PAGE 7: MUNICIPAL PRIORITY MATRIX
# -------------------------------------------------------------
elif page == "📋 Municipal Priority Matrix":
    st.header("📋 Municipal Healthcare Planning Priority Matrix")
    st.write(
        "Decision support ranking of all 41 wards. Wards are prioritized based on low accessibility scores, "
        "remote network travel distances, and coldspot cluster classification."
    )

    filter_tier = st.multiselect(
        "Filter by Priority Tier",
        ["High Priority", "Medium Priority", "Low Priority"],
        default=["High Priority", "Medium Priority", "Low Priority"]
    )

    filtered_df = table_df[table_df["priority_tier"].isin(filter_tier)].sort_values("planning_priority_score", ascending=False)

    display_cols = [
        "ward_id", "priority_tier", "planning_priority_score",
        "HAI_score_100", "HAI_rank", "spatial_cluster",
        "count_total_facilities", "facilities_per_10k",
        "nearest_hospital_dist_km", "nearest_clinic_dist_km",
        "pop_area_weighted", "area_km2"
    ]

    st.dataframe(
        filtered_df[display_cols].style.background_gradient(subset=["planning_priority_score"], cmap="Reds")
                                      .background_gradient(subset=["HAI_score_100"], cmap="Greens"),
        height=520,
        width="stretch"
    )

    csv_bytes = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "📥 Download Municipal Priority Matrix (CSV)",
        data=csv_bytes,
        file_name="pmc_healthcare_planning_priority_matrix.csv",
        mime="text/csv"
    )


# -------------------------------------------------------------
# PAGE 8: 'WHAT-IF' SIMULATOR
# -------------------------------------------------------------
elif page == "🧪 'What-If' Simulator":
    st.header("🧪 Scenario Planning: 'What-If' Facility Allocation")
    st.write(
        "Simulate the spatial impact of allocating new public health facilities in underserved wards. "
        "The model recalculates the per-capita supply ratio and accessibility score in real time."
    )

    sc_col1, sc_col2 = st.columns([1, 1.8])

    with sc_col1:
        st.subheader("Simulation Parameters")
        target_ward = st.selectbox(
            "Select Target Ward for Intervention",
            options=table_df.sort_values("planning_priority_score", ascending=False)["ward_id"].values,
            format_func=lambda x: f"Ward {x} ({table_df.loc[table_df['ward_id'] == x, 'priority_tier'].values[0]})"
        )

        facility_type = st.radio(
            "New Facility Type to Allocate",
            ["Primary Health Centre / Clinic (Tier 1)", "Community Hospital (Tier 2)"]
        )

        num_facilities = st.slider("Number of Facilities to Add", min_value=1, max_value=5, value=1)
        simulate_btn = st.button("Run Simulation", type="primary")

    with sc_col2:
        current_row = table_df[table_df["ward_id"] == target_ward].iloc[0]

        added_weight = (1.5 if "Hospital" in facility_type else 1.0) * num_facilities
        pop = current_row["pop_area_weighted"]
        old_supply_per_10k = current_row["supply_per_10k"]
        new_supply_per_10k = old_supply_per_10k + (added_weight / pop) * 10000.0

        min_s, max_s = table_df["supply_per_10k"].min(), table_df["supply_per_10k"].max()
        new_supply_score = 100.0 * (new_supply_per_10k - min_s) / (max_s - min_s)
        old_hai = current_row["HAI_score_100"]
        new_hai = 0.5 * new_supply_score + 0.5 * current_row["proximity_score_100"]
        diff = new_hai - old_hai

        st.subheader(f"Simulation Results for Ward {target_ward}")
        m1, m2, m3 = st.columns(3)
        m1.metric("Current HAI Score", f"{old_hai:.2f}")
        m2.metric("Simulated HAI Score", f"{new_hai:.2f}", f"+{diff:.2f} pts")
        m3.metric("Supply per 10k", f"{new_supply_per_10k:.2f}", f"+{(new_supply_per_10k - old_supply_per_10k):.2f}")

        st.success(
            f"✅ Allocating **{num_facilities} {facility_type}** in **Ward {target_ward}** improves "
            f"accessibility by **+{diff:.2f} points**, elevating supply from **{old_supply_per_10k:.2f}** to "
            f"**{new_supply_per_10k:.2f}** facilities per 10,000 residents."
        )


# -------------------------------------------------------------
# PAGE 9: METHODOLOGY & RESEARCH
# -------------------------------------------------------------
else:
    st.header("📖 Research Methodology & Scientific Framework")
    st.markdown("""
    ### 1. Research Background & Project Details
    - **Title:** GeoAI-Based Assessment of Urban Healthcare Accessibility and Decision Support System for Pune Municipal Corporation Using GIS and Network Analysis.
    - **Study Area:** Pune Municipal Corporation (PMC), Maharashtra, India.
    - **Primary Delimitation:** PMC 2025 Electoral Wards (41 Prabhags, 479.94 km²).

    ### 2. Multi-Criteria Formulae
    - **Supply Capacity Dimension ($SCS$):**
      $$SCS_w = \\frac{1.0 \\times N_{\\text{clinic}} + 1.5 \\times N_{\\text{hospital}} + 0.5 \\times N_{\\text{support}}}{\\text{Population}_w} \\times 10{,}000$$
    
    - **Network Proximity Dimension ($NPS$):**
      Inverted network driving distances along Pune's drive network (41,350 nodes, 94,351 edges):
      $$NPS_w = 0.5 \\times \\text{Prox}_{\\text{hosp}, w} + 0.5 \\times \\text{Prox}_{\\text{clinic}, w}$$
    
    - **Composite Healthcare Accessibility Index ($HAI$):**
      $$HAI_{100, w} = 0.5 \\times SCS_w + 0.5 \\times NPS_w$$
      Scaled to historical benchmark city mean $\\overline{HAI} = 4.06$.

    ### 3. Spatial Statistics & Catchment Modeling
    - **Enhanced 2SFCA (E2SFCA):** Models cross-boundary supply-to-demand ratios within a 30-minute road-network catchment using Gaussian distance decay ($r = 0.7141, \\rho = 0.7382$ vs. HAI).
    - **Global Moran's I:** `0.4661` ($z = 4.29, p = 0.0010$). Proves statistically significant spatial clustering across PMC.
    - **Local Getis-Ord $G_i^*$:** Identifies 7 Hotspot wards ($p < 0.05$) in central Pune and 12 Coldspot wards in the outer ring.

    ### 4. Data Lineage & Attribution
    - **Boundaries:** OpenCity Pune Electoral Wards 2025.
    - **Road Network & Facilities:** OpenStreetMap contributors (ODbL).
    - **Population:** WorldPop 2025 India (100m resolution).
    """)

st.divider()
st.caption("Developed by Isha Rambhal | MSc Project | Pune Municipal Corporation Healthcare GeoAI")
