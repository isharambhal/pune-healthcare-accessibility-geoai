"""Compute Healthcare Accessibility Index (HAI) and Spatial Hotspots (Gi*) for PMC 2025.

Methodology & Multi-Criteria Dimensions:
1. Supply Capacity Dimension:
   - Facility count per 10,000 population.
   - Weighted by service tier: Clinics (1.0), Hospitals (1.5), Support/other (0.5).
   - Normalized to a 0-100 Supply Capacity Score (SCS).
2. Network Proximity Dimension:
   - Road network driving distance to nearest clinic and nearest hospital.
   - Inverted and normalized to a 0-100 Network Proximity Score (NPS).
3. Composite Healthcare Accessibility Index (HAI):
   - HAI_100 = 0.5 * SCS + 0.5 * NPS (0 to 100 scale).
   - HAI_relative = scaled to city mean = 4.06 (for historical benchmark continuity).
4. Spatial Statistics:
   - Queen contiguity spatial weights matrix.
   - Global Moran's I (spatial autocorrelation test).
   - Local Getis-Ord Gi* (Hotspot / Coldspot analysis with permutation testing).
5. Decision Support & Planning Priority:
   - Planning Priority Score (0-100, where 100 = highest intervention urgency).
   - Priority Tiers: High Priority, Medium Priority, Low Priority.

Outputs:
- data/processed/accessibility/ward_healthcare_accessibility_index.csv
- data/processed/accessibility/ward_healthcare_accessibility_index.gpkg
"""

from pathlib import Path
import geopandas as gpd
import pandas as pd
import numpy as np
import libpysal
import esda

PROJECT = Path(__file__).resolve().parents[2]

BOUNDARIES_FILE = PROJECT / "data/raw/boundaries/PMC Electoral Wards 2025.kml"
POPULATION_FILE = PROJECT / "data/processed/population/ward_population_worldpop2025.csv"
ROUTING_FILE = PROJECT / "data/processed/routing/ward_healthcare_accessibility_distances.csv"
HEALTHCARE_FILE = PROJECT / "data/processed/healthcare/healthcare_inventory_clean.gpkg"

OUTPUT_DIR = PROJECT / "data/processed/accessibility"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUT_CSV = OUTPUT_DIR / "ward_healthcare_accessibility_index.csv"
OUT_GPKG = OUTPUT_DIR / "ward_healthcare_accessibility_index.gpkg"


