"""
Change Detection & Erosion/Accretion Analysis Module.

Compares two binary water masks (T1 = Start Period, T2 = End Period) to:
1. Classify Stable Land, Stable Water, Erosion, and Accretion zones.
2. Compute exact areas in km² and hectares.
3. Estimate shoreline displacement in meters using Euclidean distance transforms.
"""
from __future__ import annotations

from typing import Any, Dict, List
import ee
import numpy as np

import config

# Change class codes
CLASS_STABLE_LAND = 0
CLASS_STABLE_WATER = 1
CLASS_EROSION = 2     # Land at T1 -> Water at T2
CLASS_ACCRETION = 3   # Water at T1 -> Land at T2

CLASS_LABELS = {
    CLASS_STABLE_LAND: "Stable Land",
    CLASS_STABLE_WATER: "Stable Water",
    CLASS_EROSION: "Erosion",
    CLASS_ACCRETION: "Accretion",
}


def classify_coastal_change_ee(mask_t1: ee.Image, mask_t2: ee.Image) -> ee.Image:
    """
    Classify pixel-wise coastal change between Period 1 (T1) and Period 2 (T2).

    Encoding:
        0 = Stable Land  (T1=0, T2=0)
        1 = Stable Water (T1=1, T2=1)
        2 = Erosion      (T1=0, T2=1) -> Land lost to water
        3 = Accretion    (T1=1, T2=0) -> Water gained as land

    Args:
        mask_t1: Binary water mask for Period 1.
        mask_t2: Binary water mask for Period 2.

    Returns:
        Single-band ee.Image named 'change_class' with values in {0, 1, 2, 3}.
    """
    t1 = mask_t1.unmask(0).eq(1)
    t2 = mask_t2.unmask(0).eq(1)

    change = (
        ee.Image(CLASS_STABLE_LAND)
        .where(t1.And(t2), CLASS_STABLE_WATER)
        .where(t1.Not().And(t2), CLASS_EROSION)
        .where(t1.And(t2.Not()), CLASS_ACCRETION)
        .rename("change_class")
        .toByte()
    )
    return change


def compute_change_statistics_ee(
    change_image: ee.Image,
    aoi: ee.Geometry,
    scale: int = config.DEFAULT_SCALE_METERS,
) -> Dict[str, Any]:
    """
    Calculate area statistics (in km² and hectares) for each coastal change class.

    Args:
        change_image: Classified change ee.Image from `classify_coastal_change_ee`.
        aoi: Area of interest ee.Geometry.
        scale: Spatial resolution in meters.

    Returns:
        Dictionary with areas (km² and ha), net change, and percentage metrics.
    """
    area_image = ee.Image.pixelArea().divide(1e6).addBands(change_image)  # Area in km²

    grouped = area_image.reduceRegion(
        reducer=ee.Reducer.sum().group(groupField=1, groupName="class"),
        geometry=aoi,
        scale=scale,
        maxPixels=config.MAX_PIXELS,
        bestEffort=True,
    ).getInfo()

    areas_km2 = {label: 0.0 for label in CLASS_LABELS.values()}
    for item in grouped.get("groups", []):
        cls_id = int(item["class"])
        label = CLASS_LABELS.get(cls_id)
        if label:
            areas_km2[label] = round(float(item["sum"]), 4)

    erosion_km2 = areas_km2["Erosion"]
    accretion_km2 = areas_km2["Accretion"]
    stable_land_km2 = areas_km2["Stable Land"]
    stable_water_km2 = areas_km2["Stable Water"]

    total_land_t1_km2 = round(stable_land_km2 + erosion_km2, 4)
    total_land_t2_km2 = round(stable_land_km2 + accretion_km2, 4)
    net_change_km2 = round(accretion_km2 - erosion_km2, 4)
    land_change_pct = (
        round((net_change_km2 / total_land_t1_km2) * 100.0, 2)
        if total_land_t1_km2 > 0
        else 0.0
    )

    return {
        "stable_land_km2": stable_land_km2,
        "stable_water_km2": stable_water_km2,
        "erosion_km2": erosion_km2,
        "accretion_km2": accretion_km2,
        "erosion_ha": round(erosion_km2 * 100.0, 2),
        "accretion_ha": round(accretion_km2 * 100.0, 2),
        "net_change_km2": net_change_km2,
        "net_change_ha": round(net_change_km2 * 100.0, 2),
        "total_land_t1_km2": total_land_t1_km2,
        "total_land_t2_km2": total_land_t2_km2,
        "land_change_pct": land_change_pct,
    }


