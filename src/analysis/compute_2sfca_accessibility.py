"""Compute Enhanced Two-Step Floating Catchment Area (E2SFCA) Accessibility Scores.

Methodology (Luo & Qi, 2009; Gaussian Distance Decay):
1. Origins: 41 PMC 2025 Ward representative interior points weighted by WorldPop 2025 population.
2. Destinations: 1,221 clean primary healthcare facilities (weighted by tier:
   hospital = 1.5, clinic/doctor/health_centre = 1.0, support = 0.5).
3. Impedance: Road-network driving travel time (minutes) on the connected PMC road graph.
4. Catchment & Decay:
   - Catchment cutoff d0 = 30.0 minutes driving time.
   - Gaussian impedance weight: W(t) = exp(-(t^2) / beta) for t <= 30 min, 0 otherwise,
     where beta = -(30^2) / ln(0.01) = 195.44 (smoothly decays to 0.01 at 30 min).
5. Computes both:
   - e2sfca_all_per_10k: Weighted all-primary supply per 10,000 residents
   - e2sfca_hosp_per_10k: Hospital-only supply per 10,000 residents
   - e2sfca_score_100: Min-max normalized 0-100 E2SFCA score

Outputs:
- data/processed/accessibility/ward_2sfca_accessibility.csv
"""

from pathlib import Path
import geopandas as gpd
import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd
from scipy.stats import pearsonr, spearmanr

PROJECT = Path(__file__).resolve().parents[2]

BOUNDARIES_FILE = PROJECT / "data/raw/boundaries/PMC Electoral Wards 2025.kml"
POPULATION_FILE = PROJECT / "data/processed/population/ward_population_worldpop2025.csv"
ROAD_GRAPH_FILE = PROJECT / "data/processed/roads/pmc_roads_largest_component.graphml"
HEALTHCARE_FILE = PROJECT / "data/processed/healthcare/healthcare_inventory_clean.gpkg"
HAI_FILE = PROJECT / "data/processed/accessibility/ward_healthcare_accessibility_index.csv"

OUT_CSV = PROJECT / "data/processed/accessibility/ward_2sfca_accessibility.csv"

CUTOFF_MIN = 30.0
BETA = -(CUTOFF_MIN ** 2) / np.log(0.01)  # ~195.44


def gaussian_weight(time_min: float) -> float:
    """Return Gaussian distance-decay weight within the 30-minute catchment."""
    if time_min > CUTOFF_MIN:
        return 0.0
    return float(np.exp(-(time_min ** 2) / BETA))


def facility_weight(category: str) -> float:
    """Assign supply capacity weight by facility tier."""
    if category == "hospital":
        return 1.5
    if category in {"clinic", "doctor", "health_centre"}:
        return 1.0
    return 0.5


