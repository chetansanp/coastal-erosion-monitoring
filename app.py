"""
Coastal Erosion Monitoring Using Python and Google Earth Engine
=============================================================
Interactive Streamlit web dashboard for monitoring coastal erosion and accretion
using real Sentinel-2 satellite imagery, NDWI/MNDWI water indices, shoreline
extraction, and change detection.
"""
from __future__ import annotations

import streamlit as st

import config
from modules.data_collection import (
    NoImageryFoundError,
    build_year_date_range,
    create_aoi_geometry,
    get_collection_metadata,
    get_sentinel2_collection,
    initialize_gee,
)
from modules.preprocessing import create_clean_composite
from modules.water_index import add_water_indices_ee, create_water_mask_ee
from modules.shoreline_extraction import extract_shoreline_raster_ee
from modules.change_detection import (
    classify_coastal_change_ee,
    compute_change_statistics_ee,
    compute_shoreline_displacement_ee,
)
from modules.visualization import (
    RGB_VIS_PARAMS,
    build_change_detection_map,
    build_comparison_map,
    create_displacement_plotly,
    create_erosion_accretion_plotly,
    create_land_water_plotly,
    download_ee_thumbnail,
    save_charts_png,
)
from modules.report_generation import (
    build_summary_dataframe,
    export_csv_report,
    generate_markdown_report,
)