def compute_shoreline_displacement_ee(
    shoreline_t1: ee.Image,
    shoreline_t2: ee.Image,
    mask_t1: ee.Image,
    aoi: ee.Geometry,
    scale: int = config.DEFAULT_SCALE_METERS,
    max_distance_pixels: int = 256,
) -> Dict[str, Any]:
    """
    Estimate shoreline displacement in meters between T1 and T2 shorelines.

    Methodology:
        Computes Euclidean distance (in meters) from the T1 shoreline raster
        using `fastDistanceTransform`. At each T2 shoreline pixel:
          - If it lies on T1 Land (mask_t1 == 0), the shoreline retreated landward (Erosion).
          - If it lies on T1 Water (mask_t1 == 1), the shoreline advanced seaward (Accretion).

    Args:
        shoreline_t1: Binary raster of T1 shoreline (1 at shoreline, masked elsewhere).
        shoreline_t2: Binary raster of T2 shoreline (1 at shoreline, masked elsewhere).
        mask_t1: Binary water mask at T1 (1 = Water, 0 = Land).
        aoi: Area of interest ee.Geometry.
        scale: Pixel resolution in meters.
        max_distance_pixels: Search neighborhood radius in pixels.

    Returns:
        Dictionary with mean/max erosion and accretion displacement in meters,
        net mean displacement, and a sample of signed displacement values.
    """
    dist_m = (
        shoreline_t1.unmask(0)
        .fastDistanceTransform(neighborhood=max_distance_pixels)
        .sqrt()
        .multiply(scale)
        .rename("distance_m")
    )

    # Signed displacement at T2 shoreline: negative = erosion (retreat), positive = accretion (advance)
    is_t1_water = mask_t1.unmask(0).eq(1)
    signed_disp = dist_m.where(is_t1_water.Not(), dist_m.multiply(-1)).updateMask(shoreline_t2)

    erosion_disp = dist_m.updateMask(shoreline_t2.And(is_t1_water.Not()))
    accretion_disp = dist_m.updateMask(shoreline_t2.And(is_t1_water))

    stats_reducer = ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True)

    erosion_stats = erosion_disp.reduceRegion(
        reducer=stats_reducer,
        geometry=aoi,
        scale=scale,
        maxPixels=config.MAX_PIXELS,
        bestEffort=True,
    ).getInfo()

    accretion_stats = accretion_disp.reduceRegion(
        reducer=stats_reducer,
        geometry=aoi,
        scale=scale,
        maxPixels=config.MAX_PIXELS,
        bestEffort=True,
    ).getInfo()

    net_stats = signed_disp.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=aoi,
        scale=scale,
        maxPixels=config.MAX_PIXELS,
        bestEffort=True,
    ).getInfo()

    # Sample up to 500 points along T2 shoreline for distribution plotting
    samples_fc = signed_disp.sample(
        region=aoi,
        scale=scale * 2,
        numPixels=500,
        geometries=False,
    )
    sample_values: List[float] = samples_fc.aggregate_array("distance_m").getInfo() or []
    sample_values = [round(float(v), 2) for v in sample_values if v is not None]

    def _safe_round(val: Any) -> float:
        return round(float(val), 2) if val is not None else 0.0

    return {
        "mean_erosion_m": _safe_round(erosion_stats.get("distance_m_mean")),
        "max_erosion_m": _safe_round(erosion_stats.get("distance_m_max")),
        "mean_accretion_m": _safe_round(accretion_stats.get("distance_m_mean")),
        "max_accretion_m": _safe_round(accretion_stats.get("distance_m_max")),
        "net_mean_displacement_m": _safe_round(net_stats.get("distance_m")),
        "displacement_samples_m": sample_values,
    }


# ---------------------------------------------------------------------------
# Pure-NumPy helpers (used for unit testing & offline verification)
# ---------------------------------------------------------------------------

