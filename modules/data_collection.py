"""
Satellite Data Collection Module.

Handles Google Earth Engine (GEE) authentication/initialization,
Area of Interest (AOI) geometry creation, and Sentinel-2 imagery retrieval
filtered by date range and cloud cover percentage.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import ee

import config


class GEEAuthenticationError(RuntimeError):
    """Raised when Google Earth Engine is not authenticated or initialized."""


class NoImageryFoundError(ValueError):
    """Raised when no Sentinel-2 scenes match the given region, dates, and cloud filter."""


def initialize_gee(project_id: Optional[str] = None) -> Tuple[bool, str]:
    """
    Initialize the Google Earth Engine Python API.

    Supports three authentication methods (in order):
    1. Streamlit Secrets `[gcp_service_account]` (Service Account JSON).
    2. Streamlit Secrets `EARTHENGINE_TOKEN` (contents of ~/.config/earthengine/credentials).
    3. Local CLI credentials (`earthengine authenticate`).

    Args:
        project_id: Optional Google Cloud Project ID linked to Earth Engine.

    Returns:
        Tuple of (success: bool, status_message: str).
    """
    # 1 & 2. Check Streamlit Secrets when running on Streamlit Community Cloud
    secret_error: Optional[str] = None
    try:
        import json
        import os
        from pathlib import Path
        import streamlit as st

        if "gcp_service_account" in st.secrets:
            sa_info = dict(st.secrets["gcp_service_account"])
            sa_email = sa_info.get("client_email")
            proj = (project_id or "").strip() or sa_info.get("project_id")
            credentials = ee.ServiceAccountCredentials(
                email=sa_email,
                key_data=json.dumps(sa_info),
            )
            if proj:
                ee.Initialize(credentials=credentials, project=proj)
            else:
                ee.Initialize(credentials=credentials)
            return True, "Google Earth Engine initialized via service account."

        if "EARTHENGINE_TOKEN" in st.secrets:
            token_raw = st.secrets["EARTHENGINE_TOKEN"]
            cred_path = Path.home() / ".config" / "earthengine" / "credentials"
            cred_path.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(token_raw, dict):
                cred_path.write_text(json.dumps(token_raw), encoding="utf-8")
            else:
                token_str = str(token_raw).strip()
                # Accept either full JSON credentials or raw refresh_token string
                if token_str.startswith("{"):
                    cred_path.write_text(token_str, encoding="utf-8")
                else:
                    cred_path.write_text(
                        json.dumps({"refresh_token": token_str}), encoding="utf-8"
                    )
            proj = (project_id or "").strip() or st.secrets.get("GEE_PROJECT_ID", "").strip()
            if proj:
                ee.Initialize(project=proj)
            else:
                ee.Initialize()
            return True, "Google Earth Engine initialized via EARTHENGINE_TOKEN."
    except Exception as exc:
        secret_error = str(exc)

    # 3. Local Earth Engine credentials (`earthengine authenticate`)
    try:
        if project_id and project_id.strip():
            ee.Initialize(project=project_id.strip())
        else:
            ee.Initialize()
        return True, "Google Earth Engine initialized successfully."
    except Exception as exc:
        extra = f" (Streamlit Secret error: {secret_error})" if secret_error else ""
        msg = (
            "Google Earth Engine is not initialized or authenticated. "
            "On Streamlit Cloud, add `EARTHENGINE_TOKEN` or `[gcp_service_account]` "
            "in App Settings → Secrets. Locally, run `earthengine authenticate`. "
            f"Details: {exc}{extra}"
        )
        return False, msg


def create_aoi_geometry(bbox: List[float]) -> ee.Geometry.Rectangle:
    """
    Create an Earth Engine rectangular geometry from a bounding box.

    Args:
        bbox: [west, south, east, north] in decimal degrees (WGS84).

    Returns:
        ee.Geometry.Rectangle
    """
    if len(bbox) != 4:
        raise ValueError("Bounding box must contain 4 values: [west, south, east, north].")
    west, south, east, north = bbox
    if west >= east or south >= north:
        raise ValueError(f"Invalid bounding box coordinates: {bbox}")
    return ee.Geometry.Rectangle([west, south, east, north])


def get_sentinel2_collection(
    aoi: ee.Geometry,
    start_date: str,
    end_date: str,
    max_cloud_cover: float = config.DEFAULT_CLOUD_COVER_MAX,
) -> ee.ImageCollection:
    """
    Query the Sentinel-2 Surface Reflectance Harmonized collection for a region and date range.

    Args:
        aoi: Area of interest as an ee.Geometry.
        start_date: Start date in 'YYYY-MM-DD' format.
        end_date: End date in 'YYYY-MM-DD' format.
        max_cloud_cover: Maximum CLOUDY_PIXEL_PERCENTAGE (0-100).

    Returns:
        Filtered ee.ImageCollection.

    Raises:
        NoImageryFoundError: If zero images match the query.
    """
    collection = (
        ee.ImageCollection(config.SENTINEL2_COLLECTION)
        .filterBounds(aoi)
        .filterDate(start_date, end_date)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", max_cloud_cover))
    )

    count = collection.size().getInfo()
    if count == 0:
        raise NoImageryFoundError(
            f"No Sentinel-2 scenes found between {start_date} and {end_date} "
            f"with cloud cover < {max_cloud_cover}%. Try increasing the cloud cover "
            "threshold or widening the date range."
        )
    return collection


def get_collection_metadata(collection: ee.ImageCollection) -> Dict[str, Any]:
    """
    Extract summary metadata (scene count, mean cloud cover, date range) from a collection.

    Args:
        collection: Filtered Sentinel-2 ee.ImageCollection.

    Returns:
        Dictionary with scene_count, mean_cloud_cover, first_date, and last_date.
    """
    count = int(collection.size().getInfo())
    if count == 0:
        return {
            "scene_count": 0,
            "mean_cloud_cover": None,
            "first_date": None,
            "last_date": None,
        }

    mean_cloud = collection.aggregate_mean("CLOUDY_PIXEL_PERCENTAGE").getInfo()
    timestamps = collection.aggregate_array("system:time_start").getInfo()
    dates = sorted(timestamps) if timestamps else []

    first_date = (
        ee.Date(dates[0]).format("YYYY-MM-dd").getInfo() if dates else None
    )
    last_date = (
        ee.Date(dates[-1]).format("YYYY-MM-dd").getInfo() if dates else None
    )

    return {
        "scene_count": count,
        "mean_cloud_cover": round(float(mean_cloud), 2) if mean_cloud is not None else None,
        "first_date": first_date,
        "last_date": last_date,
    }


def build_year_date_range(
    year: int,
    start_month: int = 1,
    end_month: int = 12,
) -> Tuple[str, str]:
    """
    Build ISO start and end date strings for a given year and optional month window.
    Using the same seasonal month window for both periods helps reduce tidal and
    seasonal vegetation/water-level bias.

    Args:
        year: Target calendar year.
        start_month: Starting month (1-12).
        end_month: Ending month (1-12).

    Returns:
        Tuple of (start_date, end_date) in 'YYYY-MM-DD' format.
    """
    import calendar

    if not (1 <= start_month <= 12 and 1 <= end_month <= 12):
        raise ValueError("Months must be between 1 and 12.")
    if start_month > end_month:
        raise ValueError("start_month must be <= end_month.")

    last_day = calendar.monthrange(year, end_month)[1]
    start_date = f"{year}-{start_month:02d}-01"
    end_date = f"{year}-{end_month:02d}-{last_day:02d}"
    return start_date, end_date
