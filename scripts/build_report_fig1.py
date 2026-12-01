"""Generate Figure 1 (four-stage workflow diagram) for the Group 4 report.

Usage (from repository root):
    .\\.venv\\Scripts\\python.exe -X utf8 -B scripts/build_report_fig1.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = REPO_ROOT / "output" / "report" / "fig1_workflow.png"

# Clean publication palette
NAVY = "#102F50"
BLUE = "#2B6A8E"
TEAL = "#1F737A"
OCHRE = "#A6631B"
ICE = "#F0F6F9"
TEAL_BG = "#EAF4F4"
WARM_BG = "#FCF5EB"
SLATE_BG = "#F3F6F8"
BORDER = "#9BB1C0"
INK = "#142E44"
MUTED = "#4A6173"


def generate_fig1(out_path: Path = DEFAULT_OUTPUT, dpi: int = 300) -> Path:
    """Render the four-stage Steam review mining workflow diagram to PNG."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial"]

    fig, ax = plt.subplots(figsize=(11.6, 4.35), dpi=dpi)
    ax.set_xlim(0, 11.6)
    ax.set_ylim(0, 4.35)
    ax.axis("off")

    def card(x, y, w, h, title, color, fill, border_col=None, hh=0.40, title_fs=10.0):
        bcol = border_col or color
        box = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.0,rounding_size=0.10",
            facecolor=fill,
            edgecolor=bcol,
            linewidth=1.4,
            zorder=2,
        )
        ax.add_patch(box)
        hdr = FancyBboxPatch(
            (x, y + h - hh),
            w,
            hh,
            boxstyle="round,pad=0.0,rounding_size=0.10",
            facecolor=color,
            edgecolor=color,
            linewidth=0.8,
            zorder=3,
        )
        ax.add_patch(hdr)
        rect = plt.Rectangle((x, y + h - hh), w, 0.12, facecolor=color, edgecolor="none", zorder=3)
        ax.add_patch(rect)
        ax.text(
            x + w / 2,
            y + h - hh / 2,
            title,
            color="white",
            fontsize=title_fs,
            fontweight="bold",
            ha="center",
            va="center",
            zorder=4,
        )

    def pill(x, y, w, h, text, subtext=None, fill="white", border_col=BORDER, text_col=INK, fs=8.8, sub_fs=7.8, bold=True):
        p = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.0,rounding_size=0.07",
            facecolor=fill,
            edgecolor=border_col,
            linewidth=1.05,
            zorder=4,
        )
        ax.add_patch(p)
        if subtext:
            ax.text(
                x + w / 2,
                y + h * 0.65,
                text,
                color=text_col,
                fontsize=fs,
                fontweight="bold" if bold else "normal",
                ha="center",
                va="center",
                zorder=5,
            )
            ax.text(
                x + w / 2,
                y + h * 0.28,
                subtext,
                color=MUTED,
                fontsize=sub_fs,
                ha="center",
                va="center",
                zorder=5,
            )
        else:
            ax.text(
                x + w / 2,
                y + h / 2,
                text,
                color=text_col,
                fontsize=fs,
                fontweight="bold" if bold else "normal",
                ha="center",
                va="center",
                zorder=5,
            )

    def arrow(x1, y1, x2, y2, color=NAVY, lw=1.9):
        arr = FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            arrowstyle="-|>,head_length=7.0,head_width=4.0",
            color=color,
            linewidth=lw,
            zorder=6,
        )
        ax.add_patch(arr)

    # Geometry for 4 balanced columns
    y_top = 0.85
    h_main = 3.25
    w1, w2, w3, w4 = 2.30, 2.55, 2.55, 2.70
    gap = 0.44
    x1 = 0.14
    x2 = x1 + w1 + gap
    x3 = x2 + w2 + gap
    x4 = x3 + w3 + gap
    y_mid = y_top + (h_main - 0.40) / 2

    # --- COLUMN 1: DATA & CLEANING ---
    card(x1, y_top, w1, h_main, "1. Data & Cleaning", NAVY, ICE, border_col="#6F8DA3")
    c1_items = [
        ("50 Steam Games", "183-day frozen window"),
        ("19,486 Reviews", "10,000 EN / 9,486 ZH"),
        ("Audit & Metadata", "SHA-256 + 4 partial flags"),
        ("Clean Cohorts", "19,395 assoc. / 13,149 fit"),
    ]
    py = y_top + h_main - 0.40 - 0.16
    ph = 0.56
    pgap = 0.13
    for title, sub in c1_items:
        pill(x1 + 0.13, py - ph, w1 - 0.26, ph, title, sub, fill="white", border_col="#B9CAD6", fs=8.8, sub_fs=7.6)
        py -= ph + pgap

    # --- COLUMN 2: BASELINES & AUDIT ---
    card(x2, y_top, w2, h_main, "2. Baselines & Audit", BLUE, SLATE_BG, border_col="#7AA1BA")
    pill(x2 + 0.14, y_top + 2.08, w2 - 0.28, 0.62, "TF-IDF + NMF", "Separate EN / ZH models", fill="white", border_col="#AFC5D4", fs=9.0, sub_fs=7.8)
    pill(x2 + 0.14, y_top + 1.32, w2 - 0.28, 0.62, "BGE-M3 Doc Clustering", "KMeans / Ward / Average", fill="white", border_col="#AFC5D4", fs=9.0, sub_fs=7.8)
    pill(
        x2 + 0.14,
        y_top + 0.20,
        w2 - 0.28,
        0.80,
        "Label-Blind Audit",
        "300 reviews & 30 clusters\nMotivated fragment redesign",
        fill=WARM_BG,
        border_col=OCHRE,
        text_col=OCHRE,
        fs=9.0,
        sub_fs=7.5,
    )
    arrow(x2 + w2 / 2, y_top + 1.29, x2 + w2 / 2, y_top + 1.03, color=OCHRE, lw=1.5)

    # --- COLUMN 3: FRAGMENT TOPICS ---
    card(x3, y_top, w3, h_main, "3. Fragment Topics", TEAL, TEAL_BG, border_col="#5B9BA3")
    c3_items = [
        ("BGE-M3 Fragment KMeans", "7,269 fit units: K=10 (ARI 0.75)"),
        ("Structured Entry Repair", "Expanded pool: 34,491 fragments"),
        ("37 Multilingual Seeds", "Cluster gate + generic filter"),
        ("8 Themes (T01-T08)", "5,301 all (27.2%) / 3,996 fit"),
    ]
    py = y_top + h_main - 0.40 - 0.16
    for idx, (title, sub) in enumerate(c3_items):
        is_last = idx == 3
        pill(
            x3 + 0.14,
            py - ph,
            w3 - 0.28,
            ph,
            title,
            sub,
            fill="#D8ECEE" if is_last else "white",
            border_col=TEAL if is_last else "#9DC4C8",
            text_col=NAVY if is_last else INK,
            fs=8.8,
            sub_fs=7.6,
        )
        py -= ph + pgap

    # --- COLUMN 4: DOWNSTREAM RQs ---
    card(x4, y_top, w4, h_main, "4. Analyses (RQ1-RQ5)", NAVY, ICE, border_col="#6F8DA3")
    rq_items = [
        ("RQ1  Topic Prevalence", TEAL, "white", "#9DC4C8"),
        ("RQ2  Recommendation Odds", TEAL, "white", "#9DC4C8"),
        ("RQ3  EN vs. ZH Gaps", TEAL, "white", "#9DC4C8"),
        ("RQ4  Playtime Patterns", TEAL, "white", "#9DC4C8"),
        ("RQ5  Label Prediction", OCHRE, WARM_BG, "#D1A66E"),
    ]
    py = y_top + h_main - 0.40 - 0.14
    rph = 0.44
    rgap = 0.115
    for label, tcol, bg, bcol in rq_items:
        p = FancyBboxPatch(
            (x4 + 0.14, py - rph),
            w4 - 0.28,
            rph,
            boxstyle="round,pad=0.0,rounding_size=0.07",
            facecolor=bg,
            edgecolor=bcol,
            linewidth=1.1,
            zorder=4,
        )
        ax.add_patch(p)
        ax.text(x4 + 0.28, py - rph / 2, label, color=tcol, fontsize=8.8, fontweight="bold", ha="left", va="center", zorder=5)
        py -= rph + rgap

    # --- MAIN HORIZONTAL ARROWS ---
    arrow(x1 + w1 + 0.04, y_mid, x2 - 0.04, y_mid, color=NAVY)
    arrow(x2 + w2 + 0.04, y_mid, x3 - 0.04, y_mid, color=OCHRE)
    arrow(x3 + w3 + 0.04, y_mid, x4 - 0.04, y_mid, color=TEAL)

    # --- FOOTER SAFEGUARD BAR ---
    bar = FancyBboxPatch(
        (x1, 0.14),
        (x4 + w4) - x1,
        0.46,
        boxstyle="round,pad=0.0,rounding_size=0.08",
        facecolor="#E8EFF4",
        edgecolor=NAVY,
        linewidth=1.1,
        zorder=2,
    )
    ax.add_patch(bar)
    ax.text(
        (x1 + x4 + w4) / 2,
        0.37,
        "Validation Safeguards:   Unsupervised topics (zero label leakage)   |   Cluster-robust SEs & Holm correction   |   11-16 sensitivity checks per RQ",
        fontsize=8.6,
        fontweight="bold",
        color=NAVY,
        ha="center",
        va="center",
        zorder=3,
    )

    plt.tight_layout(pad=0.10)
    plt.savefig(out_path, dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Figure 1 workflow diagram for the Group 4 report.")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output PNG path (default: output/report/fig1_workflow.png).",
    )
    parser.add_argument("--dpi", type=int, default=300, help="Output resolution in DPI (default: 300).")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    saved = generate_fig1(out_path=args.output, dpi=args.dpi)
    print(f"Generated Figure 1: {saved} ({saved.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