def classify_coastal_change_array(
    mask_t1: np.ndarray,
    mask_t2: np.ndarray,
) -> np.ndarray:
    """
    Classify 2D binary water masks into change classes (0, 1, 2, 3).
    """
    t1 = mask_t1 > 0
    t2 = mask_t2 > 0
    change = np.zeros(t1.shape, dtype=np.uint8)
    change[t1 & t2] = CLASS_STABLE_WATER
    change[(~t1) & t2] = CLASS_EROSION
    change[t1 & (~t2)] = CLASS_ACCRETION
    return change


def compute_change_statistics_array(
    change_array: np.ndarray,
    pixel_size_m: float = 10.0,
) -> Dict[str, float]:
    """
    Compute area statistics in km² and hectares from a classified change array.
    """
    pixel_area_km2 = (pixel_size_m ** 2) / 1e6

    stable_land_km2 = round(float(np.sum(change_array == CLASS_STABLE_LAND) * pixel_area_km2), 6)
    stable_water_km2 = round(float(np.sum(change_array == CLASS_STABLE_WATER) * pixel_area_km2), 6)
    erosion_km2 = round(float(np.sum(change_array == CLASS_EROSION) * pixel_area_km2), 6)
    accretion_km2 = round(float(np.sum(change_array == CLASS_ACCRETION) * pixel_area_km2), 6)

    total_land_t1_km2 = round(stable_land_km2 + erosion_km2, 6)
    total_land_t2_km2 = round(stable_land_km2 + accretion_km2, 6)
    net_change_km2 = round(accretion_km2 - erosion_km2, 6)
    land_change_pct = (
        round((net_change_km2 / total_land_t1_km2) * 100.0, 2)
        if total_land_t1_km2 > 0
        else 0.0
    )

    return {
        "stable_land_km2": stable_land_km2,
        "stable_water_km2": stable_water_km2,
        "erosion_km2": erosion_km2,
        "accretion_km2": accretion_km2,
        "erosion_ha": round(erosion_km2 * 100.0, 4),
        "accretion_ha": round(accretion_km2 * 100.0, 4),
        "net_change_km2": net_change_km2,
        "net_change_ha": round(net_change_km2 * 100.0, 4),
        "total_land_t1_km2": total_land_t1_km2,
        "total_land_t2_km2": total_land_t2_km2,
        "land_change_pct": land_change_pct,
    }


def compute_shoreline_displacement_array(
    shoreline_t1: np.ndarray,
    shoreline_t2: np.ndarray,
    mask_t1: np.ndarray,
    pixel_size_m: float = 10.0,
) -> Dict[str, Any]:
    """
    Compute Euclidean shoreline displacement in meters on 2D NumPy arrays.
    """
    t1_coords = np.argwhere(shoreline_t1 > 0)
    t2_coords = np.argwhere(shoreline_t2 > 0)

    if len(t1_coords) == 0 or len(t2_coords) == 0:
        return {
            "mean_erosion_m": 0.0,
            "max_erosion_m": 0.0,
            "mean_accretion_m": 0.0,
            "max_accretion_m": 0.0,
            "net_mean_displacement_m": 0.0,
            "displacement_samples_m": [],
        }

    # Compute nearest Euclidean distance from each T2 shoreline pixel to T1 shoreline
    diff = t2_coords[:, None, :] - t1_coords[None, :, :]
    dists_m = np.sqrt(np.sum(diff ** 2, axis=-1)).min(axis=1) * pixel_size_m

    t1_is_water = mask_t1[t2_coords[:, 0], t2_coords[:, 1]] > 0
    erosion_dists = dists_m[~t1_is_water]
    accretion_dists = dists_m[t1_is_water]
    signed_dists = np.where(t1_is_water, dists_m, -dists_m)

    return {
        "mean_erosion_m": round(float(np.mean(erosion_dists)), 2) if len(erosion_dists) else 0.0,
        "max_erosion_m": round(float(np.max(erosion_dists)), 2) if len(erosion_dists) else 0.0,
        "mean_accretion_m": round(float(np.mean(accretion_dists)), 2) if len(accretion_dists) else 0.0,
        "max_accretion_m": round(float(np.max(accretion_dists)), 2) if len(accretion_dists) else 0.0,
        "net_mean_displacement_m": round(float(np.mean(signed_dists)), 2),
        "displacement_samples_m": [round(float(v), 2) for v in signed_dists],
    }
