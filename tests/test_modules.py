"""
Automated test suite for Coastal Erosion Monitoring modules.

Run offline unit tests:
    pytest -v -m "not gee"

Run full suite including live Google Earth Engine integration tests:
    pytest -v
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import pytest

import config
from modules.data_collection import (
    build_year_date_range,
    create_aoi_geometry,
    get_collection_metadata,
    get_sentinel2_collection,
    initialize_gee,
)
from modules.preprocessing import create_clean_composite
from modules.water_index import (
    add_water_indices_ee,
    compute_mndwi_array,
    compute_ndwi_array,
    create_water_mask_array,
    create_water_mask_ee,
)
from modules.shoreline_extraction import (
    extract_shoreline_edges_array,
    extract_shoreline_raster_ee,
)
from modules.change_detection import (
    CLASS_ACCRETION,
    CLASS_EROSION,
    CLASS_STABLE_LAND,
    CLASS_STABLE_WATER,
    classify_coastal_change_array,
    classify_coastal_change_ee,
    compute_change_statistics_array,
    compute_change_statistics_ee,
    compute_shoreline_displacement_array,
)
from modules.visualization import save_charts_png
from modules.report_generation import (
    build_summary_dataframe,
    export_csv_report,
    generate_markdown_report,
)


# ---------------------------------------------------------------------------
# Unit Tests (No GEE Authentication Required)
# ---------------------------------------------------------------------------

def test_build_year_date_range():
    start, end = build_year_date_range(2020, 1, 4)
    assert start == "2020-01-01"
    assert end == "2020-04-30"

    # Leap year February check
    start_feb, end_feb = build_year_date_range(2024, 2, 2)
    assert start_feb == "2024-02-01"
    assert end_feb == "2024-02-29"

    with pytest.raises(ValueError):
        build_year_date_range(2020, 6, 3)


def test_water_index_calculations():
    # Water pixel: High Green (0.12), Low NIR (0.02), Low SWIR1 (0.01)
    # Land pixel:  Low Green (0.06), High NIR (0.30), High SWIR1 (0.24)
    green = np.array([[0.12, 0.06], [0.0, 0.10]])
    nir = np.array([[0.02, 0.30], [0.0, 0.10]])
    swir1 = np.array([[0.01, 0.24], [0.0, 0.10]])

    ndwi = compute_ndwi_array(green, nir)
    mndwi = compute_mndwi_array(green, swir1)

    assert ndwi[0, 0] > 0.5      # Water
    assert ndwi[0, 1] < -0.5     # Land
    assert ndwi[1, 0] == 0.0     # Division-by-zero safe
    assert mndwi[0, 0] > 0.7     # Water
    assert mndwi[0, 1] < -0.5    # Land

    mask = create_water_mask_array(mndwi, threshold=0.0)
    assert mask[0, 0] == 1
    assert mask[0, 1] == 0


def test_shoreline_extraction_and_change_detection():
    # 5x5 grid: columns 0..1 are Land (0), columns 2..4 are Water (1) in T1
    mask_t1 = np.array([
        [0, 0, 1, 1, 1],
        [0, 0, 1, 1, 1],
        [0, 0, 1, 1, 1],
        [0, 0, 1, 1, 1],
        [0, 0, 1, 1, 1],
    ], dtype=np.uint8)

    # In T2: column 1 eroded to Water (1) in rows 0..1; column 2 accreted to Land (0) in rows 3..4
    mask_t2 = np.array([
        [0, 1, 1, 1, 1],
        [0, 1, 1, 1, 1],
        [0, 0, 1, 1, 1],
        [0, 0, 0, 1, 1],
        [0, 0, 0, 1, 1],
    ], dtype=np.uint8)

    shore_t1 = extract_shoreline_edges_array(mask_t1)
    shore_t2 = extract_shoreline_edges_array(mask_t2)

    # T1 shoreline should be along column 2
    assert np.all(shore_t1[:, 2] == 1)
    assert np.sum(shore_t1) == 5

    change = classify_coastal_change_array(mask_t1, mask_t2)
    assert np.sum(change == CLASS_EROSION) == 2
    assert np.sum(change == CLASS_ACCRETION) == 2
    assert np.sum(change == CLASS_STABLE_LAND) == 8
    assert np.sum(change == CLASS_STABLE_WATER) == 13

    stats = compute_change_statistics_array(change, pixel_size_m=10.0)
    assert stats["erosion_km2"] == pytest.approx(0.0002)
    assert stats["accretion_km2"] == pytest.approx(0.0002)
    assert stats["net_change_km2"] == pytest.approx(0.0)

    disp = compute_shoreline_displacement_array(shore_t1, shore_t2, mask_t1, pixel_size_m=10.0)
    assert disp["mean_erosion_m"] > 0
    assert disp["mean_accretion_m"] > 0
    assert len(disp["displacement_samples_m"]) == int(np.sum(shore_t2))


def test_visualization_and_report_generation(tmp_path: Path):
    stats = {
        "stable_land_km2": 12.5,
        "stable_water_km2": 20.0,
        "erosion_km2": 1.25,
        "accretion_km2": 0.85,
        "erosion_ha": 125.0,
        "accretion_ha": 85.0,
        "net_change_km2": -0.40,
        "net_change_ha": -40.0,
        "total_land_t1_km2": 13.75,
        "total_land_t2_km2": 13.35,
        "land_change_pct": -2.91,
    }
    disp = {
        "mean_erosion_m": 28.4,
        "max_erosion_m": 95.0,
        "mean_accretion_m": 19.2,
        "max_accretion_m": 60.0,
        "net_mean_displacement_m": -6.5,
        "displacement_samples_m": [-30.0, -20.0, -10.0, 15.0, 25.0],
    }
    meta_t1 = {"scene_count": 12, "mean_cloud_cover": 8.4, "first_date": "2019-01-05", "last_date": "2019-04-25"}
    meta_t2 = {"scene_count": 14, "mean_cloud_cover": 6.1, "first_date": "2024-01-03", "last_date": "2024-04-28"}

    charts = save_charts_png(stats, disp, 2019, 2024, "Test Region", output_dir=tmp_path)
    assert charts["erosion_accretion_chart"].exists()
    assert charts["displacement_histogram"].exists()

    df = build_summary_dataframe("Test Region", 2019, 2024, "MNDWI", 0.0, 20.0, meta_t1, meta_t2, stats, disp)
    assert isinstance(df, pd.DataFrame)
    assert len(df) >= 20

    csv_path = export_csv_report(df, output_path=tmp_path / "report.csv")
    assert csv_path.exists()

    md_text, md_path = generate_markdown_report(
        "Test Region", 2019, 2024, "MNDWI", 0.0, 20.0, meta_t1, meta_t2, stats, disp,
        output_path=tmp_path / "report.md"
    )
    assert md_path.exists()
    assert "Coastal Erosion & Accretion Analysis Report" in md_text


# ---------------------------------------------------------------------------
# Live Google Earth Engine Integration Test (Skipped if GEE not authenticated)
# ---------------------------------------------------------------------------

@pytest.mark.gee
def test_live_gee_sentinel2_pipeline():
    ok, msg = initialize_gee()
    if not ok:
        pytest.skip(f"GEE not authenticated: {msg}")

    region = config.COASTAL_REGIONS["Sundarbans Delta (West Bengal, India)"]
    aoi = create_aoi_geometry(region["bbox"])
    col_t1 = get_sentinel2_collection(aoi, "2019-01-01", "2019-04-30", 20)
    col_t2 = get_sentinel2_collection(aoi, "2024-01-01", "2024-04-30", 20)

    meta_t1 = get_collection_metadata(col_t1)
    assert meta_t1["scene_count"] > 0

    comp_t1 = add_water_indices_ee(create_clean_composite(col_t1, aoi))
    comp_t2 = add_water_indices_ee(create_clean_composite(col_t2, aoi))

    mask_t1 = create_water_mask_ee(comp_t1, "MNDWI", 0.0)
    mask_t2 = create_water_mask_ee(comp_t2, "MNDWI", 0.0)

    shore_t1 = extract_shoreline_raster_ee(mask_t1)
    assert shore_t1 is not None

    change_img = classify_coastal_change_ee(mask_t1, mask_t2)
    stats = compute_change_statistics_ee(change_img, aoi, scale=30)
    assert stats["erosion_km2"] >= 0.0
    assert stats["accretion_km2"] >= 0.0
