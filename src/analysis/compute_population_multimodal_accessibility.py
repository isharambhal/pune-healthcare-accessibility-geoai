"""Compute 100 m Population-Weighted & Multimodal (Walking vs. Driving) Accessibility.

Uses WorldPop 2025 (100 m gridded population) inside the 41 PMC 2025 Electoral Wards
to measure exact populations within and beyond 5, 10, 15, 20, and 30-minute
travel-time thresholds for both:
  1. Driving (directed OSM road network with OSMnx speed limits)
  2. Walking (undirected street network at 4.5 km/h = 1.25 m/s)

Outputs:
- data/processed/accessibility/ward_multimodal_population_accessibility.csv
- data/processed/accessibility/city_multimodal_thresholds.csv
- data/processed/accessibility/worldpop_100m_accessibility.csv
"""

from pathlib import Path
import geopandas as gpd
import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd
from PIL import Image
from shapely.geometry import Point

PROJECT = Path(__file__).resolve().parents[2]

BOUNDARIES_FILE = PROJECT / "data/raw/boundaries/PMC Electoral Wards 2025.kml"
WORLDPOP_TIF = PROJECT / "data/processed/population/worldpop_2025_pmc_clip.tif"
ROAD_GRAPH_FILE = PROJECT / "data/processed/roads/pmc_roads_largest_component.graphml"
HEALTHCARE_FILE = PROJECT / "data/processed/healthcare/healthcare_inventory_clean.gpkg"

OUT_DIR = PROJECT / "data/processed/accessibility"
OUT_DIR.mkdir(parents=True, exist_ok=True)

OUT_WARD_CSV = OUT_DIR / "ward_multimodal_population_accessibility.csv"
OUT_THRESH_CSV = OUT_DIR / "city_multimodal_thresholds.csv"
OUT_CELLS_CSV = OUT_DIR / "worldpop_100m_accessibility.csv"

WALK_SPEED_MPS = 4.5 * 1000.0 / 3600.0  # 1.25 m/s (4.5 km/h)
THRESHOLDS_MIN = [5, 10, 15, 20, 30]


def load_worldpop_grid(tif_path: Path) -> pd.DataFrame:
    """Read clipped WorldPop GeoTIFF pixels using Pillow GeoTIFF tags."""
    im = Image.open(tif_path)
    arr = np.array(im, dtype=np.float64)
    scale_x, scale_y, _ = im.tag_v2[33550]
    _, _, _, tie_lon, tie_lat, _ = im.tag_v2[33922]

    rows, cols = np.where(arr > 0)
    pops = arr[rows, cols]
    lons = tie_lon + (cols + 0.5) * scale_x
    lats = tie_lat - (rows + 0.5) * scale_y

    return pd.DataFrame({"lon": lons, "lat": lats, "pop": pops})


