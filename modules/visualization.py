"""
Visualization Module.

Provides interactive Geemap/Folium maps (with legends and scale controls),
Plotly charts for the Streamlit dashboard, Matplotlib high-DPI chart exports
for reports/presentations, and Earth Engine thumbnail downloaders.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional
import urllib.request

import ee
import geemap
import matplotlib.pyplot as plt
import numpy as np
import plotly.graph_objects as go

import config


# Earth Engine visualization parameter presets
RGB_VIS_PARAMS = {
    "bands": [config.BANDS["RED"], config.BANDS["GREEN"], config.BANDS["BLUE"]],
    "min": 0.02,
    "max": 0.30,
    "gamma": 1.2,
}

WATER_INDEX_VIS_PARAMS = {
    "min": -0.6,
    "max": 0.8,
    "palette": ["#8c510a", "#d8b365", "#f6e8c3", "#c7eae5", "#5ab4ac", "#01665e"],
}

CHANGE_VIS_PARAMS = {
    "min": 2,
    "max": 3,
    "palette": [config.COLORS["erosion"], config.COLORS["accretion"]],
}


def build_comparison_map(
    composite_t1: ee.Image,
    composite_t2: ee.Image,
    index_t1: ee.Image,
    index_t2: ee.Image,
    index_name: str,
    year_t1: int,
    year_t2: int,
    center: List[float],
    zoom: int = 11,
) -> geemap.Map:
    """
    Build an interactive Geemap map comparing Period 1 and Period 2 Sentinel-2
    RGB composites and water index layers.
    """
    m = geemap.Map(center=center, zoom=zoom)
    m.add_basemap("HYBRID")

    m.addLayer(composite_t1, RGB_VIS_PARAMS, f"Sentinel-2 RGB ({year_t1})", True)
    m.addLayer(composite_t2, RGB_VIS_PARAMS, f"Sentinel-2 RGB ({year_t2})", True)
    m.addLayer(index_t1.select(index_name), WATER_INDEX_VIS_PARAMS, f"{index_name} ({year_t1})", False)
    m.addLayer(index_t2.select(index_name), WATER_INDEX_VIS_PARAMS, f"{index_name} ({year_t2})", False)

    m.add_colorbar(
        WATER_INDEX_VIS_PARAMS,
        label=f"{index_name} Value (Water > 0)",
        layer_name=f"{index_name} ({year_t2})",
    )
    m.addLayerControl()
    return m


def build_change_detection_map(
    composite_t2: ee.Image,
    change_image: ee.Image,
    shoreline_t1: ee.Image,
    shoreline_t2: ee.Image,
    year_t1: int,
    year_t2: int,
    center: List[float],
    zoom: int = 11,
) -> geemap.Map:
    """
    Build an interactive Geemap map highlighting Erosion (Red), Accretion (Green),
    and extracted T1/T2 shoreline boundaries with legend and scale bar.
    """
    m = geemap.Map(center=center, zoom=zoom)
    m.add_basemap("SATELLITE")

    m.addLayer(composite_t2, RGB_VIS_PARAMS, f"Sentinel-2 RGB ({year_t2})", True)

    # Mask out stable classes (0 and 1) so only Erosion (2) and Accretion (3) overlay cleanly
    erosion_accretion = change_image.updateMask(change_image.gte(2))
    m.addLayer(
        erosion_accretion,
        CHANGE_VIS_PARAMS,
        "Erosion & Accretion Zones",
        True,
    )

    m.addLayer(
        shoreline_t1,
        {"palette": [config.COLORS["shoreline_t1"]]},
        f"Shoreline {year_t1} (T1)",
        True,
    )
    m.addLayer(
        shoreline_t2,
        {"palette": [config.COLORS["shoreline_t2"]]},
        f"Shoreline {year_t2} (T2)",
        True,
    )

    legend_dict = {
        "Erosion (Land Lost)": config.COLORS["erosion"],
        "Accretion (Land Gained)": config.COLORS["accretion"],
        f"Shoreline {year_t1}": config.COLORS["shoreline_t1"],
        f"Shoreline {year_t2}": config.COLORS["shoreline_t2"],
    }
    m.add_legend(title="Coastal Change Legend", legend_dict=legend_dict)
    m.addLayerControl()
    return m


# ---------------------------------------------------------------------------
# Plotly Interactive Charts (for Streamlit)
# ---------------------------------------------------------------------------

def create_erosion_accretion_plotly(stats: Dict[str, Any], year_t1: int, year_t2: int) -> go.Figure:
    """Create a Plotly bar chart comparing Erosion, Accretion, and Net Change (km²)."""
    categories = ["Erosion (Land Lost)", "Accretion (Land Gained)", "Net Coastal Change"]
    values = [stats["erosion_km2"], stats["accretion_km2"], stats["net_change_km2"]]
    colors = [
        config.COLORS["erosion"],
        config.COLORS["accretion"],
        "#1f77b4" if stats["net_change_km2"] >= 0 else "#ff7f0e",
    ]

    fig = go.Figure(
        data=[
            go.Bar(
                x=categories,
                y=values,
                marker_color=colors,
                text=[f"{v:+.4f} km²" if i == 2 else f"{v:.4f} km²" for i, v in enumerate(values)],
                textposition="outside",
            )
        ]
    )
    fig.update_layout(
        title=f"Coastal Erosion vs. Accretion ({year_t1} – {year_t2})",
        yaxis_title="Area (km²)",
        template="plotly_white",
        height=400,
    )
    return fig


def create_land_water_plotly(stats: Dict[str, Any], year_t1: int, year_t2: int) -> go.Figure:
    """Create a grouped bar chart comparing Total Land Area at T1 vs T2."""
    fig = go.Figure(
        data=[
            go.Bar(
                name=f"Period 1 ({year_t1})",
                x=["Total Land Area", "Erosion / Accretion"],
                y=[stats["total_land_t1_km2"], stats["erosion_km2"]],
                marker_color="#ff7f0e",
            ),
            go.Bar(
                name=f"Period 2 ({year_t2})",
                x=["Total Land Area", "Erosion / Accretion"],
                y=[stats["total_land_t2_km2"], stats["accretion_km2"]],
                marker_color="#2ca02c",
            ),
        ]
    )
    fig.update_layout(
        title=f"Land Area Comparison: {year_t1} vs {year_t2}",
        yaxis_title="Area (km²)",
        barmode="group",
        template="plotly_white",
        height=400,
    )
    return fig


def create_displacement_plotly(displacement_samples: List[float], year_t1: int, year_t2: int) -> go.Figure:
    """Create a Plotly histogram of shoreline displacement in meters."""
    fig = go.Figure()
    if displacement_samples:
        arr = np.array(displacement_samples)
        fig.add_trace(
            go.Histogram(
                x=arr[arr < 0],
                name="Erosion (Retreat, m)",
                marker_color=config.COLORS["erosion"],
                opacity=0.75,
            )
        )
        fig.add_trace(
            go.Histogram(
                x=arr[arr >= 0],
                name="Accretion (Advance, m)",
                marker_color=config.COLORS["accretion"],
                opacity=0.75,
            )
        )
    fig.update_layout(
        title=f"Shoreline Displacement Distribution ({year_t1} → {year_t2})",
        xaxis_title="Displacement (meters; negative = erosion, positive = accretion)",
        yaxis_title="Sampled Shoreline Points",
        barmode="overlay",
        template="plotly_white",
        height=400,
    )
    return fig


# ---------------------------------------------------------------------------
# Matplotlib High-DPI PNG Charts (for Reports & PowerPoint)
# ---------------------------------------------------------------------------

def save_charts_png(
    stats: Dict[str, Any],
    displacement: Dict[str, Any],
    year_t1: int,
    year_t2: int,
    region_name: str,
    output_dir: Path = config.OUTPUTS_DIR,
) -> Dict[str, Path]:
    """
    Generate and save high-resolution Matplotlib PNG charts to `output_dir`.

    Returns:
        Dictionary mapping chart name to saved Path.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    saved: Dict[str, Path] = {}

    # 1. Erosion vs Accretion Bar Chart
    fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=200)
    labels = ["Erosion\n(Land Lost)", "Accretion\n(Land Gained)", "Net Change"]
    values = [stats["erosion_km2"], stats["accretion_km2"], stats["net_change_km2"]]
    bar_colors = [
        config.COLORS["erosion"],
        config.COLORS["accretion"],
        "#1f77b4" if stats["net_change_km2"] >= 0 else "#ff7f0e",
    ]
    bars = ax.bar(labels, values, color=bar_colors, width=0.52, edgecolor="#222222", linewidth=0.7)
    ax.axhline(0, color="#444444", linewidth=0.9)
    ax.set_ylabel("Area (km²)", fontsize=10, fontweight="bold")
    ax.set_title(f"{region_name}\nErosion vs. Accretion ({year_t1}–{year_t2})", fontsize=11, fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    for bar, val in zip(bars, values):
        va = "bottom" if val >= 0 else "top"
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val,
            f"{val:.4f} km²",
            ha="center",
            va=va,
            fontsize=9,
            fontweight="bold",
        )
    plt.tight_layout()
    bar_path = output_dir / "erosion_accretion_chart.png"
    fig.savefig(bar_path, dpi=200)
    plt.close(fig)
    saved["erosion_accretion_chart"] = bar_path

    # 2. Shoreline Displacement Histogram
    samples = displacement.get("displacement_samples_m", [])
    fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=200)
    if samples:
        arr = np.array(samples)
        neg = arr[arr < 0]
        pos = arr[arr >= 0]
        if len(neg):
            ax.hist(neg, bins=20, color=config.COLORS["erosion"], alpha=0.75, label="Erosion (Retreat)")
        if len(pos):
            ax.hist(pos, bins=20, color=config.COLORS["accretion"], alpha=0.75, label="Accretion (Advance)")
        ax.axvline(0, color="#111111", linestyle="--", linewidth=1.0)
        ax.legend()
    else:
        ax.text(0.5, 0.5, "No displacement samples available", ha="center", va="center", transform=ax.transAxes)
    ax.set_xlabel("Shoreline Displacement (meters)", fontsize=10, fontweight="bold")
    ax.set_ylabel("Frequency (Shoreline Pixels)", fontsize=10, fontweight="bold")
    ax.set_title(f"Shoreline Displacement Distribution ({year_t1} → {year_t2})", fontsize=11, fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    disp_path = output_dir / "displacement_histogram.png"
    fig.savefig(disp_path, dpi=200)
    plt.close(fig)
    saved["displacement_histogram"] = disp_path

    return saved


def download_ee_thumbnail(
    image: ee.Image,
    vis_params: Dict[str, Any],
    aoi: ee.Geometry,
    out_path: Path,
    dimensions: int = 800,
) -> Optional[Path]:
    """
    Download a real PNG thumbnail of an Earth Engine image for reports/presentations.
    Returns the output Path on success, or None if thumbnail generation fails.
    """
    try:
        params = {
            **vis_params,
            "region": aoi,
            "dimensions": dimensions,
            "format": "png",
        }
        url = image.getThumbURL(params)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(url, str(out_path))
        return out_path
    except Exception:
        return None