def main():
    print("=" * 60)
    print("PMC 2025 ENHANCED 2SFCA (E2SFCA) ACCESSIBILITY ANALYSIS")
    print("=" * 60)

    # 1. Load Wards & Population
    wards = gpd.read_file(BOUNDARIES_FILE)
    wards["ward_id"] = wards["qwr"].astype(int)
    wards = wards.sort_values("ward_id").reset_index(drop=True)

    pop_df = pd.read_csv(POPULATION_FILE)
    wards = wards.merge(
        pop_df[["qwr", "pop_area_weighted", "area_km2"]],
        left_on="ward_id",
        right_on="qwr",
        how="left",
    )

    wards_proj = wards.to_crs(32643)
    rep_wgs = wards_proj.geometry.representative_point().to_crs(4326)
    wards["origin_lon"] = rep_wgs.x
    wards["origin_lat"] = rep_wgs.y

    # 2. Load Road Graph & Travel Times
    print("\n[1/4] Loading road network graph and travel times...")
    G = ox.io.load_graphml(ROAD_GRAPH_FILE)
    G = ox.routing.add_edge_speeds(G)
    G = ox.routing.add_edge_travel_times(G)

    wards["road_node"] = ox.distance.nearest_nodes(
        G, X=wards["origin_lon"].values, Y=wards["origin_lat"].values
    )

    # 3. Load Clean Healthcare Inventory
    print("[2/4] Loading primary healthcare inventory and snapping to road nodes...")
    hc_gdf = gpd.read_file(HEALTHCARE_FILE)
    fac = hc_gdf[hc_gdf["is_primary_facility"]].copy().reset_index(drop=True)
    fac["road_node"] = ox.distance.nearest_nodes(
        G, X=fac["representative_lon"].values, Y=fac["representative_lat"].values
    )
    fac["supply_weight"] = fac["facility_category"].apply(facility_weight)
    fac["is_hospital"] = fac["facility_category"] == "hospital"

    # 4. Compute Origin-Destination Travel Time Matrix (41 wards x reachable nodes within 30 min)
    print(f"[3/4] Running 41 Dijkstra catchment queries (cutoff = {CUTOFF_MIN} min)...")
    cutoff_sec = CUTOFF_MIN * 60.0
    n_wards = len(wards)
    n_fac = len(fac)

    # W[i, j] = Gaussian decay weight between ward i and facility j
    W = np.zeros((n_wards, n_fac), dtype=np.float64)
    fac_nodes = fac["road_node"].values

    for i, w_node in enumerate(wards["road_node"].values):
        lengths_sec = nx.single_source_dijkstra_path_length(
            G, w_node, cutoff=cutoff_sec, weight="travel_time"
        )
        for j, f_node in enumerate(fac_nodes):
            t_sec = lengths_sec.get(f_node)
            if t_sec is not None:
                W[i, j] = gaussian_weight(t_sec / 60.0)

    pop_vec = wards["pop_area_weighted"].values  # shape (41,)

    # Step 1: Facility-level supply-to-demand ratio R_j (per 10,000 weighted population)
    weighted_demand = W.T @ pop_vec  # shape (1221,)
    R_all = np.where(weighted_demand > 0, (fac["supply_weight"].values * 10000.0) / weighted_demand, 0.0)

    hosp_supply = np.where(fac["is_hospital"].values, 1.0, 0.0)
    R_hosp = np.where(weighted_demand > 0, (hosp_supply * 10000.0) / weighted_demand, 0.0)

    # Step 2: Ward-level E2SFCA accessibility A_i
    A_all = W @ R_all
    A_hosp = W @ R_hosp

    min_a, max_a = A_all.min(), A_all.max()
    score_100 = 100.0 * (A_all - min_a) / (max_a - min_a) if max_a > min_a else np.zeros_like(A_all)

    out_df = pd.DataFrame({
        "ward_id": wards["ward_id"],
        "pop_area_weighted": wards["pop_area_weighted"].round(3),
        "e2sfca_all_per_10k": np.round(A_all, 4),
        "e2sfca_hosp_per_10k": np.round(A_hosp, 4),
        "e2sfca_score_100": np.round(score_100, 3),
        "e2sfca_rank": pd.Series(A_all).rank(ascending=False, method="min").astype(int),
    })

    # Merge HAI for comparison
    if HAI_FILE.exists():
        hai_df = pd.read_csv(HAI_FILE)[["ward_id", "HAI_score_100", "HAI_rank", "priority_tier"]]
        out_df = out_df.merge(hai_df, on="ward_id", how="left")
        r_p, p_p = pearsonr(out_df["e2sfca_score_100"], out_df["HAI_score_100"])
        r_s, p_s = spearmanr(out_df["e2sfca_score_100"], out_df["HAI_score_100"])
        print(f"\n[4/4] Validation vs. HAI: Pearson r = {r_p:.4f} (p = {p_p:.4e}), Spearman rho = {r_s:.4f} (p = {p_s:.4e})")

    out_df.to_csv(OUT_CSV, index=False)
    print(f"Saved: {OUT_CSV}")
    print("\nTop 5 E2SFCA Wards:")
    print(out_df.sort_values("e2sfca_rank").head(5).to_string(index=False))
    print("\nBottom 5 E2SFCA Wards:")
    print(out_df.sort_values("e2sfca_rank", ascending=False).head(5).to_string(index=False))


if __name__ == "__main__":
    main()