def main():
    print("=" * 65)
    print("PMC 2025: 100m POPULATION-WEIGHTED & MULTIMODAL ACCESSIBILITY")
    print("=" * 65)

    # 1. Load 2025 Wards & WorldPop 100 m grid cells inside PMC
    print("\n[1/5] Loading 41 PMC wards and WorldPop 100 m grid...")
    wards = gpd.read_file(BOUNDARIES_FILE)
    wards["ward_id"] = wards["qwr"].astype(int)
    wards = wards[["ward_id", "geometry"]].to_crs(4326)

    grid_df = load_worldpop_grid(WORLDPOP_TIF)
    grid_gdf = gpd.GeoDataFrame(
        grid_df,
        geometry=gpd.points_from_xy(grid_df["lon"], grid_df["lat"]),
        crs=4326,
    )
    cells = gpd.sjoin(grid_gdf, wards, how="inner", predicate="within").drop(columns=["index_right"])
    cells = cells.reset_index(drop=True)
    print(f"Populated 100 m cells inside PMC: {len(cells):,} (Total grid pop: {cells['pop'].sum():,.0f})")

    # 2. Load Road Network & Prepare Driving + Walking Graphs
    print("\n[2/5] Loading road network and computing driving & walking edge weights...")
    G = ox.io.load_graphml(ROAD_GRAPH_FILE)
    G = ox.routing.add_edge_speeds(G)
    G = ox.routing.add_edge_travel_times(G)

    # Driving: reverse directed graph so multi-source Dijkstra finds shortest time TO nearest facility
    G_drive_rev = G.reverse(copy=False)

    # Walking: undirected graph with 4.5 km/h speed
    G_walk = nx.Graph()
    for u, v, data in G.edges(data=True):
        length_m = float(data.get("length", 0.0))
        w_sec = length_m / WALK_SPEED_MPS
        if not G_walk.has_edge(u, v) or w_sec < G_walk[u][v]["walk_time"]:
            G_walk.add_edge(u, v, walk_time=w_sec)

    # 3. Snap Facilities & Grid Cells to Nearest Road Nodes
    print("[3/5] Snapping facilities and 100 m grid cells to road network...")
    hc_gdf = gpd.read_file(HEALTHCARE_FILE)
    fac = hc_gdf[hc_gdf["is_primary_facility"]].copy()
    fac["road_node"] = ox.distance.nearest_nodes(
        G, X=fac["representative_lon"].values, Y=fac["representative_lat"].values
    )

    hosp_nodes = set(fac[fac["facility_category"] == "hospital"]["road_node"].tolist())
    primary_nodes = set(
        fac[fac["facility_category"].isin(["hospital", "clinic", "doctor", "health_centre"])]["road_node"].tolist()
    )

    cells["road_node"] = ox.distance.nearest_nodes(
        G, X=cells["lon"].values, Y=cells["lat"].values
    )

    # 4. Run 4 Multi-Source Dijkstra Passes (Drive/Walk x Hospital/Primary Care)
    print("[4/5] Running multi-source Dijkstra for Driving & Walking...")
    drive_hosp_s = nx.multi_source_dijkstra_path_length(G_drive_rev, hosp_nodes, weight="travel_time")
    drive_prim_s = nx.multi_source_dijkstra_path_length(G_drive_rev, primary_nodes, weight="travel_time")
    walk_hosp_s = nx.multi_source_dijkstra_path_length(G_walk, hosp_nodes, weight="walk_time")
    walk_prim_s = nx.multi_source_dijkstra_path_length(G_walk, primary_nodes, weight="walk_time")

    cells["drive_hosp_min"] = cells["road_node"].map(drive_hosp_s).astype(float) / 60.0
    cells["drive_prim_min"] = cells["road_node"].map(drive_prim_s).astype(float) / 60.0
    cells["walk_hosp_min"] = cells["road_node"].map(walk_hosp_s).astype(float) / 60.0
    cells["walk_prim_min"] = cells["road_node"].map(walk_prim_s).astype(float) / 60.0

    # Drop any unreachable outliers if any exist
    cells = cells.dropna(subset=["drive_hosp_min", "walk_hosp_min"]).copy()
    total_pop = cells["pop"].sum()

    # 5. Aggregate City Thresholds & Ward-Level Population-Weighted Metrics
    print("[5/5] Aggregating threshold coverage and ward summaries...")
    thresh_rows = []
    for mode, target, col in [
        ("Driving", "Hospital", "drive_hosp_min"),
        ("Driving", "Primary Care (Hospital/Clinic)", "drive_prim_min"),
        ("Walking (4.5 km/h)", "Hospital", "walk_hosp_min"),
        ("Walking (4.5 km/h)", "Primary Care (Hospital/Clinic)", "walk_prim_min"),
    ]:
        for t in THRESHOLDS_MIN:
            covered = cells.loc[cells[col] <= t, "pop"].sum()
            beyond = total_pop - covered
            thresh_rows.append({
                "mode": mode,
                "target": target,
                "threshold_min": t,
                "pop_within": round(float(covered), 1),
                "pop_beyond": round(float(beyond), 1),
                "pct_within": round(float(100.0 * covered / total_pop), 2),
                "pct_beyond": round(float(100.0 * beyond / total_pop), 2),
            })

    thresh_df = pd.DataFrame(thresh_rows)
    thresh_df.to_csv(OUT_THRESH_CSV, index=False)

    # Ward-level aggregation
    ward_rows = []
    for wid, grp in cells.groupby("ward_id"):
        w_pop = grp["pop"].sum()
        ward_rows.append({
            "ward_id": int(wid),
            "grid_pop_total": round(float(w_pop), 1),
            "pop_w_mean_drive_hosp_min": round(float(np.average(grp["drive_hosp_min"], weights=grp["pop"])), 2),
            "pop_w_mean_drive_prim_min": round(float(np.average(grp["drive_prim_min"], weights=grp["pop"])), 2),
            "pop_w_mean_walk_hosp_min": round(float(np.average(grp["walk_hosp_min"], weights=grp["pop"])), 2),
            "pop_w_mean_walk_prim_min": round(float(np.average(grp["walk_prim_min"], weights=grp["pop"])), 2),
            "pct_pop_within_10m_drive_hosp": round(float(100.0 * grp.loc[grp["drive_hosp_min"] <= 10, "pop"].sum() / w_pop), 2),
            "pct_pop_within_15m_walk_hosp": round(float(100.0 * grp.loc[grp["walk_hosp_min"] <= 15, "pop"].sum() / w_pop), 2),
            "pct_pop_within_15m_walk_prim": round(float(100.0 * grp.loc[grp["walk_prim_min"] <= 15, "pop"].sum() / w_pop), 2),
            "pop_beyond_15m_walk_hosp": round(float(grp.loc[grp["walk_hosp_min"] > 15, "pop"].sum()), 1),
            "pop_beyond_15m_walk_prim": round(float(grp.loc[grp["walk_prim_min"] > 15, "pop"].sum()), 1),
        })

    ward_df = pd.DataFrame(ward_rows).sort_values("ward_id")
    ward_df.to_csv(OUT_WARD_CSV, index=False)

    # Save 100 m cell accessibility (rounded for compact storage)
    cells_out = cells[["ward_id", "lon", "lat", "pop", "road_node", "drive_hosp_min", "drive_prim_min", "walk_hosp_min", "walk_prim_min"]].copy()
    for c in ["lon", "lat"]:
        cells_out[c] = cells_out[c].round(5)
    for c in ["pop", "drive_hosp_min", "drive_prim_min", "walk_hosp_min", "walk_prim_min"]:
        cells_out[c] = cells_out[c].round(2)
    cells_out.to_csv(OUT_CELLS_CSV, index=False)

    print(f"\nSaved: {OUT_THRESH_CSV}")
    print(f"Saved: {OUT_WARD_CSV}")
    print(f"Saved: {OUT_CELLS_CSV} ({len(cells_out):,} cells)")
    print("\n=== CITY-WIDE MULTIMODAL COVERAGE SUMMARY ===")
    print(thresh_df[thresh_df["threshold_min"].isin([10, 15, 30])].to_string(index=False))


if __name__ == "__main__":
    main()
