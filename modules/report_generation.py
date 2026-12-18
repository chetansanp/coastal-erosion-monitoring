"""
Report Generation Module.

Generates downloadable CSV summary reports and structured Markdown analysis
reports containing satellite metadata, erosion/accretion statistics, shoreline
displacement metrics, and scientific limitations.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict
import pandas as pd

import config


def build_summary_dataframe(
    region_name: str,
    year_t1: int,
    year_t2: int,
    index_name: str,
    threshold: float,
    cloud_cover_max: float,
    meta_t1: Dict[str, Any],
    meta_t2: Dict[str, Any],
    stats: Dict[str, Any],
    displacement: Dict[str, Any],
) -> pd.DataFrame:
    """
    Build a tidy Pandas DataFrame summarizing all analysis parameters and metrics.
    """
    rows = [
        ("Region", region_name, "text"),
        ("Start Period (T1)", str(year_t1), "year"),
        ("End Period (T2)", str(year_t2), "year"),
        ("Water Index Used", index_name, "index"),
        ("Water Threshold", str(threshold), "index units"),
        ("Max Cloud Cover Filter", str(cloud_cover_max), "%"),
        ("T1 Scenes Used", str(meta_t1.get("scene_count", "N/A")), "scenes"),
        ("T1 Mean Cloud Cover", str(meta_t1.get("mean_cloud_cover", "N/A")), "%"),
        ("T2 Scenes Used", str(meta_t2.get("scene_count", "N/A")), "scenes"),
        ("T2 Mean Cloud Cover", str(meta_t2.get("mean_cloud_cover", "N/A")), "%"),
        ("Total Land Area (T1)", f"{stats['total_land_t1_km2']:.4f}", "km²"),
        ("Total Land Area (T2)", f"{stats['total_land_t2_km2']:.4f}", "km²"),
        ("Stable Land Area", f"{stats['stable_land_km2']:.4f}", "km²"),
        ("Stable Water Area", f"{stats['stable_water_km2']:.4f}", "km²"),
        ("Erosion Area (Land Lost)", f"{stats['erosion_km2']:.4f}", "km²"),
        ("Erosion Area (Hectares)", f"{stats['erosion_ha']:.2f}", "ha"),
        ("Accretion Area (Land Gained)", f"{stats['accretion_km2']:.4f}", "km²"),
        ("Accretion Area (Hectares)", f"{stats['accretion_ha']:.2f}", "ha"),
        ("Net Coastal Change", f"{stats['net_change_km2']:+.4f}", "km²"),
        ("Net Land Change (%)", f"{stats['land_change_pct']:+.2f}", "%"),
        ("Mean Erosion Displacement", f"{displacement['mean_erosion_m']:.2f}", "m"),
        ("Max Erosion Displacement", f"{displacement['max_erosion_m']:.2f}", "m"),
        ("Mean Accretion Displacement", f"{displacement['mean_accretion_m']:.2f}", "m"),
        ("Max Accretion Displacement", f"{displacement['max_accretion_m']:.2f}", "m"),
        ("Net Mean Displacement", f"{displacement['net_mean_displacement_m']:+.2f}", "m"),
    ]
    return pd.DataFrame(rows, columns=["Metric", "Value", "Unit"])


def export_csv_report(df: pd.DataFrame, output_path: Path | None = None) -> Path:
    """
    Save the summary DataFrame to CSV and return the file path.
    """
    if output_path is None:
        output_path = config.OUTPUTS_DIR / "coastal_erosion_report.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    return output_path


def generate_markdown_report(
    region_name: str,
    year_t1: int,
    year_t2: int,
    index_name: str,
    threshold: float,
    cloud_cover_max: float,
    meta_t1: Dict[str, Any],
    meta_t2: Dict[str, Any],
    stats: Dict[str, Any],
    displacement: Dict[str, Any],
    output_path: Path | None = None,
) -> tuple[str, Path]:
    """
    Generate a comprehensive Markdown analysis report and save it to disk.

    Returns:
        Tuple of (markdown_text, saved_file_path).
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    trend = "Net Accretion (Land Gain)" if stats["net_change_km2"] >= 0 else "Net Erosion (Land Loss)"

    report_md = f"""# Coastal Erosion & Accretion Analysis Report

**Generated:** {timestamp}  
**Study Region:** {region_name}  
**Comparison Periods:** {year_t1} (T1) vs. {year_t2} (T2)  
**Overall Coastal Trend:** **{trend}**

---

## 1. Satellite Data Summary (Sentinel-2 SR Harmonized)

| Parameter | Period 1 ({year_t1}) | Period 2 ({year_t2}) |
|---|---|---|
| Scenes Filtered | {meta_t1.get("scene_count", "N/A")} | {meta_t2.get("scene_count", "N/A")} |
| Mean Scene Cloud Cover (%) | {meta_t1.get("mean_cloud_cover", "N/A")} | {meta_t2.get("mean_cloud_cover", "N/A")} |
| Date Range Observed | {meta_t1.get("first_date", "N/A")} to {meta_t1.get("last_date", "N/A")} | {meta_t2.get("first_date", "N/A")} to {meta_t2.get("last_date", "N/A")} |
| Max Cloud Filter | < {cloud_cover_max}% | < {cloud_cover_max}% |
| Water Index & Threshold | {index_name} (> {threshold}) | {index_name} (> {threshold}) |

---

## 2. Erosion & Accretion Area Statistics

| Metric | Value |
|---|---|
| Total Land Area ({year_t1}) | {stats['total_land_t1_km2']:.4f} km² |
| Total Land Area ({year_t2}) | {stats['total_land_t2_km2']:.4f} km² |
| Stable Land Area | {stats['stable_land_km2']:.4f} km² |
| Stable Water Area | {stats['stable_water_km2']:.4f} km² |
| **Erosion (Land Lost)** | **{stats['erosion_km2']:.4f} km² ({stats['erosion_ha']:.2f} ha)** |
| **Accretion (Land Gained)** | **{stats['accretion_km2']:.4f} km² ({stats['accretion_ha']:.2f} ha)** |
| **Net Coastal Change** | **{stats['net_change_km2']:+.4f} km² ({stats['land_change_pct']:+.2f}%)** |

---

## 3. Shoreline Displacement Estimates (Meters)

| Displacement Metric | Value (m) |
|---|---|
| Mean Erosion Retreat | {displacement['mean_erosion_m']:.2f} m |
| Maximum Erosion Retreat | {displacement['max_erosion_m']:.2f} m |
| Mean Accretion Advance | {displacement['mean_accretion_m']:.2f} m |
| Maximum Accretion Advance | {displacement['max_accretion_m']:.2f} m |
| Net Mean Displacement | {displacement['net_mean_displacement_m']:+.2f} m |

---

## 4. Methodology Summary

1. **Data Collection:** Sentinel-2 Level-2A (`COPERNICUS/S2_SR_HARMONIZED`) imagery filtered by region, date window, and cloud cover.
2. **Preprocessing:** Cloud, cirrus, and cloud-shadow masking via `QA60` and Scene Classification Layer (`SCL`), reflectance scaling (`0.0001`), and median compositing.
3. **Water Index:** Computation of NDWI (`(B3 - B8) / (B3 + B8)`) and MNDWI (`(B3 - B11) / (B3 + B11)`) with binary thresholding.
4. **Shoreline Extraction:** Morphological boundary extraction (`water_mask - focalMin(1)`) and vectorization.
5. **Change Detection & Displacement:** Pixel-wise T1/T2 comparison and Euclidean `fastDistanceTransform` shoreline displacement estimation.

---

## 5. Scientific Limitations & Interpretation Notes

- **Tidal Variation:** Sentinel-2 acquires imagery at ~10:30 AM local solar time regardless of tidal stage. Intertidal flats exposed at low tide vs. submerged at high tide can appear as apparent accretion or erosion. Median compositing and matching seasonal windows mitigate but do not eliminate tidal bias.
- **Spatial Resolution:** Sentinel-2 RGB/NIR bands have 10 m resolution and SWIR1 (`B11`, used in MNDWI) has 20 m resolution. Shoreline displacements smaller than ~10–20 m fall within sub-pixel uncertainty.
- **Cloud Cover & Turbidity:** Persistent monsoon clouds can reduce available scenes, and high suspended sediment in river deltas can alter water index values near the threshold.
- **Seasonal Vegetation:** Mangrove/marsh phenology changes across seasons can shift apparent land-water boundaries.
"""

    if output_path is None:
        output_path = config.OUTPUTS_DIR / "coastal_erosion_analysis_report.md"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report_md, encoding="utf-8")
    return report_md, output_path
