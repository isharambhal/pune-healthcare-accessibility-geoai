"""Build Clean, Deduplicated Healthcare Inventory for PMC (2025).

This script integrates:
1. The preliminary OSM healthcare inventory (1,256 features).
2. The 2025 PMC electoral ward boundaries (assigns ward_id 1-41).
3. The manual classification decisions (16 confirmed updates).
4. The consolidated duplicate register (34 candidate groups, 70 members).

Key principles:
- Zero data loss: all 1,256 original records are preserved.
- Analytical flag: `is_primary_facility` (True for unique active facilities, False for alternate footprints/nodes).
- Full provenance and audit trail retained in output.

Outputs:
- data/processed/healthcare/healthcare_inventory_clean.gpkg
- data/processed/healthcare/healthcare_inventory_clean.csv
"""

from pathlib import Path
import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

PROJECT = Path(__file__).resolve().parents[2]
BASE_HEALTHCARE = PROJECT / "data/processed/healthcare"

INPUT_INVENTORY = BASE_HEALTHCARE / "healthcare_inventory_preliminary.gpkg"
INPUT_BOUNDARIES = PROJECT / "data/raw/boundaries/PMC Electoral Wards 2025.kml"
INPUT_CLASSIFICATIONS = BASE_HEALTHCARE / "healthcare_manual_classification_decisions.csv"
INPUT_MEMBERS = BASE_HEALTHCARE / "healthcare_all_duplicate_group_members.csv"

OUT_GPKG = BASE_HEALTHCARE / "healthcare_inventory_clean.gpkg"
OUT_CSV = BASE_HEALTHCARE / "healthcare_inventory_clean.csv"


def main():
    print("Loading preliminary healthcare inventory...")
    gdf = gpd.read_file(INPUT_INVENTORY)
    print(f"Total features: {len(gdf)}")

    # 1. Spatial Join to 2025 Ward Boundaries
    print("\nAssigning 2025 PMC Ward IDs (1-41)...")
    wards = gpd.read_file(INPUT_BOUNDARIES)
    wards["ward_id"] = wards["qwr"].astype(int)

    # Use representative point (lon, lat) to avoid multi-polygon boundary overlap edge cases
    pts = gdf.copy()
    pts["geometry"] = [
        Point(xy) for xy in zip(gdf["representative_lon"], gdf["representative_lat"])
    ]
    pts = pts.set_crs("EPSG:4326")

    joined = gpd.sjoin(pts[["source_key", "geometry"]], wards[["ward_id", "geometry"]], how="left", predicate="within")
    ward_lookup = joined.drop_duplicates(subset=["source_key"]).set_index("source_key")["ward_id"]
    gdf["ward_id"] = gdf["source_key"].map(ward_lookup)
    print(f"Features successfully assigned to a ward: {gdf['ward_id'].notna().sum()} / {len(gdf)}")

    # 2. Apply Manual Classification Decisions
    print("\nApplying manual classification decisions...")
    cls_decisions = pd.read_csv(INPUT_CLASSIFICATIONS)
    valid_updates = cls_decisions[cls_decisions["proposed_category"].notna()]
    cls_lookup = valid_updates.set_index("source_key")["proposed_category"].to_dict()

    applied_cls_count = 0
    for key, new_cat in cls_lookup.items():
        mask = gdf["source_key"] == key
        if mask.any():
            gdf.loc[mask, "facility_category"] = new_cat
            gdf.loc[mask, "classification_status"] = "manually_reviewed"
            applied_cls_count += 1
    print(f"Applied {applied_cls_count} manual classification updates.")

    # 3. Integrate Duplicate Register Decisions
    print("\nApplying duplicate register decisions...")
    members = pd.read_csv(INPUT_MEMBERS)
    member_lookup = members.set_index("source_key")

    # Categories considered non-primary alternate representations
    non_primary_roles = {
        "alternate_osm_representation",
        "facility_footprint",
        "healthcare_complex_footprint",
        "nested_emergency_feature",
        "hospital_footprint",
        "hospital_footprint_requires_offset_review"
    }

    gdf["duplicate_group_id"] = None
    gdf["member_role"] = "standalone_facility"
    gdf["facility_status"] = "primary_facility"
    gdf["is_primary_facility"] = True

    for _, mem_row in members.iterrows():
        key = mem_row["source_key"]
        mask = gdf["source_key"] == key
        if mask.any():
            role = mem_row["proposed_member_role"]
            group_id = mem_row["candidate_group_id"]
            
            gdf.loc[mask, "duplicate_group_id"] = group_id
            gdf.loc[mask, "member_role"] = role
            
            if role in non_primary_roles:
                gdf.loc[mask, "is_primary_facility"] = False
                gdf.loc[mask, "facility_status"] = "alternate_representation"
            else:
                gdf.loc[mask, "is_primary_facility"] = True
                gdf.loc[mask, "facility_status"] = "primary_facility"

    print("\nDuplicate status breakdown:")
    print(gdf["facility_status"].value_counts())
    print(f"\nTotal primary facilities for analysis: {gdf['is_primary_facility'].sum()}")
    print(f"Preserved alternate representations: {(~gdf['is_primary_facility']).sum()}")

    # 4. Save Clean Inventory
    print("\nSaving clean healthcare inventory...")
    if OUT_GPKG.exists():
        OUT_GPKG.unlink()

    gdf.to_file(OUT_GPKG, driver="GPKG")
    gdf.drop(columns="geometry").to_csv(OUT_CSV, index=False)
    print(f"Saved GPKG: {OUT_GPKG}")
    print(f"Saved CSV:  {OUT_CSV}")

    # 5. Summary Statistics
    primary_df = gdf[gdf["is_primary_facility"]]
    print("\n========== PRIMARY HEALTHCARE INVENTORY SUMMARY ==========")
    print(f"Total Unique Primary Sites: {len(primary_df)}")
    print("\nBreakdown by Facility Category:")
    print(primary_df["facility_category"].value_counts().to_string())

    print("\nTop 5 Wards by Facility Count:")
    print(primary_df["ward_id"].value_counts().head(5).to_string())

    print("\nBottom 5 Wards by Facility Count:")
    print(primary_df["ward_id"].value_counts().tail(5).to_string())
    print("\nProcessing complete. All original records preserved.")


if __name__ == "__main__":
    main()
