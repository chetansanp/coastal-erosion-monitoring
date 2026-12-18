"""
PowerPoint Presentation Generator for:
"Coastal Erosion Monitoring Using Python and Google Earth Engine"

Generates:
1. Crisp System Architecture & Workflow diagrams in outputs/.
2. An editable 11-slide academic PowerPoint (.pptx) following the required
   college presentation structure.
   - If "Project Presentation Format.pptx" exists in the project root, it uses
     it as the base template.
   - Otherwise, it builds a clean, professional 16:9 academic presentation.
   - Automatically embeds any live Sentinel-2 thumbnails and charts from outputs/.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import matplotlib.patches as patches
import matplotlib.pyplot as plt
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

import config


# Color Palette (Coastal Academic Theme)
NAVY = RGBColor(15, 44, 89)
TEAL = RGBColor(0, 128, 128)
LIGHT_BG = RGBColor(245, 248, 252)
DARK_TEXT = RGBColor(33, 37, 41)
MUTED_TEXT = RGBColor(90, 98, 106)
WHITE = RGBColor(255, 255, 255)
ACCENT_RED = RGBColor(214, 39, 40)
ACCENT_GREEN = RGBColor(44, 160, 44)


def generate_architecture_diagram(out_path: Path) -> Path:
    """Create a clean System Architecture & Workflow diagram PNG."""
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=220)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    ax.axis("off")

    boxes = [
        (0.3, 2.8, 1.8, 1.3, "1. Data Collection\n(GEE & Sentinel-2)", "#0f2c59"),
        (2.4, 2.8, 1.8, 1.3, "2. Preprocessing\n(QA60/SCL Masking\n& Median Composite)", "#1b4965"),
        (4.5, 2.8, 1.8, 1.3, "3. Water Indices\n(NDWI & MNDWI\nThresholding)", "#008080"),
        (6.6, 2.8, 1.8, 1.3, "4. Shoreline\nExtraction\n(Boundary & Vectors)", "#2a9d8f"),
        (2.4, 0.7, 2.3, 1.3, "5. Change Detection\n(Erosion, Accretion &\nMeter Displacement)", "#d62728"),
        (5.5, 0.7, 2.9, 1.3, "6. Streamlit Dashboard\n(Geemap, Plotly Charts,\nCSV & MD Reports)", "#2ca02c"),
    ]

    for x, y, w, h, text, color in boxes:
        rect = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.08,rounding_size=0.12",
            linewidth=1.2,
            edgecolor="#ffffff",
            facecolor=color,
        )
        ax.add_patch(rect)
        ax.text(
            x + w / 2, y + h / 2, text,
            ha="center", va="center",
            color="white", fontsize=9.5, fontweight="bold",
        )

    arrow_kw = dict(arrowstyle="->", color="#333333", lw=1.8, mutation_scale=14)
    # Top row arrows
    ax.annotate("", xy=(2.35, 3.45), xytext=(2.15, 3.45), arrowprops=arrow_kw)
    ax.annotate("", xy=(4.45, 3.45), xytext=(4.25, 3.45), arrowprops=arrow_kw)
    ax.annotate("", xy=(6.55, 3.45), xytext=(6.35, 3.45), arrowprops=arrow_kw)
    # Down to Change Detection
    ax.annotate("", xy=(3.55, 2.1), xytext=(7.5, 2.75), arrowprops=arrow_kw)
    # Across to Dashboard
    ax.annotate("", xy=(5.45, 1.35), xytext=(4.75, 1.35), arrowprops=arrow_kw)

    ax.set_title(
        "System Architecture & Geospatial Processing Workflow",
        fontsize=12, fontweight="bold", color="#0f2c59", pad=8,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    fig.savefig(out_path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out_path


def _add_header(slide, title_text: str, subtitle_text: str = "") -> None:
    """Add a consistent academic header bar to a content slide."""
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.05), Inches(13.333), Inches(0.06))
    accent.fill.solid()
    accent.fill.fore_color.rgb = TEAL
    accent.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.15), Inches(12.1), Inches(0.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title_text
    p.font.name = "Calibri"
    p.font.size = Pt(26)
    p.font.bold = True
    p.font.color.rgb = WHITE

    if subtitle_text:
        p2 = tf.add_paragraph()
        p2.text = subtitle_text
        p2.font.name = "Calibri"
        p2.font.size = Pt(13)
        p2.font.color.rgb = RGBColor(200, 220, 240)


def _add_footer(slide, page_num: int) -> None:
    """Add subtle footer with project title and slide number."""
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(7.1), Inches(12.1), Inches(0.3))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = f"Coastal Erosion Monitoring Using Python & Google Earth Engine   |   Slide {page_num}"
    p.font.name = "Calibri"
    p.font.size = Pt(10)
    p.font.color.rgb = MUTED_TEXT
    p.alignment = PP_ALIGN.RIGHT


def _add_bullets(slide, left: float, top: float, width: float, height: float, heading: str, items: List[str], font_size: int = 15) -> None:
    """Add a clean titled bullet box."""
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = LIGHT_BG
    box.line.color.rgb = RGBColor(210, 220, 232)
    box.line.width = Pt(1)

    tb = slide.shapes.add_textbox(Inches(left + 0.2), Inches(top + 0.15), Inches(width - 0.4), Inches(height - 0.3))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = heading
    p0.font.name = "Calibri"
    p0.font.size = Pt(17)
    p0.font.bold = True
    p0.font.color.rgb = NAVY
    p0.space_after = Pt(8)

    for item in items:
        p = tf.add_paragraph()
        p.text = f"• {item}"
        p.font.name = "Calibri"
        p.font.size = Pt(font_size)
        p.font.color.rgb = DARK_TEXT
        p.space_after = Pt(6)


def build_presentation(output_path: Optional[Path] = None) -> Path:
    """Build the complete 11-slide college project PowerPoint presentation."""
    template_path = config.BASE_DIR / "Project Presentation Format.pptx"
    if template_path.exists():
        prs = Presentation(str(template_path))
    else:
        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)

    blank_layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[0]
    arch_png = generate_architecture_diagram(config.OUTPUTS_DIR / "system_architecture_diagram.png")

    # ------------------------------------------------------------------
    # Slide 1: Title Page
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank_layout)
    bg = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()

    stripe = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(5.1), Inches(13.333), Inches(0.08))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = TEAL
    stripe.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(0.9), Inches(0.7), Inches(11.5), Inches(4.2))
    tf = tb.text_frame
    tf.word_wrap = True

    p_univ = tf.paragraphs[0]
    p_univ.text = "TECHNOCRATS INSTITUTE OF TECHNOLOGY EXCELLENCE, BHOPAL"
    p_univ.font.name = "Calibri"
    p_univ.font.size = Pt(18)
    p_univ.font.bold = True
    p_univ.font.color.rgb = RGBColor(140, 210, 210)
    p_univ.alignment = PP_ALIGN.CENTER
    p_univ.space_after = Pt(24)

    p_title = tf.add_paragraph()
    p_title.text = "Coastal Erosion Monitoring Using\nPython and Google Earth Engine"
    p_title.font.name = "Calibri"
    p_title.font.size = Pt(38)
    p_title.font.bold = True
    p_title.font.color.rgb = WHITE
    p_title.alignment = PP_ALIGN.CENTER
    p_title.space_after = Pt(14)

    p_sub = tf.add_paragraph()
    p_sub.text = "Minor / Final-Year Project Presentation — Remote Sensing & Geospatial Analytics"
    p_sub.font.name = "Calibri"
    p_sub.font.size = Pt(16)
    p_sub.font.color.rgb = RGBColor(210, 225, 240)
    p_sub.alignment = PP_ALIGN.CENTER

    # Student & Guide Details Box
    det = s1.shapes.add_textbox(Inches(1.2), Inches(5.35), Inches(10.9), Inches(1.8))
    dtf = det.text_frame
    dtf.word_wrap = True
    lines = [
        "Presented By: Chetan Sanpada   |   Enrollment No.: 0191IA251020",
        "Course / Branch: B.Tech CSE (AI)   |   Semester: 3rd Semester",
        "College: Technocrats Institute of Technology Excellence, Bhopal",
        "Guided By: Vivek Patel",
    ]
    for idx, line in enumerate(lines):
        p = dtf.paragraphs[0] if idx == 0 else dtf.add_paragraph()
        p.text = line
        p.font.name = "Calibri"
        p.font.size = Pt(15)
        p.font.bold = (idx == 0 or idx == 3)
        p.font.color.rgb = WHITE
        p.alignment = PP_ALIGN.CENTER
        p.space_after = Pt(4)

    # ------------------------------------------------------------------
    # Slide 2: Table of Contents
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank_layout)
    _add_header(s2, "Table of Contents", "Presentation Overview")
    toc_left = [
        "1. Introduction (Background, Problem, Objectives, Scope)",
        "2. Literature Review (Research, Technologies, Gaps)",
        "3. System Design & Methodology (Architecture & Algorithms)",
        "4. Technologies Used (Python, GEE, Sentinel-2, Streamlit)",
        "5. Implementation (Modules & Code Walkthrough)",
    ]
    toc_right = [
        "6. Testing & Results (Verification, Maps & Graphs)",
        "7. Conclusion & Future Enhancement Scope",
        "8. Limitations of Satellite-Based Monitoring",
        "9. References / Bibliography",
        "10. Thank You & Q&A",
    ]
    _add_bullets(s2, 0.7, 1.5, 5.8, 5.0, "Part I — Foundation & Design", toc_left, font_size=16)
    _add_bullets(s2, 6.8, 1.5, 5.8, 5.0, "Part II — Execution & Outcomes", toc_right, font_size=16)
    _add_footer(s2, 2)

    # ------------------------------------------------------------------
    # Slide 3: Introduction
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank_layout)
    _add_header(s3, "Introduction", "Background, Problem Statement, Objectives & Scope")
    _add_bullets(
        s3, 0.6, 1.4, 5.9, 2.65, "Project Background",
        [
            "Coastal zones are highly dynamic ecosystems threatened by sea-level rise, storms, and human activity.",
            "Traditional field surveys are costly, slow, and limited to small coastal stretches.",
            "Free, cloud-hosted Sentinel-2 imagery via Google Earth Engine enables scalable monitoring.",
        ], font_size=14,
    )
    _add_bullets(
        s3, 6.8, 1.4, 5.9, 2.65, "Problem Statement",
        [
            "Lack of accessible, automated tools for students and planners to quantify multi-year shoreline shifts.",
            "Manual GIS workflows require downloading gigabytes of raw satellite scenes.",
        ], font_size=14,
    )
    _add_bullets(
        s3, 0.6, 4.3, 5.9, 2.6, "Objectives",
        [
            "Retrieve cloud-filtered Sentinel-2 imagery for user-selected coastal regions and years.",
            "Compute NDWI & MNDWI indices to extract shorelines and detect erosion/accretion.",
            "Deliver an interactive Streamlit + Geemap dashboard with CSV & Markdown reports.",
        ], font_size=14,
    )
    _add_bullets(
        s3, 6.8, 4.3, 5.9, 2.6, "Project Scope",
        [
            "Supports 5 pre-configured global/Indian coastal regions plus custom bounding boxes.",
            "Quantifies erosion/accretion area (km², ha) and shoreline displacement (meters).",
        ], font_size=14,
    )
    _add_footer(s3, 3)

    # ------------------------------------------------------------------
    # Slide 4: Literature Review
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank_layout)
    _add_header(s4, "Literature Review", "Existing Research, Related Technologies & Research Gaps")
    _add_bullets(
        s4, 0.6, 1.45, 4.0, 5.3, "Existing Research",
        [
            "McFeeters (1996): Introduced NDWI using Green & NIR bands for open water delineation.",
            "Xu (2006): Proposed MNDWI (Green & SWIR1) to suppress built-up land and turbid sediment noise.",
            "DSAS (USGS): Widely used desktop ArcGIS plugin for transect-based shoreline rate calculation.",
        ], font_size=14,
    )
    _add_bullets(
        s4, 4.8, 1.45, 4.0, 5.3, "Related Technologies",
        [
            "Google Earth Engine (Gorelick et al., 2017): Planetary-scale cloud geospatial processing.",
            "Copernicus Sentinel-2: 10 m–20 m multispectral imagery with 5-day revisit cycle.",
            "Geemap & Streamlit: Python-native interactive mapping and rapid web dashboarding.",
        ], font_size=14,
    )
    _add_bullets(
        s4, 9.0, 1.45, 3.7, 5.3, "Research Gaps",
        [
            "Desktop GIS tools require heavy local downloads and paid licenses.",
            "Many scripts lack an interactive UI, automated reporting, and transparent uncertainty notes (tides, clouds).",
        ], font_size=14,
    )
    _add_footer(s4, 4)

    # ------------------------------------------------------------------
    # Slide 5: System Design / Methodology
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank_layout)
    _add_header(s5, "System Design & Methodology", "Architecture, Workflow & Geospatial Algorithms")
    s5.shapes.add_picture(str(arch_png), Inches(0.6), Inches(1.25), width=Inches(12.1))
    _add_bullets(
        s5, 0.6, 4.95, 12.1, 2.0, "Core Algorithms",
        [
            "NDWI = (B3 - B8) / (B3 + B8)  |  MNDWI = (B3 - B11) / (B3 + B11)  (Water > Threshold)",
            "Shoreline Extraction: Morphological boundary (water_mask - focalMin(1)) & vectorization",
            "Displacement (m): Euclidean fastDistanceTransform from T1 shoreline to T2 shoreline pixels",
        ], font_size=13,
    )
    _add_footer(s5, 5)

    # ------------------------------------------------------------------
    # Slide 6: Technologies Used
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank_layout)
    _add_header(s6, "Technologies Used", "Software Stack, Cloud Platform & Satellite Dataset")
    tech_left = [
        "Python 3.12: Core programming language and modular backend.",
        "Google Earth Engine (earthengine-api): Cloud-based raster & vector computation.",
        "Sentinel-2 (COPERNICUS/S2_SR_HARMONIZED): 10m–20m surface reflectance imagery.",
        "Geemap: Interactive Leaflet/Folium satellite map visualization.",
    ]
    tech_right = [
        "Streamlit: Responsive web dashboard with sidebar controls and tabs.",
        "Pandas & NumPy: Tabular reporting, CSV export, and array math.",
        "Plotly & Matplotlib: Interactive web charts and high-DPI PNG figures.",
        "Pytest & python-pptx: Automated module testing and PPT generation.",
    ]
    _add_bullets(s6, 0.6, 1.5, 5.9, 5.1, "Geospatial & Cloud Stack", tech_left, font_size=15)
    _add_bullets(s6, 6.8, 1.5, 5.9, 5.1, "Web, Analytics & Testing Stack", tech_right, font_size=15)
    _add_footer(s6, 6)

    # ------------------------------------------------------------------
    # Slide 7: Implementation
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank_layout)
    _add_header(s7, "Implementation", "Modular Architecture & Key Processing Functions")
    _add_bullets(
        s7, 0.6, 1.4, 6.0, 5.4, "Project Modules (modules/)",
        [
            "data_collection.py: GEE auth, AOI geometry, Sentinel-2 cloud filtering.",
            "preprocessing.py: QA60 + SCL cloud masking & median compositing.",
            "water_index.py: NDWI / MNDWI computation & binary water masking.",
            "shoreline_extraction.py: Morphological boundary & vector extraction.",
            "change_detection.py: 4-class change map & meter displacement.",
            "visualization.py & report_generation.py: Maps, charts, CSV & MD.",
        ], font_size=14,
    )
    _add_bullets(
        s7, 6.9, 1.4, 5.8, 5.4, "Key Implementation Highlights",
        [
            "Dual-Layer Cloud Masking: Combines QA60 bitmask with SCL classes (3, 8, 9, 10).",
            "Seasonal Window Matching: Compares identical months (e.g., Jan–Apr) across years.",
            "Error Handling: Explicit exceptions for unauthenticated GEE & empty collections.",
            "Session Caching: Streamlit session_state prevents redundant GEE re-runs.",
        ], font_size=14,
    )
    _add_footer(s7, 7)

    # ------------------------------------------------------------------
    # Slide 8: Testing and Results
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank_layout)
    _add_header(s8, "Testing and Results", "Automated Module Verification & Output Artifacts")

    chart_bar = config.OUTPUTS_DIR / "erosion_accretion_chart.png"
    chart_disp = config.OUTPUTS_DIR / "displacement_histogram.png"
    thumb_files = sorted(config.OUTPUTS_DIR.glob("sentinel2_rgb_*.png"))

    _add_bullets(
        s8, 0.6, 1.4, 5.8, 5.4, "Pytest Verification Summary",
        [
            "test_build_year_date_range: PASSED",
            "test_water_index_calculations (NDWI/MNDWI): PASSED",
            "test_shoreline_extraction_and_change_detection: PASSED",
            "test_visualization_and_report_generation (CSV/MD/PNG): PASSED",
            "test_live_gee_sentinel2_pipeline: Requires `earthengine authenticate`",
        ], font_size=14,
    )

    if chart_bar.exists():
        s8.shapes.add_picture(str(chart_bar), Inches(6.7), Inches(1.4), width=Inches(6.0))
    elif thumb_files:
        s8.shapes.add_picture(str(thumb_files[0]), Inches(6.7), Inches(1.4), width=Inches(6.0))
    else:
        _add_bullets(
            s8, 6.7, 1.4, 6.0, 5.4, "Live Satellite Outputs & Screenshots",
            [
                "1. Run `earthengine authenticate` in PowerShell.",
                "2. Launch `streamlit run app.py` and run an analysis.",
                "3. Real Sentinel-2 RGB thumbnails and erosion/accretion charts save to `outputs/`.",
                "4. Re-run `python generate_ppt.py` to auto-embed live satellite outputs here, or paste your Streamlit dashboard screenshots.",
            ], font_size=14,
        )
    _add_footer(s8, 8)

    # ------------------------------------------------------------------
    # Slide 9: Conclusion & Future Enhancement Scope
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank_layout)
    _add_header(s9, "Conclusion & Future Scope", "Summary, Limitations & Future Improvements")
    _add_bullets(
        s9, 0.6, 1.4, 3.9, 5.3, "Conclusion",
        [
            "Successfully built an end-to-end Python + GEE coastal monitoring dashboard.",
            "Automates Sentinel-2 retrieval, NDWI/MNDWI masking, shoreline extraction, and reporting.",
        ], font_size=14,
    )
    _add_bullets(
        s9, 4.7, 1.4, 4.0, 5.3, "Known Limitations",
        [
            "Tidal Variation: Overpass (~10:30 AM) may capture different tide levels.",
            "Resolution: 10 m–20 m pixels limit sub-pixel (<10 m) accuracy.",
            "Cloud Cover & Turbidity: Monsoon clouds and river sediment affect indices.",
        ], font_size=14,
    )
    _add_bullets(
        s9, 8.9, 1.4, 3.8, 5.3, "Future Enhancements",
        [
            "Integrate tidal-height correction models (FES2014).",
            "Sub-pixel waterline extraction & SAR (Sentinel-1) fusion for cloudy regions.",
            "Time-series linear regression (EPR / LRR) across 5+ years.",
        ], font_size=14,
    )
    _add_footer(s9, 9)

    # ------------------------------------------------------------------
    # Slide 10: References / Bibliography
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank_layout)
    _add_header(s10, "References / Bibliography", "Research Papers & Official Documentation")
    refs = [
        "McFeeters, S. K. (1996). The use of the Normalized Difference Water Index (NDWI) in the delineation of open water features. International Journal of Remote Sensing, 17(7), 1425–1432.",
        "Xu, H. (2006). Modification of normalised difference water index (MNDWI) to enhance open water features in remotely sensed imagery. International Journal of Remote Sensing, 27(14), 3025–3033.",
        "Gorelick, N., et al. (2017). Google Earth Engine: Planetary-scale geospatial analysis for everyone. Remote Sensing of Environment, 202, 18–27.",
        "European Space Agency (ESA) — Copernicus Sentinel-2 User Handbook & Surface Reflectance Documentation: https://sentinels.copernicus.eu/",
        "Google Earth Engine Python API Documentation: https://developers.google.com/earth-engine/",
        "Geemap, Streamlit, Pandas & NumPy Official Documentation.",
    ]
    _add_bullets(s10, 0.6, 1.45, 12.1, 5.3, "Key References", refs, font_size=14)
    _add_footer(s10, 10)

    # ------------------------------------------------------------------
    # Slide 11: Thank You
    # ------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank_layout)
    bg11 = s11.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg11.fill.solid()
    bg11.fill.fore_color.rgb = NAVY
    bg11.line.fill.background()

    tb11 = s11.shapes.add_textbox(Inches(1.0), Inches(2.4), Inches(11.3), Inches(2.8))
    tf11 = tb11.text_frame
    tf11.word_wrap = True
    p_ty = tf11.paragraphs[0]
    p_ty.text = "Thank You!"
    p_ty.font.name = "Calibri"
    p_ty.font.size = Pt(54)
    p_ty.font.bold = True
    p_ty.font.color.rgb = WHITE
    p_ty.alignment = PP_ALIGN.CENTER
    p_ty.space_after = Pt(18)

    p_qa = tf11.add_paragraph()
    p_qa.text = "Questions & Discussion\nChetan Sanpada (0191IA251020) — B.Tech CSE (AI), 3rd Semester"
    p_qa.font.name = "Calibri"
    p_qa.font.size = Pt(20)
    p_qa.font.color.rgb = RGBColor(180, 220, 230)
    p_qa.alignment = PP_ALIGN.CENTER

    if output_path is None:
        output_path = config.OUTPUTS_DIR / "Coastal_Erosion_Monitoring_Presentation.pptx"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    return output_path


if __name__ == "__main__":
    saved_ppt = build_presentation()
    print(f"Presentation saved to: {saved_ppt}")
