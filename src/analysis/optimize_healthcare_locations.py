"""Healthcare Location Optimisation (Maximal Covering Location Problem - MCLP).

Identifies the top 10 optimal locations for new primary healthcare centres in Pune
to maximize newly covered population among residents currently >15 minutes walk
from any existing primary care facility (hospital or clinic).

Also exports a lightweight 500 m underserved population hotspot grid for
fast interactive web visualization.

Outputs:
- data/processed/accessibility/optimal_facility_locations.csv
- data/processed/accessibility/underserved_grid_500m.csv
"""

from pathlib import Path
import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd

PROJECT = Path(__file__).resolve().parents[2]

CELLS_CSV = PROJECT / "data/processed/accessibility/worldpop_100m_accessibility.csv"
ROAD_GRAPH_FILE = PROJECT / "data/processed/roads/pmc_roads_largest_component.graphml"

OUT_OPT_CSV = PROJECT / "data/processed/accessibility/optimal_facility_locations.csv"
OUT_GRID500_CSV = PROJECT / "data/processed/accessibility/underserved_grid_500m.csv"

WALK_SPEED_MPS = 4.5 * 1000.0 / 3600.0  # 1.25 m/s
CUTOFF_SEC = 15.0 * 60.0                # 15-minute walking catchment
TOP_K_SITES = 10


def main():
    print("=" * 65)
    print("PMC 2025: HEALTHCARE LOCATION OPTIMISATION (15-MIN WALK MCLP)")
    print("=" * 65)

    cells = pd.read_csv(CELLS_CSV)
    underserved = cells[cells["walk_prim_min"] > 15.0].copy().reset_index(drop=True)
    total_underserved_pop = underserved["pop"].sum()
    print(f"Underserved 100m cells (>15m walk): {len(underserved):,} (Pop: {total_underserved_pop:,.0f})")

    # Aggregate underserved cells to ~500m grid (~0.0045 deg) for candidate generation & web map
    underserved["gx"] = (underserved["lon"] / 0.0045).round().astype(int)
    underserved["gy"] = (underserved["lat"] / 0.0045).round().astype(int)

    grid500 = (
        underserved.groupby(["gx", "gy"], as_index=False)
        .agg(
            ward_id=("ward_id", lambda s: int(s.mode().iloc[0])),
            lon=("lon", "mean"),
            lat=("lat", "mean"),
            underserved_pop=("pop", "sum"),
            mean_walk_prim_min=("walk_prim_min", "mean"),
            mean_walk_hosp_min=("walk_hosp_min", "mean"),
        )
        .sort_values("underserved_pop", ascending=False)
        .reset_index(drop=True)
    )
    grid500_out = grid500[["ward_id", "lon", "lat", "underserved_pop", "mean_walk_prim_min", "mean_walk_hosp_min"]].copy()
    grid500_out["lon"] = grid500_out["lon"].round(5)
    grid500_out["lat"] = grid500_out["lat"].round(5)
    grid500_out["underserved_pop"] = grid500_out["underserved_pop"].round(1)
    grid500_out["mean_walk_prim_min"] = grid500_out["mean_walk_prim_min"].round(1)
    grid500_out["mean_walk_hosp_min"] = grid500_out["mean_walk_hosp_min"].round(1)
    grid500_out.to_csv(OUT_GRID500_CSV, index=False)
    print(f"Saved 500m underserved grid: {OUT_GRID500_CSV} ({len(grid500_out):,} clusters)")

    # Build undirected walking graph
    print("Loading road network for MCLP walking catchment optimisation...")
    G = ox.io.load_graphml(ROAD_GRAPH_FILE)
    G_walk = nx.Graph()
    for u, v, data in G.edges(data=True):
        w_sec = float(data.get("length", 0.0)) / WALK_SPEED_MPS
        if not G_walk.has_edge(u, v) or w_sec < G_walk[u][v]["walk_time"]:
            G_walk.add_edge(u, v, walk_time=w_sec)

    # Top 150 highest-demand 500m cluster centroids as candidate facility sites
    candidates = grid500.head(150).copy().reset_index(drop=True)
    candidates["cand_node"] = ox.distance.nearest_nodes(
        G, X=candidates["lon"].values, Y=candidates["lat"].values
    )

    # Map road_node -> list of underserved cell indices for fast coverage lookup
    node_to_cells = {}
    for idx, rnode in enumerate(underserved["road_node"].values):
        node_to_cells.setdefault(int(rnode), []).append(idx)

    cell_pops = underserved["pop"].values

    print(f"Evaluating {len(candidates)} candidate road hubs...")
    cand_coverage = []
    for _, crow in candidates.iterrows():
        c_node = int(crow["cand_node"])
        reachable = nx.single_source_dijkstra_path_length(
            G_walk, c_node, cutoff=CUTOFF_SEC, weight="walk_time"
        )
        covered_idx = set()
        for r_node in reachable.keys():
            if r_node in node_to_cells:
                covered_idx.update(node_to_cells[r_node])
        cand_coverage.append(covered_idx)

    # Greedy Maximal Covering Location Problem (MCLP)
    uncovered = np.ones(len(underserved), dtype=bool)
    selected_rows = []
    cum_covered = 0.0

    for rank in range(1, TOP_K_SITES + 1):
        best_i = -1
        best_gain = -1.0
        best_set = set()

        for i, cov_set in enumerate(cand_coverage):
            if not cov_set:
                continue
            idx_arr = np.fromiter(cov_set, dtype=int)
            gain = float(cell_pops[idx_arr][uncovered[idx_arr]].sum())
            if gain > best_gain:
                best_gain = gain
                best_i = i
                best_set = cov_set

        if best_i == -1 or best_gain <= 0:
            break

        # Mark newly covered cells
        idx_arr = np.fromiter(best_set, dtype=int)
        uncovered[idx_arr] = False
        cum_covered += best_gain

        crow = candidates.iloc[best_i]
        selected_rows.append({
            "site_rank": rank,
            "ward_id": int(crow["ward_id"]),
            "lon": round(float(crow["lon"]), 5),
            "lat": round(float(crow["lat"]), 5),
            "newly_covered_pop": round(best_gain, 1),
            "cumulative_covered_pop": round(cum_covered, 1),
            "pct_underserved_recovered": round(100.0 * cum_covered / total_underserved_pop, 2),
        })

    opt_df = pd.DataFrame(selected_rows)
    opt_df.to_csv(OUT_OPT_CSV, index=False)
    print(f"\nSaved optimal sites: {OUT_OPT_CSV}")
    print("\n=== TOP 10 OPTIMAL NEW FACILITY LOCATIONS (15-MIN WALK) ===")
    print(opt_df.to_string(index=False))


if __name__ == "__main__":
    main()