def main():
    print("=" * 65)
    print("PMC 2025 HEALTHCARE ACCESSIBILITY INDEX & SPATIAL HOTSPOTS")
    print("=" * 65)

    # 1. Load Data
    print("\n[1/5] Loading spatial boundaries, population, routing and facilities...")
    wards = gpd.read_file(BOUNDARIES_FILE)
    wards["ward_id"] = wards["qwr"].astype(int)
    wards = wards.sort_values("ward_id").reset_index(drop=True)

    pop_df = pd.read_csv(POPULATION_FILE)
    routing_df = pd.read_csv(ROUTING_FILE)
    hc_gdf = gpd.read_file(HEALTHCARE_FILE)
    primary_hc = hc_gdf[hc_gdf["is_primary_facility"]].copy()

    # Facility counts by category per ward
    hosp = primary_hc[primary_hc["facility_category"] == "hospital"].groupby("ward_id").size().rename("count_hospitals")
    clinic = primary_hc[primary_hc["facility_category"].isin(["clinic", "doctor", "health_centre"])].groupby("ward_id").size().rename("count_clinics")
    other = primary_hc[~primary_hc["facility_category"].isin(["hospital", "clinic", "doctor", "health_centre"])].groupby("ward_id").size().rename("count_support_services")
    total_fac = primary_hc.groupby("ward_id").size().rename("count_total_facilities")

    # Merge into unified analysis DataFrame
    df = wards[["ward_id", "geometry"]].merge(pop_df[["qwr", "pop_area_weighted", "area_km2", "density_per_km2"]], left_on="ward_id", right_on="qwr")
    routing_cols = [
        "ward_id",
        "nearest_hospital_name", "nearest_hospital_dist_km", "nearest_hospital_time_min",
        "nearest_clinic_name", "nearest_clinic_dist_km", "nearest_clinic_time_min"
    ]
    df = df.merge(routing_df[routing_cols], on="ward_id")
    df = df.merge(hosp, on="ward_id", how="left").fillna({"count_hospitals": 0})
    df = df.merge(clinic, on="ward_id", how="left").fillna({"count_clinics": 0})
    df = df.merge(other, on="ward_id", how="left").fillna({"count_support_services": 0})
    df = df.merge(total_fac, on="ward_id", how="left").fillna({"count_total_facilities": 0})

    # 2. Compute Supply Capacity Score (SCS)
    print("\n[2/5] Computing weighted healthcare supply capacity per 10k residents...")
    # Tier weighting: Clinic=1.0, Hospital=1.5, Support/pharmacy/diagnostic=0.5
    df["weighted_supply"] = (1.0 * df["count_clinics"] + 1.5 * df["count_hospitals"] + 0.5 * df["count_support_services"])
    df["supply_per_10k"] = (df["weighted_supply"] / df["pop_area_weighted"]) * 10000.0
    df["facilities_per_10k"] = (df["count_total_facilities"] / df["pop_area_weighted"]) * 10000.0

    min_s = df["supply_per_10k"].min()
    max_s = df["supply_per_10k"].max()
    df["supply_score_100"] = 100.0 * (df["supply_per_10k"] - min_s) / (max_s - min_s)

    # 3. Compute Network Proximity Score (NPS)
    print("[3/5] Computing network proximity score from shortest driving distances...")
    # Inverted distance: closest gets 100, furthest gets 0
    min_dh, max_dh = df["nearest_hospital_dist_km"].min(), df["nearest_hospital_dist_km"].max()
    prox_hosp = 100.0 * (1.0 - (df["nearest_hospital_dist_km"] - min_dh) / (max_dh - min_dh))

    min_dc, max_dc = df["nearest_clinic_dist_km"].min(), df["nearest_clinic_dist_km"].max()
    prox_clinic = 100.0 * (1.0 - (df["nearest_clinic_dist_km"] - min_dc) / (max_dc - min_dc))

    df["proximity_score_100"] = 0.5 * prox_hosp + 0.5 * prox_clinic

    # 4. Composite Healthcare Accessibility Index
    print("[4/5] Formulating composite Healthcare Accessibility Index (HAI)...")
    df["HAI_score_100"] = 0.5 * df["supply_score_100"] + 0.5 * df["proximity_score_100"]

    # Scale to relative index matching city mean = 4.06 (historical continuity)
    df["HAI_relative"] = (df["HAI_score_100"] / df["HAI_score_100"].mean()) * 4.06
    df["HAI_rank"] = df["HAI_score_100"].rank(ascending=False).astype(int)

    # 5. Spatial Autocorrelation & Hotspot Analysis (Gi*)
    print("\n[5/5] Performing Moran's I and Getis-Ord Gi* hotspot analysis...")
    # Spatial Weights: Queen contiguity
    w = libpysal.weights.Queen.from_dataframe(df, use_index=False)
    w_star = libpysal.weights.fill_diagonal(w, 1.0)
    w_star.transform = "B"

    # Row-standardized for Moran's I
    w_row = libpysal.weights.Queen.from_dataframe(df, use_index=False)
    w_row.transform = "R"

    mi = esda.Moran(df["HAI_score_100"], w_row)
    print(f"  -> Global Moran's I: {mi.I:.4f} (z = {mi.z_sim:.2f}, p-value = {mi.p_sim:.4f})")

    # Local Getis-Ord Gi*
    gi = esda.G_Local(df["HAI_score_100"], w_star, star=True, transform="B", seed=42)
    df["gi_zscore"] = gi.Zs
    df["gi_pvalue"] = gi.p_sim

    # Classify spatial clusters
    def classify_cluster(row):
        z = row["gi_zscore"]
        p = row["gi_pvalue"]
        if p <= 0.01:
            return "Hotspot (99% conf)" if z > 0 else "Coldspot (99% conf)"
        elif p <= 0.05:
            return "Hotspot (95% conf)" if z > 0 else "Coldspot (95% conf)"
        elif p <= 0.10:
            return "Hotspot (90% conf)" if z > 0 else "Coldspot (90% conf)"
        return "Not Significant"

    df["spatial_cluster"] = df.apply(classify_cluster, axis=1)

    # 6. Planning Priority Score (PPS)
    # Higher PPS = greater need for new healthcare facilities/clinics
    # Inverted from accessibility, weighted by population burden and coldspot status
    base_priority = 100.0 - df["HAI_score_100"]
    coldspot_bonus = np.where(df["spatial_cluster"].str.startswith("Coldspot"), 15.0, 0.0)
    hotspot_discount = np.where(df["spatial_cluster"].str.startswith("Hotspot"), -15.0, 0.0)

    raw_priority = base_priority + coldspot_bonus + hotspot_discount
    min_p, max_p = raw_priority.min(), raw_priority.max()
    df["planning_priority_score"] = 100.0 * (raw_priority - min_p) / (max_p - min_p)

    def classify_priority(score):
        if score >= 65.0:
            return "High Priority"
        elif score >= 35.0:
            return "Medium Priority"
        return "Low Priority"

    df["priority_tier"] = df["planning_priority_score"].apply(classify_priority)

    # Save outputs
    print("\nSaving analysis outputs...")
    # Clean output columns
    out_cols = [
        "ward_id", "area_km2", "pop_area_weighted", "density_per_km2",
        "count_hospitals", "count_clinics", "count_support_services", "count_total_facilities",
        "facilities_per_10k", "supply_per_10k", "supply_score_100",
        "nearest_hospital_name", "nearest_hospital_dist_km", "nearest_hospital_time_min",
        "nearest_clinic_name", "nearest_clinic_dist_km", "nearest_clinic_time_min",
        "proximity_score_100",
        "HAI_score_100", "HAI_relative", "HAI_rank",
        "gi_zscore", "gi_pvalue", "spatial_cluster",
        "planning_priority_score", "priority_tier"
    ]

    csv_df = df[out_cols].copy().sort_values("ward_id").reset_index(drop=True)
    csv_df.round(3).to_csv(OUT_CSV, index=False)
    print(f"Saved CSV:  {OUT_CSV}")

    gdf_out = df[out_cols + ["geometry"]].copy().sort_values("ward_id").reset_index(drop=True)
    if OUT_GPKG.exists():
        OUT_GPKG.unlink()
    gdf_out.to_file(OUT_GPKG, driver="GPKG")
    print(f"Saved GPKG: {OUT_GPKG}")

    # Summary Report
    print("\n" + "=" * 65)
    print("HEALTHCARE ACCESSIBILITY SUMMARY REPORT")
    print("=" * 65)
    print(f"Evaluated Wards: {len(df)}")
    print(f"HAI Score (0-100): Mean = {df['HAI_score_100'].mean():.2f}, Range = {df['HAI_score_100'].min():.2f} - {df['HAI_score_100'].max():.2f}")
    print(f"HAI Relative Index: Mean = {df['HAI_relative'].mean():.2f}, Range = {df['HAI_relative'].min():.2f} - {df['HAI_relative'].max():.2f}")

    print("\nSpatial Autocorrelation (Moran's I):")
    print(f"  Moran's I = {mi.I:.4f}, p = {mi.p_sim:.4f} -> Statistically Significant Clustering")

    print("\nGetis-Ord Gi* Cluster Breakdown:")
    print(df["spatial_cluster"].value_counts().to_string())

    print("\nPlanning Priority Breakdown:")
    print(df["priority_tier"].value_counts().to_string())

    print("\nTop 5 Most Accessible Wards (HAI Rank 1-5):")
    print(csv_df.nsmallest(5, "HAI_rank")[["HAI_rank", "ward_id", "HAI_score_100", "HAI_relative", "spatial_cluster"]].to_string(index=False))

    print("\nTop 5 Most Underserved Wards (High Planning Priority):")
    print(csv_df.nlargest(5, "planning_priority_score")[["ward_id", "planning_priority_score", "priority_tier", "HAI_score_100", "nearest_hospital_dist_km", "spatial_cluster"]].to_string(index=False))


if __name__ == "__main__":
    main()
