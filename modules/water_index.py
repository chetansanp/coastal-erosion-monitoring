"""
Water Index Calculation Module.

Computes Normalized Difference Water Index (NDWI) and Modified Normalized
Difference Water Index (MNDWI) for both Google Earth Engine ee.Image objects
and local NumPy arrays (for unit testing and offline verification).
"""
from __future__ import annotations

from typing import Literal
import ee
import numpy as np

import config


IndexType = Literal["NDWI", "MNDWI"]


def compute_ndwi_ee(image: ee.Image) -> ee.Image:
    """
    Compute McFeeters (1996) NDWI: (Green - NIR) / (Green + NIR) = (B3 - B8) / (B3 + B8).

    Args:
        image: Preprocessed Sentinel-2 composite ee.Image.

    Returns:
        Single-band ee.Image named 'NDWI'.
    """
    return image.normalizedDifference(
        [config.BANDS["GREEN"], config.BANDS["NIR"]]
    ).rename("NDWI")


def compute_mndwi_ee(image: ee.Image) -> ee.Image:
    """
    Compute Xu (2006) MNDWI: (Green - SWIR1) / (Green + SWIR1) = (B3 - B11) / (B3 + B11).
    MNDWI suppresses built-up land noise and turbid sediment better than NDWI
    along urbanized or deltaic coastlines.

    Args:
        image: Preprocessed Sentinel-2 composite ee.Image.

    Returns:
        Single-band ee.Image named 'MNDWI'.
    """
    return image.normalizedDifference(
        [config.BANDS["GREEN"], config.BANDS["SWIR1"]]
    ).rename("MNDWI")


def add_water_indices_ee(image: ee.Image) -> ee.Image:
    """
    Add both NDWI and MNDWI bands to an Earth Engine image.

    Args:
        image: Preprocessed Sentinel-2 composite ee.Image.

    Returns:
        ee.Image with 'NDWI' and 'MNDWI' bands appended.
    """
    ndwi = compute_ndwi_ee(image)
    mndwi = compute_mndwi_ee(image)
    return image.addBands([ndwi, mndwi])


def create_water_mask_ee(
    index_image: ee.Image,
    index_name: IndexType = "MNDWI",
    threshold: float = config.DEFAULT_WATER_THRESHOLD,
) -> ee.Image:
    """
    Create a binary water mask from an NDWI or MNDWI image.
    Pixels > threshold are classified as Water (1); pixels <= threshold as Land (0).

    Args:
        index_image: ee.Image containing the target index band.
        index_name: 'NDWI' or 'MNDWI'.
        threshold: Water classification threshold (default 0.0).

    Returns:
        Binary ee.Image (1 = Water, 0 = Land) named 'water_mask'.
    """
    band = index_image.select(index_name)
    return band.gt(threshold).rename("water_mask").toByte()


# ---------------------------------------------------------------------------
# Pure-NumPy helpers (used for unit testing & local raster verification)
# ---------------------------------------------------------------------------

def compute_ndwi_array(green: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """
    Compute NDWI = (Green - NIR) / (Green + NIR) on NumPy arrays.
    Handles division-by-zero safely by returning 0.0 where Green + NIR == 0.
    """
    green_f = green.astype(np.float64)
    nir_f = nir.astype(np.float64)
    denom = green_f + nir_f
    return np.divide(green_f - nir_f, denom, out=np.zeros_like(denom), where=denom != 0.0)


def compute_mndwi_array(green: np.ndarray, swir1: np.ndarray) -> np.ndarray:
    """
    Compute MNDWI = (Green - SWIR1) / (Green + SWIR1) on NumPy arrays.
    Handles division-by-zero safely by returning 0.0 where Green + SWIR1 == 0.
    """
    green_f = green.astype(np.float64)
    swir_f = swir1.astype(np.float64)
    denom = green_f + swir_f
    return np.divide(green_f - swir_f, denom, out=np.zeros_like(denom), where=denom != 0.0)


def create_water_mask_array(
    index_array: np.ndarray,
    threshold: float = config.DEFAULT_WATER_THRESHOLD,
) -> np.ndarray:
    """
    Classify a water index array into a binary mask (1 = Water, 0 = Land).
    """
    return (index_array > threshold).astype(np.uint8)
