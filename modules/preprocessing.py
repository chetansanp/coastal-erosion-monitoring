"""
Image Preprocessing Module.

Provides Sentinel-2 cloud and cirrus masking (using QA60 and Scene Classification Layer),
surface reflectance scaling, median compositing, and clipping to the Area of Interest.
"""
from __future__ import annotations

import ee

import config


def mask_sentinel2_clouds(image: ee.Image) -> ee.Image:
    """
    Mask clouds, cloud shadows, and cirrus pixels in a Sentinel-2 SR image.

    Uses both the QA60 bitmask (bits 10 and 11 for opaque clouds and cirrus)
    and the Scene Classification Layer (SCL) where available:
      - SCL 3: Cloud shadows
      - SCL 8: Cloud medium probability
      - SCL 9: Cloud high probability
      - SCL 10: Thin cirrus

    Also scales optical reflectance bands (B2, B3, B4, B8, B11) by 0.0001.

    Args:
        image: Raw Sentinel-2 ee.Image from COPERNICUS/S2_SR_HARMONIZED.

    Returns:
        Cloud-masked and reflectance-scaled ee.Image.
    """
    qa = image.select(config.BANDS["QA60"])
    cloud_bit_mask = 1 << 10
    cirrus_bit_mask = 1 << 11

    qa_mask = (
        qa.bitwiseAnd(cloud_bit_mask).eq(0)
        .And(qa.bitwiseAnd(cirrus_bit_mask).eq(0))
    )

    scl = image.select(config.BANDS["SCL"])
    scl_mask = (
        scl.neq(3)
        .And(scl.neq(8))
        .And(scl.neq(9))
        .And(scl.neq(10))
    )

    combined_mask = qa_mask.And(scl_mask)

    optical_bands = [
        config.BANDS["BLUE"],
        config.BANDS["GREEN"],
        config.BANDS["RED"],
        config.BANDS["NIR"],
        config.BANDS["SWIR1"],
    ]

    scaled = (
        image.select(optical_bands)
        .divide(10000.0)
        .updateMask(combined_mask)
        .copyProperties(image, ["system:time_start"])
    )
    return scaled


def create_clean_composite(
    collection: ee.ImageCollection,
    aoi: ee.Geometry,
) -> ee.Image:
    """
    Apply cloud masking to every image in the collection, compute a pixel-wise
    median composite (reducing residual clouds and tidal extremes), and clip to AOI.

    Args:
        collection: Filtered Sentinel-2 ee.ImageCollection.
        aoi: Area of interest ee.Geometry.

    Returns:
        Clipped median composite ee.Image with scaled reflectance bands.
    """
    masked_collection = collection.map(mask_sentinel2_clouds)
    composite = masked_collection.median().clip(aoi)
    return composite
