import os
import sys
import json
import re
import io
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from PIL import Image

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

# ── Brand colours ────────────────────────────────────────────────────────────
BG       = RGBColor(0x26, 0x22, 0x62)   # #262262 dark navy
TEAL     = RGBColor(0x26, 0x95, 0xA2)   # #2695A2 primary accent
BLUE2    = RGBColor(0x19, 0x78, 0xA5)   # #1978A5 secondary accent
WHITE    = RGBColor(0xFF, 0xFF, 0xFF)
GRAY     = RGBColor(0x95, 0x96, 0x98)

SLIDE_W  = Inches(13.33)
SLIDE_H  = Inches(7.5)

LOGO_PATH = "Logo Profit+ (3) .png"


# ── Helpers ───────────────────────────────────────────────────────────────────

def hex_tuple(rgb: RGBColor):
    return (rgb[0] / 255, rgb[1] / 255, rgb[2] / 255)

BRAND_PALETTE = [hex_tuple(TEAL), hex_tuple(BLUE2), hex_tuple(GRAY),
                 (0.6, 0.8, 0.9), (0.4, 0.6, 0.8)]


def add_bg(slide):
    """Fill slide background with dark navy."""
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = BG


def add_footer(slide, slide_num: int):
    """Thin teal strip + slide number at the bottom."""
    strip = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        Inches(0), Inches(7.2), SLIDE_W, Inches(0.3),
    )
    strip.fill.solid()
    strip.fill.fore_color.rgb = TEAL
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(12.8), Inches(7.2), Inches(0.5), Inches(0.3))
    tf = tb.text_frame
    tf.word_wrap = False
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    run = p.add_run()
    run.text = str(slide_num)
    run.font.size = Pt(9)
    run.font.color.rgb = BG
    run.font.bold = True


def add_logo_watermark(slide):
    """Small logo bottom-right on content slides."""
    if os.path.exists(LOGO_PATH):
        slide.shapes.add_picture(LOGO_PATH, Inches(11.9), Inches(6.85), Inches(1.2), Inches(0.5))


def add_title(slide, title_text: str, top=Inches(0.3), font_size=Pt(32)):
    tb = slide.shapes.add_textbox(Inches(0.5), top, Inches(12.3), Inches(0.9))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = title_text
    run.font.name = "Coolvetica"
    run.font.size = font_size
    run.font.color.rgb = TEAL
    run.font.bold = False


def add_body_text(slide, text: str, left, top, width, height, size=Pt(14), color=WHITE, bold=False):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = text
    run.font.name = "Poppins"
    run.font.size = size
    run.font.color.rgb = color
    run.font.bold = bold
    return tb


def add_bullet_list(slide, items: list, left, top, width, height, size=Pt(13)):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.add_paragraph() if i > 0 else tf.paragraphs[0]
        p.space_before = Pt(4)
        run = p.add_run()
        run.text = f"• {item}"
        run.font.name = "Poppins"
        run.font.size = size
        run.font.color.rgb = WHITE


def chart_to_image(fig) -> io.BytesIO:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight",
                facecolor=hex_tuple(BG), edgecolor="none", dpi=150)
    buf.seek(0)
    plt.close(fig)
    return buf


def add_teal_accent_line(slide, top):
    """Thin horizontal teal line used as a section separator."""
    line = slide.shapes.add_shape(1, Inches(0.5), top, Inches(12.3), Pt(2))
    line.fill.solid()
    line.fill.fore_color.rgb = TEAL
    line.line.fill.background()


# ── Slide builders ────────────────────────────────────────────────────────────

