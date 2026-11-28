# GeoAI-Based Assessment of Urban Healthcare Accessibility & Decision Support System for Pune Municipal Corporation (PMC)

[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://pune-healthcare-accessibility-geoai-xvwfmkdgdbbtg5ytbrbqrr.streamlit.app/)

**🌐 Live Decision Support System:** [Open Interactive Web App](https://pune-healthcare-accessibility-geoai-xvwfmkdgdbbtg5ytbrbqrr.streamlit.app/)  
**Author:** Isha Rambhal  
**Research Area:** Pune Municipal Corporation (PMC), Maharashtra, India  
**Study Boundary:** PMC 2025 Electoral Wards (41 Prabhags, ~479.94 km²)  

---

## 📌 Project Overview

This MSc research project develops a reproducible **GeoAI and Spatial Network Analysis Framework** to evaluate urban healthcare accessibility disparities across Pune Municipal Corporation (PMC) and translate analytical findings into an interactive **Municipal Decision Support System (DSS)**.

### Key Research Objectives:
1. **Healthcare Inventory Extraction & Classification:** Mapped and classified 1,221 active primary healthcare facilities across 41 electoral wards.
2. **Network Routing & Closest Facility Analysis:** Calculated shortest-path road network driving distance and travel time from all 41 ward population centers to the nearest primary clinics and hospitals using Dijkstra's algorithm.
3. **Multi-Criteria Healthcare Accessibility Index (HAI):** Combined weighted healthcare supply capacity per 10,000 residents with road network travel impedance.
4. **Spatial Statistics & Hotspot Detection:** Applied Global Moran's I and Local Getis-Ord ($G_i^*$) statistics to detect statistically significant healthcare clusters and coldspots.
5. **Interactive Decision Support System (DSS):** Built a Streamlit web application featuring interactive GIS choropleth maps, driving route inspection, priority ranking, and real-time "What-If" facility allocation simulation.

---

## 🔄 Methodology & Workflow

```mermaid
flowchart LR
    A["Raw Spatial Data\n(PMC 2025 Wards, OSM,\nWorldPop 2025, Road Graph)"] --> B["Data Cleaning &\nDeduplication\n(1,221 Active Facilities)"]
    A --> C["Road Network\nExtraction\n(41,350 Nodes, 94,351 Edges)"]
    B --> D["Closest Facility\nNetwork Routing\n(Dijkstra Shortest Path)"]
    C --> D
    D --> E["Composite HAI &\nE2SFCA Modeling\n(Supply + Impedance)"]
    E --> F["GeoAI Spatial Stats\n(Moran's I & Getis-Ord Gi*)"]
    F --> G["Ward Prioritization &\nStreamlit DSS Web App"]
```

---

## 📊 Key Findings

| Metric | Result | Statistical Significance |
|---|---|---|
| **Evaluated Wards** | 41 Wards (100% coverage) | Fully verified |
| **Total Mapped Facilities** | 1,221 Primary Active Sites | 526 Hospitals, 433 Clinics & Primary Care, 262 Support |
| **Global Moran's I** | **0.4661** ($z = 4.29$) | **$p = 0.0010$** (Significant Spatial Clustering) |
| **Mean Driving Distance to Hospital** | **0.83 km** (range: 0.05 – 3.44 km) | 100% Complete Routes |
| **Mean Driving Distance to Clinic** | **1.04 km** (range: 0.00 – 3.84 km) | 100% Complete Routes |
| **Statistically Significant Hotspots ($G_i^*$)** | 7 Wards (e.g. Wards 24, 25, 26, 27) | $p < 0.05$ (Central Urban Core) |
| **Statistically Significant Coldspots ($G_i^*$)** | 12 Wards (e.g. Wards 40, 4, 38, 41, 3) | $p < 0.10$ (Peripheral / Outer Ring) |
| **High Planning Priority Wards** | 14 Wards | Urgent candidates for new public health facilities |
| **100m Grid Multimodal Gap (15-min Walk)** | **30.82% (945,861)** beyond hospital walk | vs. **100%** within 15-min drive (`50,390` WorldPop cells) |
| **Enhanced 2SFCA (30-min Catchment)** | Pearson $r = 0.7141$, $\rho = 0.7382$ vs. HAI | Captures cross-boundary ward sharing |
| **MCLP Optimal New Facilities (Top 10)** | **+132,511 residents** newly covered | Recovers **19.75%** of underserved >15m walk pop |

---

## 🗂️ Repository Architecture

```text
pune-healthcare-accessibility-geoai-1/
├── app.py                                   # Streamlit Decision Support System Application
├── requirements.txt                         # Pinned production dependencies (Python 3.11)
├── data/
│   ├── raw/                                 # Raw data (Boundaries, OSM, Roads, WorldPop, GHSL)
│   └── processed/
│       ├── accessibility/                   # Ward Healthcare Accessibility Index (CSV & GPKG)
│       ├── healthcare/                      # Clean Deduplicated Healthcare Inventory (1,221 sites)
│       ├── population/                      # Clipped WorldPop & Ward Zonal Population Stats
│       ├── roads/                           # Clean Connected Drive Network GraphML (41,350 nodes)
│       └── routing/                         # Ward Closest Facility Distances & Route Geometries
├── docs/                                    # Methodology and boundary decision records
└── src/
    ├── analysis/
    │   ├── compute_ward_healthcare_routing.py              # Closest facility shortest path routing
    │   ├── compute_healthcare_accessibility_index.py       # HAI index, Moran's I, and Gi* hotspots
    │   ├── compute_2sfca_accessibility.py                  # Enhanced 2SFCA (30-min Gaussian catchment)
    │   ├── compute_population_multimodal_accessibility.py  # 100m WorldPop walking vs. driving routing
    │   └── optimize_healthcare_locations.py                # MCLP Top 10 optimal facility locations
    └── data/
        ├── build_clean_healthcare_inventory.py         # Inventory classification and deduplication
        └── create_clean_road_network.py                # Graph extraction of primary connected network
```

---

## 🚀 Quickstart & Running the Application

### 1. Environment Setup
Clone this repository and ensure Python 3.11 is active:
```powershell
# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Launch the Decision Support System
Run the Streamlit application:
```powershell
streamlit run app.py
```
The application will open in your browser at `http://localhost:8501`.

---

## 📜 Citation & Attribution
- **Boundaries:** Pune Municipal Corporation (PMC) 2025 Electoral Wards via OpenCity.
- **Road Network & Facilities:** © OpenStreetMap contributors (ODbL).
- **Population:** WorldPop India 2025 (100m resolution).
