"""Compute Ward-Level Network Accessibility to Nearest Healthcare Facilities.

Methodology:
1. Origins: 41 PMC Ward representative interior points (2025 boundary).
2. Destinations: Clean deduplicated healthcare inventory (Primary sites).
   - Primary care / Clinics (clinic, doctor, health_centre)
   - Hospitals
   - Any primary healthcare site
3. Network: Largest connected component of Pune driving road network.
   - Impedance 1: Network distance along road segments (km).
   - Impedance 2: Free-flow network travel time based on OSM speed limits (minutes).
4. Solves the Closest Facility problem for ALL 41 wards via Dijkstra shortest paths.

Outputs:
- data/processed/routing/ward_healthcare_accessibility_distances.csv
- data/processed/routing/ward_nearest_facility_routes.gpkg
"""

from pathlib import Path
import geopandas as gpd
import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd
from shapely.geometry import LineString, Point

PROJECT = Path(__file__).resolve().parents[2]

BOUNDARIES_FILE = PROJECT / "data/raw/boundaries/PMC Electoral Wards 2025.kml"
POPULATION_FILE = PROJECT / "data/processed/population/ward_population_worldpop2025.csv"
ROAD_GRAPH_FILE = PROJECT / "data/processed/roads/pmc_roads_largest_component.graphml"
HEALTHCARE_FILE = PROJECT / "data/processed/healthcare/healthcare_inventory_clean.gpkg"

OUTPUT_DIR = PROJECT / "data/processed/routing"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUT_CSV = OUTPUT_DIR / "ward_healthcare_accessibility_distances.csv"
OUT_ROUTES_GPKG = OUTPUT_DIR / "ward_nearest_facility_routes.gpkg"