def slide_title(prs, niche: str, date_str: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    add_bg(slide)

    # Logo top-left
    if os.path.exists(LOGO_PATH):
        slide.shapes.add_picture(LOGO_PATH, Inches(0.4), Inches(0.3), Inches(2.5), Inches(1.0))

    # Main title
    tb = slide.shapes.add_textbox(Inches(1.0), Inches(2.2), Inches(11.0), Inches(2.0))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = niche.title()
    run.font.name = "Coolvetica"
    run.font.size = Pt(52)
    run.font.color.rgb = WHITE

    # Subtitle
    tb2 = slide.shapes.add_textbox(Inches(1.0), Inches(4.0), Inches(11.0), Inches(0.7))
    tf2 = tb2.text_frame
    p2 = tf2.paragraphs[0]
    run2 = p2.add_run()
    run2.text = "YouTube Niche Analysis Report"
    run2.font.name = "Coolvetica"
    run2.font.size = Pt(24)
    run2.font.color.rgb = TEAL

    # Date
    tb3 = slide.shapes.add_textbox(Inches(1.0), Inches(4.75), Inches(6.0), Inches(0.5))
    tf3 = tb3.text_frame
    p3 = tf3.paragraphs[0]
    run3 = p3.add_run()
    run3.text = f"Generated {date_str}  |  Powered by Profit+"
    run3.font.name = "Poppins"
    run3.font.size = Pt(13)
    run3.font.color.rgb = GRAY

    # Bottom bar
    strip = slide.shapes.add_shape(1, Inches(0), Inches(7.2), SLIDE_W, Inches(0.3))
    strip.fill.solid()
    strip.fill.fore_color.rgb = TEAL
    strip.line.fill.background()


def slide_executive_summary(prs, ai_insights: dict, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_footer(slide, slide_num)
    add_logo_watermark(slide)
    add_title(slide, "Executive Summary")
    add_teal_accent_line(slide, Inches(1.25))

    items = ai_insights.get("executive_summary", ["No insights available."])
    add_bullet_list(slide, items, Inches(0.7), Inches(1.45), Inches(11.9), Inches(5.5), size=Pt(16))


def slide_top_videos(prs, top_videos: list, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_footer(slide, slide_num)
    add_logo_watermark(slide)
    add_title(slide, "Top 10 Trending Videos")
    add_teal_accent_line(slide, Inches(1.25))

    headers = ["#", "Title", "Views", "Eng. Rate", "Format"]
    col_widths = [Inches(0.4), Inches(6.8), Inches(1.5), Inches(1.3), Inches(1.5)]
    col_starts = [Inches(0.3)]
    for w in col_widths[:-1]:
        col_starts.append(col_starts[-1] + w)

    row_h = Inches(0.47)
    header_top = Inches(1.35)

    # Header row background
    hdr_bg = slide.shapes.add_shape(1, Inches(0.3), header_top, Inches(12.0), row_h)
    hdr_bg.fill.solid()
    hdr_bg.fill.fore_color.rgb = TEAL
    hdr_bg.line.fill.background()

    for i, (hdr, x, w) in enumerate(zip(headers, col_starts, col_widths)):
        tb = slide.shapes.add_textbox(x, header_top + Pt(4), w, row_h)
        tf = tb.text_frame
        p = tf.paragraphs[0]
        run = p.add_run()
        run.text = hdr
        run.font.name = "Poppins"
        run.font.size = Pt(11)
        run.font.bold = True
        run.font.color.rgb = BG

    for row_idx, v in enumerate(top_videos[:10]):
        row_top = header_top + row_h * (row_idx + 1)
        if row_idx % 2 == 0:
            row_bg = slide.shapes.add_shape(1, Inches(0.3), row_top, Inches(12.0), row_h)
            row_bg.fill.solid()
            row_bg.fill.fore_color.rgb = RGBColor(0x30, 0x2A, 0x72)
            row_bg.line.fill.background()

        title_short = v["title"][:55] + "…" if len(v["title"]) > 55 else v["title"]
        cells = [
            str(row_idx + 1),
            title_short,
            f"{v['views']:,}",
            f"{v['engagement_rate']}%",
            v["content_format"],
        ]
        for cell_text, x, w in zip(cells, col_starts, col_widths):
            tb = slide.shapes.add_textbox(x, row_top + Pt(3), w, row_h)
            tf = tb.text_frame
            p = tf.paragraphs[0]
            run = p.add_run()
            run.text = cell_text
            run.font.name = "Poppins"
            run.font.size = Pt(10)
            run.font.color.rgb = WHITE


def slide_engagement_chart(prs, top_videos: list, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_footer(slide, slide_num)
    add_logo_watermark(slide)
    add_title(slide, "Engagement Rate — Top Videos")
    add_teal_accent_line(slide, Inches(1.25))

    videos = sorted(top_videos[:10], key=lambda v: v["engagement_rate"])
    labels = [v["title"][:30] + "…" if len(v["title"]) > 30 else v["title"] for v in videos]
    values = [v["engagement_rate"] for v in videos]

    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor(hex_tuple(BG))
    ax.set_facecolor(hex_tuple(BG))
    bars = ax.barh(labels, values, color=[hex_tuple(TEAL)] * len(values), height=0.6)
    ax.bar_label(bars, fmt="%.2f%%", padding=4, color="white", fontsize=9)
    ax.set_xlabel("Engagement Rate (%)", color="white")
    ax.tick_params(colors="white", labelsize=9)
    ax.spines[:].set_color(hex_tuple(GRAY))
    ax.xaxis.label.set_color("white")
    plt.tight_layout(pad=1.0)

    buf = chart_to_image(fig)
    slide.shapes.add_picture(buf, Inches(0.5), Inches(1.4), Inches(12.3), Inches(5.5))


def slide_keywords(prs, top_keywords: list, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_footer(slide, slide_num)
    add_logo_watermark(slide)
    add_title(slide, "Trending Keywords")
    add_teal_accent_line(slide, Inches(1.25))

    words = top_keywords[:15]
    labels = [kw["word"] for kw in words]
    counts = [kw["count"] for kw in words]

    colors = [hex_tuple(TEAL) if i % 2 == 0 else hex_tuple(BLUE2) for i in range(len(labels))]

    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor(hex_tuple(BG))
    ax.set_facecolor(hex_tuple(BG))
    ax.bar(labels, counts, color=colors, width=0.6)
    ax.set_ylabel("Frequency", color="white")
    ax.tick_params(axis="x", rotation=35, colors="white", labelsize=9)
    ax.tick_params(axis="y", colors="white")
    ax.spines[:].set_color(hex_tuple(GRAY))
    plt.tight_layout(pad=1.0)

    buf = chart_to_image(fig)
    slide.shapes.add_picture(buf, Inches(0.5), Inches(1.4), Inches(12.3), Inches(5.5))


def slide_content_formats(prs, content_formats: list, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_footer(slide, slide_num)
    add_logo_watermark(slide)
    add_title(slide, "Content Format Breakdown")
    add_teal_accent_line(slide, Inches(1.25))

    labels = [f["format"].title() for f in content_formats]
    sizes = [f["count"] for f in content_formats]
    colors = BRAND_PALETTE[:len(labels)]

    fig, ax = plt.subplots(figsize=(7, 5))
    fig.patch.set_facecolor(hex_tuple(BG))
    ax.set_facecolor(hex_tuple(BG))
    wedges, texts, autotexts = ax.pie(
        sizes, labels=labels, autopct="%1.1f%%",
        colors=colors, startangle=140,
        textprops={"color": "white", "fontsize": 11},
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontsize(10)
    plt.tight_layout(pad=0.5)

    buf = chart_to_image(fig)
    slide.shapes.add_picture(buf, Inches(2.5), Inches(1.4), Inches(8.0), Inches(5.5))


def slide_top_channels(prs, top_channels: list, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_footer(slide, slide_num)
    add_logo_watermark(slide)
    add_title(slide, "Top 5 Channels")
    add_teal_accent_line(slide, Inches(1.25))

    headers = ["#", "Channel", "Subscribers", "Avg Views", "Videos in Niche"]
    col_widths = [Inches(0.4), Inches(5.5), Inches(2.0), Inches(2.0), Inches(2.0)]
    col_starts = [Inches(0.3)]
    for w in col_widths[:-1]:
        col_starts.append(col_starts[-1] + w)

    row_h = Inches(0.7)
    header_top = Inches(1.4)

    hdr_bg = slide.shapes.add_shape(1, Inches(0.3), header_top, Inches(12.2), row_h)
    hdr_bg.fill.solid()
    hdr_bg.fill.fore_color.rgb = TEAL
    hdr_bg.line.fill.background()

    for hdr, x, w in zip(headers, col_starts, col_widths):
        tb = slide.shapes.add_textbox(x, header_top + Pt(6), w, row_h)
        tf = tb.text_frame
        p = tf.paragraphs[0]
        run = p.add_run()
        run.text = hdr
        run.font.name = "Poppins"
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.color.rgb = BG

    for row_idx, ch in enumerate(top_channels[:5]):
        row_top = header_top + row_h * (row_idx + 1)
        if row_idx % 2 == 0:
            row_bg = slide.shapes.add_shape(1, Inches(0.3), row_top, Inches(12.2), row_h)
            row_bg.fill.solid()
            row_bg.fill.fore_color.rgb = RGBColor(0x30, 0x2A, 0x72)
            row_bg.line.fill.background()

        cells = [
            str(row_idx + 1),
            ch["channel_name"],
            f"{ch['subscribers']:,}",
            f"{ch.get('avg_views', 0):,}",
            str(ch["video_count"]),
        ]
        for cell_text, x, w in zip(cells, col_starts, col_widths):
            tb = slide.shapes.add_textbox(x, row_top + Pt(6), w, row_h)
            tf = tb.text_frame
            p = tf.paragraphs[0]
            run = p.add_run()
            run.text = cell_text
            run.font.name = "Poppins"
            run.font.size = Pt(12)
            run.font.color.rgb = WHITE


def slide_video_length(prs, duration_distribution: list, avg_duration: float, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_footer(slide, slide_num)
    add_logo_watermark(slide)
    add_title(slide, "Video Length Sweet Spot")
    add_teal_accent_line(slide, Inches(1.25))

    durations = [d for d in duration_distribution if 0 < d < 90]

    fig, ax = plt.subplots(figsize=(10, 4.5))
    fig.patch.set_facecolor(hex_tuple(BG))
    ax.set_facecolor(hex_tuple(BG))
    ax.hist(durations, bins=20, color=hex_tuple(TEAL), alpha=0.85, edgecolor=hex_tuple(BG))
    ax.axvline(avg_duration, color=hex_tuple(BLUE2), linestyle="--", linewidth=2,
               label=f"Avg: {avg_duration} min")
    ax.set_xlabel("Duration (minutes)", color="white")
    ax.set_ylabel("Number of Videos", color="white")
    ax.tick_params(colors="white")
    ax.spines[:].set_color(hex_tuple(GRAY))
    ax.legend(facecolor=hex_tuple(BG), labelcolor="white", fontsize=10)
    plt.tight_layout(pad=1.0)

    buf = chart_to_image(fig)
    slide.shapes.add_picture(buf, Inches(0.5), Inches(1.4), Inches(12.3), Inches(5.5))


def slide_opportunities(prs, ai_insights: dict, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_footer(slide, slide_num)
    add_logo_watermark(slide)
    add_title(slide, "Opportunities & Gaps")
    add_teal_accent_line(slide, Inches(1.25))

    items = ai_insights.get("opportunities", ["No opportunities identified."])
    add_bullet_list(slide, items, Inches(0.7), Inches(1.45), Inches(11.9), Inches(5.5), size=Pt(16))


def slide_action_items(prs, ai_insights: dict, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_footer(slide, slide_num)
    add_logo_watermark(slide)
    add_title(slide, "Action Items")
    add_teal_accent_line(slide, Inches(1.25))

    items = ai_insights.get("action_items", ["No action items generated."])
    add_bullet_list(slide, items, Inches(0.7), Inches(1.45), Inches(11.9), Inches(5.5), size=Pt(15))


# ── Main ──────────────────────────────────────────────────────────────────────

def create_slides(analysis_path: str) -> str:
    with open(analysis_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    niche = data["niche"]
    stats = data["stats"]
    ai_insights = data.get("ai_insights", {})
    date_str = datetime.now().strftime("%B %d, %Y")

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    slide_title(prs, niche, date_str)
    slide_executive_summary(prs, ai_insights, 2)
    slide_top_videos(prs, stats["top_videos"], 3)
    slide_engagement_chart(prs, stats["top_videos"], 4)
    slide_keywords(prs, stats["top_keywords"], 5)
    slide_content_formats(prs, stats["content_formats"], 6)
    slide_top_channels(prs, stats["top_channels"], 7)
    slide_video_length(prs, stats["duration_distribution"], stats["avg_duration_minutes"], 8)
    slide_opportunities(prs, ai_insights, 9)
    slide_action_items(prs, ai_insights, 10)

    os.makedirs(".tmp", exist_ok=True)
    date_tag = datetime.now().strftime("%Y%m%d")
    safe_niche = re.sub(r"[^\w]", "_", niche).lower()
    output_path = f".tmp/report_{safe_niche}_{date_tag}.pptx"
    prs.save(output_path)
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python create_slides.py <analysis_json_path>")
        sys.exit(1)

    path = sys.argv[1]
    print(f"Creating slide deck from: {path}")
    out = create_slides(path)
    print(f"Saved -> {out}")
    print(out)
