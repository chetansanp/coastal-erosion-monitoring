"""
Shoreline Extraction Module.

Extracts approximate shoreline boundaries from binary water masks in both
Google Earth Engine (raster boundary + vector polygons/lines) and NumPy arrays.
"""
from __future__ import annotations

import ee
import numpy as np

import config


def extract_shoreline_raster_ee(water_mask: ee.Image) -> ee.Image:
    """
    Extract a 1-pixel-wide shoreline boundary raster from a binary water mask.

    A pixel is marked as shoreline (1) if it is water (1) and has at least one
    4/8-connected land neighbor (0), computed via morphological erosion:
        shoreline = water_mask - focalMin(1)

    Args:
        water_mask: Binary ee.Image (1 = Water, 0 = Land).

    Returns:
        Binary ee.Image (1 = Shoreline, masked elsewhere) named 'shoreline'.
    """
    eroded = water_mask.focalMin(radius=1, kernelType="square", units="pixels")
    boundary = water_mask.subtract(eroded).gt(0).selfMask().rename("shoreline")
    return boundary


def extract_shoreline_vectors_ee(
    water_mask: ee.Image,
    aoi: ee.Geometry,
    scale: int = config.DEFAULT_SCALE_METERS,
    min_area_m2: float = 10000.0,
) -> ee.FeatureCollection:
    """
    Convert the water mask into smoothed vector shoreline features.
    Filters out small isolated water/land speckles below `min_area_m2`
    (default 10,000 m² = 1 hectare) to reduce inland puddle noise.

    Args:
        water_mask: Binary ee.Image (1 = Water, 0 = Land).
        aoi: Area of interest ee.Geometry.
        scale: Spatial resolution in meters (default 10m for Sentinel-2).
        min_area_m2: Minimum polygon area in square meters to retain.

    Returns:
        ee.FeatureCollection representing water body boundaries (shorelines).
    """
    # Keep only water pixels (1) so reduceToVectors traces water-land boundaries
    water_only = water_mask.selfMask()

    vectors = water_only.reduceToVectors(
        geometry=aoi,
        scale=scale,
        geometryType="polygon",
        eightConnected=True,
        labelProperty="water",
        maxPixels=config.MAX_PIXELS,
        bestEffort=True,
    )

    def _add_area(feature: ee.Feature) -> ee.Feature:
        return feature.set("area_m2", feature.geometry().area(maxError=scale))

    filtered = (
        vectors.map(_add_area)
        .filter(ee.Filter.gte("area_m2", min_area_m2))
    )
    return filtered


# ---------------------------------------------------------------------------
# Pure-NumPy helpers (used for unit testing & local raster verification)
# ---------------------------------------------------------------------------

def extract_shoreline_edges_array(water_mask: np.ndarray) -> np.ndarray:
    """
    Extract shoreline boundary pixels from a 2D binary water mask (1 = Water, 0 = Land).
    A water pixel is part of the shoreline if any of its 4-connected neighbors is land (0).
    """
    mask = (water_mask > 0).astype(np.uint8)
    padded = np.pad(mask, pad_width=1, mode="edge")

    up = padded[:-2, 1:-1]
    down = padded[2:, 1:-1]
    left = padded[1:-1, :-2]
    right = padded[1:-1, 2:]

    has_land_neighbor = (up == 0) | (down == 0) | (left == 0) | (right == 0)
    shoreline = ((mask == 1) & has_land_neighbor).astype(np.uint8)
    return shoreline