st.set_page_config(
    page_title="Coastal Erosion Monitoring | GEE & Python",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def render_header() -> None:
    """Display project title and introduction."""
    st.title("🌊 Coastal Erosion Monitoring Using Python & Google Earth Engine")
    st.markdown(
        """
        Monitor shoreline dynamics, coastal **erosion** (land loss), and **accretion** (land gain)
        using real **Sentinel-2 Level-2A** satellite imagery, **NDWI / MNDWI** water indices,
        and automated geospatial change detection.
        """
    )


def render_sidebar() -> dict:
    """Render sidebar controls and return user-selected analysis parameters."""
    st.sidebar.header("⚙️ Analysis Configuration")

    gee_project = st.sidebar.text_input(
        "GEE Cloud Project ID (optional)",
        value="",
        help="Required by newer Earth Engine accounts. Leave blank to use your default authenticated project.",
    )

    st.sidebar.subheader("1. Coastal Region")
    region_options = list(config.COASTAL_REGIONS.keys()) + ["Custom Bounding Box"]
    region_choice = st.sidebar.selectbox("Select Coastal Location", region_options, index=0)

    if region_choice == "Custom Bounding Box":
        col1, col2 = st.sidebar.columns(2)
        west = col1.number_input("West Lon", value=88.45, format="%.4f")
        east = col2.number_input("East Lon", value=88.75, format="%.4f")
        south = col1.number_input("South Lat", value=21.60, format="%.4f")
        north = col2.number_input("North Lat", value=21.85, format="%.4f")
        bbox = [west, south, east, north]
        center = [(south + north) / 2.0, (west + east) / 2.0]
        zoom = 11
        region_desc = "User-defined custom coastal bounding box."
    else:
        region_info = config.COASTAL_REGIONS[region_choice]
        bbox = region_info["bbox"]
        center = region_info["center"]
        zoom = region_info["zoom"]
        region_desc = region_info["description"]

    st.sidebar.caption(region_desc)

    st.sidebar.subheader("2. Time Periods")
    years = list(range(config.MIN_YEAR, config.MAX_YEAR + 1))
    col_y1, col_y2 = st.sidebar.columns(2)
    year_t1 = col_y1.selectbox("Start Year (T1)", years, index=1)  # Default 2019
    year_t2 = col_y2.selectbox("End Year (T2)", years, index=max(0, len(years) - 2))  # Default 2025

    month_range = st.sidebar.slider(
        "Seasonal Month Window",
        min_value=1,
        max_value=12,
        value=(1, 4),
        help="Using the same dry-season months for both years reduces cloud cover and seasonal bias.",
    )

    st.sidebar.subheader("3. Processing Parameters")
    max_cloud = st.sidebar.slider(
        "Max Scene Cloud Cover (%)",
        min_value=5,
        max_value=60,
        value=config.DEFAULT_CLOUD_COVER_MAX,
        step=5,
    )
    index_name = st.sidebar.radio(
        "Water Index",
        options=["MNDWI", "NDWI"],
        index=0,
        help="MNDWI (Green-SWIR1) suppresses urban & sediment noise better; NDWI (Green-NIR) is 10m native.",
    )
    threshold = st.sidebar.slider(
        "Water Classification Threshold",
        min_value=-0.20,
        max_value=0.30,
        value=config.DEFAULT_WATER_THRESHOLD,
        step=0.05,
        help="Pixels with index > threshold are classified as Water.",
    )

    run_clicked = st.sidebar.button("🚀 Run Coastal Analysis", type="primary", use_container_width=True)

    return {
        "gee_project": gee_project,
        "region_name": region_choice,
        "bbox": bbox,
        "center": center,
        "zoom": zoom,
        "year_t1": year_t1,
        "year_t2": year_t2,
        "month_range": month_range,
        "max_cloud": max_cloud,
        "index_name": index_name,
        "threshold": threshold,
        "run_clicked": run_clicked,
    }


def run_pipeline(params: dict) -> dict:
    """Execute the end-to-end Google Earth Engine coastal analysis pipeline."""
    ok, msg = initialize_gee(params["gee_project"])
    if not ok:
        raise RuntimeError(msg)

    if params["year_t1"] >= params["year_t2"]:
        raise ValueError("Start Year (T1) must be earlier than End Year (T2).")

    aoi = create_aoi_geometry(params["bbox"])
    m_start, m_end = params["month_range"]

    start_t1, end_t1 = build_year_date_range(params["year_t1"], m_start, m_end)
    start_t2, end_t2 = build_year_date_range(params["year_t2"], m_start, m_end)

    col_t1 = get_sentinel2_collection(aoi, start_t1, end_t1, params["max_cloud"])
    col_t2 = get_sentinel2_collection(aoi, start_t2, end_t2, params["max_cloud"])

    meta_t1 = get_collection_metadata(col_t1)
    meta_t2 = get_collection_metadata(col_t2)

    comp_t1 = add_water_indices_ee(create_clean_composite(col_t1, aoi))
    comp_t2 = add_water_indices_ee(create_clean_composite(col_t2, aoi))

    mask_t1 = create_water_mask_ee(comp_t1, params["index_name"], params["threshold"])
    mask_t2 = create_water_mask_ee(comp_t2, params["index_name"], params["threshold"])

    shoreline_t1 = extract_shoreline_raster_ee(mask_t1)
    shoreline_t2 = extract_shoreline_raster_ee(mask_t2)

    change_img = classify_coastal_change_ee(mask_t1, mask_t2)
    stats = compute_change_statistics_ee(change_img, aoi, scale=config.DEFAULT_SCALE_METERS)
    displacement = compute_shoreline_displacement_ee(
        shoreline_t1, shoreline_t2, mask_t1, aoi, scale=config.DEFAULT_SCALE_METERS
    )

    # Save charts and satellite thumbnails to outputs/
    chart_paths = save_charts_png(
        stats, displacement, params["year_t1"], params["year_t2"], params["region_name"]
    )
    thumb_t1 = download_ee_thumbnail(
        comp_t1, RGB_VIS_PARAMS, aoi, config.OUTPUTS_DIR / f"sentinel2_rgb_{params['year_t1']}.png"
    )
    thumb_t2 = download_ee_thumbnail(
        comp_t2, RGB_VIS_PARAMS, aoi, config.OUTPUTS_DIR / f"sentinel2_rgb_{params['year_t2']}.png"
    )

    summary_df = build_summary_dataframe(
        params["region_name"],
        params["year_t1"],
        params["year_t2"],
        params["index_name"],
        params["threshold"],
        params["max_cloud"],
        meta_t1,
        meta_t2,
        stats,
        displacement,
    )
    csv_path = export_csv_report(summary_df)
    report_md, md_path = generate_markdown_report(
        params["region_name"],
        params["year_t1"],
        params["year_t2"],
        params["index_name"],
        params["threshold"],
        params["max_cloud"],
        meta_t1,
        meta_t2,
        stats,
        displacement,
    )

    return {
        "params": params,
        "aoi": aoi,
        "meta_t1": meta_t1,
        "meta_t2": meta_t2,
        "comp_t1": comp_t1,
        "comp_t2": comp_t2,
        "shoreline_t1": shoreline_t1,
        "shoreline_t2": shoreline_t2,
        "change_img": change_img,
        "stats": stats,
        "displacement": displacement,
        "chart_paths": chart_paths,
        "thumb_t1": thumb_t1,
        "thumb_t2": thumb_t2,
        "summary_df": summary_df,
        "csv_path": csv_path,
        "report_md": report_md,
        "md_path": md_path,
    }


def main() -> None:
    render_header()
    params = render_sidebar()

    if params["run_clicked"]:
        with st.spinner("Querying Google Earth Engine Sentinel-2 imagery and computing shoreline change..."):
            try:
                st.session_state["analysis_result"] = run_pipeline(params)
                st.success("Analysis completed successfully using real Sentinel-2 imagery!")
            except NoImageryFoundError as exc:
                st.warning(f"⚠️ {exc}")
                return
            except Exception as exc:
                st.error(f"❌ Analysis failed: {exc}")
                with st.expander("Google Earth Engine Authentication Help"):
                    st.markdown(
                        """
                        1. Open PowerShell or Command Prompt and activate your virtual environment.
                        2. Run: `earthengine authenticate`
                        3. Sign in with your Google account and select/create a Google Cloud Project with Earth Engine API enabled.
                        4. Enter your Cloud Project ID in the sidebar if prompted.
                        """
                    )
                return

    if "analysis_result" not in st.session_state:
        st.info(
            "👈 Select a coastal region, start/end years, and click **Run Coastal Analysis** in the sidebar to begin."
        )
        with st.expander("ℹ️ About Methodology & Limitations"):
            st.markdown(
                """
                - **Data Source:** Copernicus Sentinel-2 Surface Reflectance (`COPERNICUS/S2_SR_HARMONIZED`).
                - **Indices:** NDWI `(B3 - B8) / (B3 + B8)` and MNDWI `(B3 - B11) / (B3 + B11)`.
                - **Limitations:** Results are influenced by tidal stage at satellite overpass (~10:30 AM local time),
                  cloud cover, seasonal vegetation, suspended sediment, and 10m–20m spatial resolution.
                """
            )
        return

    res = st.session_state["analysis_result"]
    p = res["params"]
    stats = res["stats"]
    disp = res["displacement"]

    # KPI Row
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Erosion (Land Lost)", f"{stats['erosion_km2']:.4f} km²", f"-{stats['erosion_ha']:.1f} ha", delta_color="inverse")
    k2.metric("Accretion (Land Gained)", f"{stats['accretion_km2']:.4f} km²", f"+{stats['accretion_ha']:.1f} ha")
    k3.metric("Net Coastal Change", f"{stats['net_change_km2']:+.4f} km²", f"{stats['land_change_pct']:+.2f}%")
    k4.metric("Mean Erosion Retreat", f"{disp['mean_erosion_m']:.1f} m", f"Max: {disp['max_erosion_m']:.1f} m")
    k5.metric("Mean Accretion Advance", f"{disp['mean_accretion_m']:.1f} m", f"Max: {disp['max_accretion_m']:.1f} m")

    st.caption(
        f"**{p['region_name']}** | T1 ({p['year_t1']}): {res['meta_t1']['scene_count']} scenes "
        f"(avg {res['meta_t1']['mean_cloud_cover']}% cloud) | "
        f"T2 ({p['year_t2']}): {res['meta_t2']['scene_count']} scenes "
        f"(avg {res['meta_t2']['mean_cloud_cover']}% cloud)"
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "🛰️ Satellite Comparison",
            "🗺️ Shoreline Change Map",
            "📊 Statistics & Graphs",
            "📄 Reports & Limitations",
        ]
    )

    with tab1:
        st.subheader(f"Sentinel-2 Imagery & {p['index_name']} Comparison ({p['year_t1']} vs {p['year_t2']})")
        c1, c2 = st.columns(2)
        with c1:
            if res["thumb_t1"] and res["thumb_t1"].exists():
                st.image(str(res["thumb_t1"]), caption=f"Period 1: {p['year_t1']} Sentinel-2 RGB", use_container_width=True)
        with c2:
            if res["thumb_t2"] and res["thumb_t2"].exists():
                st.image(str(res["thumb_t2"]), caption=f"Period 2: {p['year_t2']} Sentinel-2 RGB", use_container_width=True)

        comp_map = build_comparison_map(
            res["comp_t1"],
            res["comp_t2"],
            res["comp_t1"],
            res["comp_t2"],
            p["index_name"],
            p["year_t1"],
            p["year_t2"],
            p["center"],
            p["zoom"],
        )
        comp_map.to_streamlit(height=520)

    with tab2:
        st.subheader("Coastal Erosion, Accretion & Extracted Shorelines")
        change_map = build_change_detection_map(
            res["comp_t2"],
            res["change_img"],
            res["shoreline_t1"],
            res["shoreline_t2"],
            p["year_t1"],
            p["year_t2"],
            p["center"],
            p["zoom"],
        )
        change_map.to_streamlit(height=560)

    with tab3:
        st.subheader("Erosion & Accretion Quantitative Analysis")
        g1, g2 = st.columns(2)
        with g1:
            st.plotly_chart(create_erosion_accretion_plotly(stats, p["year_t1"], p["year_t2"]), use_container_width=True)
        with g2:
            st.plotly_chart(create_land_water_plotly(stats, p["year_t1"], p["year_t2"]), use_container_width=True)

        st.plotly_chart(
            create_displacement_plotly(disp["displacement_samples_m"], p["year_t1"], p["year_t2"]),
            use_container_width=True,
        )

        st.subheader("Summary Metrics Table")
        st.dataframe(res["summary_df"], use_container_width=True, hide_index=True)

    with tab4:
        st.subheader("Downloadable Reports")
        d1, d2 = st.columns(2)
        with d1:
            csv_bytes = res["summary_df"].to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
            st.download_button(
                label="⬇️ Download CSV Statistics Report",
                data=csv_bytes,
                file_name=f"coastal_erosion_{p['year_t1']}_{p['year_t2']}.csv",
                mime="text/csv",
                use_container_width=True,
            )
        with d2:
            st.download_button(
                label="⬇️ Download Full Analysis Report (.md)",
                data=res["report_md"].encode("utf-8"),
                file_name=f"coastal_erosion_report_{p['year_t1']}_{p['year_t2']}.md",
                mime="text/markdown",
                use_container_width=True,
            )

        st.markdown("---")
        st.markdown(res["report_md"])


if __name__ == "__main__":
    main()
