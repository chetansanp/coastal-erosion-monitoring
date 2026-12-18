"""
Configuration settings for Coastal Erosion Monitoring Using Python and Google Earth Engine.
"""
from pathlib import Path

# Project directory paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUTS_DIR = BASE_DIR / "outputs"
DOCS_DIR = BASE_DIR / "docs"

# Ensure output directories exist
for _dir in (DATA_DIR, OUTPUTS_DIR, DOCS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

# Sentinel-2 Surface Reflectance Harmonized collection (10m-20m resolution)
SENTINEL2_COLLECTION = "COPERNICUS/S2_SR_HARMONIZED"

# Sentinel-2 band names used in this project
BANDS = {
    "BLUE": "B2",
    "GREEN": "B3",
    "RED": "B4",
    "NIR": "B8",
    "SWIR1": "B11",
    "QA60": "QA60",
    "SCL": "SCL",
}

# Default processing parameters
DEFAULT_CLOUD_COVER_MAX = 20  # Maximum scene cloud cover percentage (0-100)
DEFAULT_WATER_THRESHOLD = 0.0  # Default NDWI/MNDWI threshold separating water (> threshold) from land
DEFAULT_SCALE_METERS = 10      # Sentinel-2 10m spatial resolution for area/shoreline analysis
MAX_PIXELS = 1e9

# Predefined coastal study regions (Name -> metadata with bounding box [west, south, east, north])
COASTAL_REGIONS = {
    "Sundarbans Delta (West Bengal, India)": {
        "bbox": [88.45, 21.60, 88.75, 21.85],
        "center": [21.725, 88.60],
        "zoom": 11,
        "description": "Dynamic mangrove-fringed deltaic islands experiencing rapid tidal erosion and accretion.",
    },
    "Chilika Lake Mouth (Odisha, India)": {
        "bbox": [85.40, 19.60, 85.62, 19.78],
        "center": [19.69, 85.51],
        "zoom": 12,
        "description": "Barrier spit and tidal inlet mouth with shifting sandbars and active littoral drift.",
    },
    "Puducherry Coast (Tamil Nadu, India)": {
        "bbox": [79.78, 11.88, 79.88, 11.98],
        "center": [11.93, 79.83],
        "zoom": 12,
        "description": "Urbanized coastline affected by port infrastructure and seasonal monsoon wave action.",
    },
    "Godavari Delta (Andhra Pradesh, India)": {
        "bbox": [82.22, 16.55, 82.42, 16.75],
        "center": [16.65, 82.32],
        "zoom": 11,
        "description": "River-mouth spit (Hope Island / Kakinada) showing significant sediment redistribution.",
    },
    "Miami Beach / Biscayne Bay (Florida, USA)": {
        "bbox": [-80.18, 25.74, -80.10, 25.84],
        "center": [25.79, -80.14],
        "zoom": 12,
        "description": "Barrier island coastline monitored for beach nourishment and storm-induced erosion.",
    },
}

# Visualization color palette (hex)
COLORS = {
    "water_t1": "#1f77b4",
    "water_t2": "#17becf",
    "erosion": "#d62728",     # Red: land in T1 -> water in T2
    "accretion": "#2ca02c",   # Green: water in T1 -> land in T2
    "stable_land": "#e5d8bd",
    "stable_water": "#08306b",
    "shoreline_t1": "#ff7f0e",  # Orange
    "shoreline_t2": "#00ffff",  # Cyan
}

# Available years for Sentinel-2 SR Harmonized (2017 onwards has global SR coverage; 2018+ is most consistent)
MIN_YEAR = 2018
MAX_YEAR = 2026