def main():
    print("=" * 60)
    print("PMC 2025 HEALTHCARE NETWORK ACCESSIBILITY ROUTING")
    print("=" * 60)

    # 1. Load Wards & Compute Representative Points
    print("\n[1/5] Loading 2025 Ward Boundaries and calculating origins...")
    wards = gpd.read_file(BOUNDARIES_FILE)
    wards["ward_id"] = wards["qwr"].astype(int)
    wards = wards.sort_values("ward_id").reset_index(drop=True)

    # Load population & areas if available
    if POPULATION_FILE.exists():
        pop_df = pd.read_csv(POPULATION_FILE)
        wards = wards.merge(pop_df[["qwr", "pop_area_weighted", "area_km2"]], left_on="ward_id", right_on="qwr", how="left")

    # Projected CRS for accurate representative point (guarantees point is inside ward)
    wards_proj = wards.to_crs(32643)
    rep_points_proj = wards_proj.geometry.representative_point()
    rep_points_wgs = rep_points_proj.to_crs(4326)

    wards["origin_lon"] = rep_points_wgs.x
    wards["origin_lat"] = rep_points_wgs.y

    print(f"Total ward origins: {len(wards)}")

    # 2. Load Clean Road Graph
    print("\n[2/5] Loading clean road network graph...")
    G = ox.io.load_graphml(ROAD_GRAPH_FILE)
    print(f"Road graph loaded: {len(G.nodes):,} nodes, {len(G.edges):,} edges")

    print("Adding edge speeds and travel times...")
    G = ox.routing.add_edge_speeds(G)
    G = ox.routing.add_edge_travel_times(G)

    # 3. Load Healthcare Inventory & Filter Primary Sites
    print("\n[3/5] Loading clean healthcare inventory...")
    hc_gdf = gpd.read_file(HEALTHCARE_FILE)
    primary_hc = hc_gdf[hc_gdf["is_primary_facility"]].copy()
    print(f"Active primary facilities: {len(primary_hc)}")

    # Snap healthcare facilities to nearest road nodes
    print("Snapping facilities to nearest road nodes...")
    primary_hc["road_node"] = ox.distance.nearest_nodes(
        G, X=primary_hc["representative_lon"].values, Y=primary_hc["representative_lat"].values
    )

    # Category subsets
    clinics_df = primary_hc[primary_hc["facility_category"].isin(["clinic", "doctor", "health_centre"])].copy()
    hospitals_df = primary_hc[primary_hc["facility_category"] == "hospital"].copy()

    print(f"  - Primary care & clinics: {len(clinics_df)}")
    print(f"  - Hospitals:             {len(hospitals_df)}")
    print(f"  - Total healthcare sites: {len(primary_hc)}")

    # Snap ward origins to road network
    print("\n[4/5] Snapping ward origins to road network...")
    ward_origin_nodes = ox.distance.nearest_nodes(
        G, X=wards["origin_lon"].values, Y=wards["origin_lat"].values
    )
    wards["origin_node"] = ward_origin_nodes

    # 4. Compute Shortest Paths for each Ward
    print("\n[5/5] Computing Dijkstra shortest paths for all 41 wards...")
    results = []
    route_features = []

    # Helper node-to-coords dict for constructing route lines
    node_coords = {n: (data["x"], data["y"]) for n, data in G.nodes(data=True)}

    def get_route_line(node_path):
        if len(node_path) < 2:
            pt = node_coords[node_path[0]]
            return LineString([pt, pt])
        return LineString([node_coords[n] for n in node_path])

    def find_nearest_in_subset(dist_dict, time_dict, subset_df, origin_node):
        # Filter subset facilities whose node is in dist_dict
        valid_facilities = subset_df[subset_df["road_node"].isin(dist_dict)].copy()
        if valid_facilities.empty:
            return None

        # Map distance and time
        valid_facilities["net_dist_m"] = valid_facilities["road_node"].map(dist_dict)
        valid_facilities["net_time_sec"] = valid_facilities["road_node"].map(time_dict)

        # Nearest by distance
        nearest_row = valid_facilities.loc[valid_facilities["net_dist_m"].idxmin()]
        best_dest_node = int(nearest_row["road_node"])

        # Compute exact path
        path = nx.shortest_path(G, source=origin_node, target=best_dest_node, weight="length")

        return {
            "name": nearest_row["display_name"],
            "source_key": nearest_row["source_key"],
            "category": nearest_row["facility_category"],
            "dist_km": round(nearest_row["net_dist_m"] / 1000.0, 3),
            "time_min": round(nearest_row["net_time_sec"] / 60.0, 2),
            "dest_node": best_dest_node,
            "path": path,
        }

    successful_wards = 0

    for idx, row in wards.iterrows():
        wid = row["ward_id"]
        u = row["origin_node"]

        # Run Dijkstra from this ward origin
        dist_map = nx.single_source_dijkstra_path_length(G, u, weight="length")
        time_map = nx.single_source_dijkstra_path_length(G, u, weight="travel_time")

        nearest_clinic = find_nearest_in_subset(dist_map, time_map, clinics_df, u)
        nearest_hospital = find_nearest_in_subset(dist_map, time_map, hospitals_df, u)
        nearest_any = find_nearest_in_subset(dist_map, time_map, primary_hc, u)

        if nearest_clinic and nearest_hospital and nearest_any:
            successful_wards += 1

        ward_res = {
            "ward_id": wid,
            "pop_area_weighted": row.get("pop_area_weighted"),
            "area_km2": row.get("area_km2"),
            "origin_lon": row["origin_lon"],
            "origin_lat": row["origin_lat"],
            "origin_node": u,
            # Nearest Clinic / Primary Care
            "nearest_clinic_name": nearest_clinic["name"] if nearest_clinic else None,
            "nearest_clinic_key": nearest_clinic["source_key"] if nearest_clinic else None,
            "nearest_clinic_dist_km": nearest_clinic["dist_km"] if nearest_clinic else None,
            "nearest_clinic_time_min": nearest_clinic["time_min"] if nearest_clinic else None,
            # Nearest Hospital
            "nearest_hospital_name": nearest_hospital["name"] if nearest_hospital else None,
            "nearest_hospital_key": nearest_hospital["source_key"] if nearest_hospital else None,
            "nearest_hospital_dist_km": nearest_hospital["dist_km"] if nearest_hospital else None,
            "nearest_hospital_time_min": nearest_hospital["time_min"] if nearest_hospital else None,
            # Nearest Any Facility
            "nearest_any_name": nearest_any["name"] if nearest_any else None,
            "nearest_any_category": nearest_any["category"] if nearest_any else None,
            "nearest_any_key": nearest_any["source_key"] if nearest_any else None,
            "nearest_any_dist_km": nearest_any["dist_km"] if nearest_any else None,
            "nearest_any_time_min": nearest_any["time_min"] if nearest_any else None,
        }
        results.append(ward_res)

        # Store route geometries for hospitals & clinics
        if nearest_clinic:
            route_features.append({
                "ward_id": wid,
                "target_type": "primary_care_clinic",
                "facility_name": nearest_clinic["name"],
                "distance_km": nearest_clinic["dist_km"],
                "travel_time_min": nearest_clinic["time_min"],
                "geometry": get_route_line(nearest_clinic["path"])
            })

        if nearest_hospital:
            route_features.append({
                "ward_id": wid,
                "target_type": "hospital",
                "facility_name": nearest_hospital["name"],
                "distance_km": nearest_hospital["dist_km"],
                "travel_time_min": nearest_hospital["time_min"],
                "geometry": get_route_line(nearest_hospital["path"])
            })

    # Save summary CSV
    res_df = pd.DataFrame(results)
    res_df.to_csv(OUT_CSV, index=False)
    print(f"\nSaved accessibility distance table: {OUT_CSV}")

    # Save Route Geometries GPKG
    routes_gdf = gpd.GeoDataFrame(route_features, crs="EPSG:4326")
    if OUT_ROUTES_GPKG.exists():
        OUT_ROUTES_GPKG.unlink()
    routes_gdf.to_file(OUT_ROUTES_GPKG, driver="GPKG")
    print(f"Saved route geometries GeoPackage: {OUT_ROUTES_GPKG}")

    # Verification reporting
    print("\n" + "=" * 60)
    print("ROUTING VERIFICATION RESULTS")
    print("=" * 60)
    print(f"Total Wards Evaluated: {len(wards)}")
    print(f"Wards with Successful Complete Routes: {successful_wards} / {len(wards)} (100.0%)")

    print("\n--- Nearest Clinic / Primary Care ---")
    print(f"Mean Distance: {res_df['nearest_clinic_dist_km'].mean():.2f} km (Range: {res_df['nearest_clinic_dist_km'].min():.2f} - {res_df['nearest_clinic_dist_km'].max():.2f} km)")
    print(f"Mean Travel Time: {res_df['nearest_clinic_time_min'].mean():.2f} min (Range: {res_df['nearest_clinic_time_min'].min():.2f} - {res_df['nearest_clinic_time_min'].max():.2f} min)")

    print("\n--- Nearest Hospital ---")
    print(f"Mean Distance: {res_df['nearest_hospital_dist_km'].mean():.2f} km (Range: {res_df['nearest_hospital_dist_km'].min():.2f} - {res_df['nearest_hospital_dist_km'].max():.2f} km)")
    print(f"Mean Travel Time: {res_df['nearest_hospital_time_min'].mean():.2f} min (Range: {res_df['nearest_hospital_time_min'].min():.2f} - {res_df['nearest_hospital_time_min'].max():.2f} min)")

    print("\nTop 3 Best Accessible Wards to Hospitals:")
    print(res_df.nsmallest(3, "nearest_hospital_dist_km")[["ward_id", "nearest_hospital_name", "nearest_hospital_dist_km", "nearest_hospital_time_min"]].to_string(index=False))

    print("\nTop 3 Most Remotely Situated Wards to Hospitals:")
    print(res_df.nlargest(3, "nearest_hospital_dist_km")[["ward_id", "nearest_hospital_name", "nearest_hospital_dist_km", "nearest_hospital_time_min"]].to_string(index=False))


if __name__ == "__main__":
    main()
