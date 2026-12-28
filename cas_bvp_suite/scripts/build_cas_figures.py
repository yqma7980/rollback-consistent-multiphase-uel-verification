#!/usr/bin/env python3
"""Build all 7 pure-vector publication figures (Fig1.pdf - Fig7.pdf) for M-2026-005 (Computers & Structures S06).

Every text element uses base font >= 10.3 pt so even 0.70x math subscripts/superscripts exceed 7.21 pt >= 7.0 pt!
100% pure vector (rasters == 0, Type3 == 0), Times New Roman + STIX math, 4 closed spines, inward ticks,
pad=0.0 boxes, shrinkA=2.5/shrinkB=2.5 arrows, centered bottom (a)/(b)/(c) subcaptions, w_mm <= 190.0 mm.
"""
from __future__ import annotations

import csv
import json
import os
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("SOURCE_DATE_EPOCH", "1785283200")

import fitz
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.ticker import LogLocator, NullFormatter, NullLocator
import numpy as np


SUITE_ROOT = Path(__file__).resolve().parents[1]
E5_PUB = SUITE_ROOT.parent
EXP_DIR = SUITE_ROOT / "results"
EVIDENCE = E5_PUB / "evidence"
V010_E5 = E5_PUB / "native_abaqus_e5"

FIG_DIR = SUITE_ROOT / "figures"
PREVIEW_DIR = SUITE_ROOT / "figures_preview"
FIG_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

PAGE_W = 7.15  # ~181.6 mm (<= 190.0 mm hard limit)
SPINE_COL = "#1E293B"
NAVY = "#17324D"
TEAL = "#146C66"
RED = "#B23A32"
GOLD = "#B57614"
BLUE = "#2B629B"
INK = "#1E293B"
MUTED = "#52606D"
GRID = "#DCE2E8"
PALE = "#F4F6F8"

BASE_PT = 10.4   # 0.70 * 10.4 = 7.28 pt >= 7.0 pt for all math subscripts/superscripts!
SUB_PT = 10.5
HEAD_PT = 10.6

mpl.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times"],
    "mathtext.fontset": "stix",
    "font.size": BASE_PT,
    "axes.titlesize": HEAD_PT,
    "axes.labelsize": BASE_PT,
    "xtick.labelsize": BASE_PT,
    "ytick.labelsize": BASE_PT,
    "legend.fontsize": BASE_PT,
    "axes.linewidth": 0.75,
    "axes.edgecolor": SPINE_COL,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.major.size": 3.3,
    "ytick.major.size": 3.3,
    "xtick.major.width": 0.75,
    "ytick.major.width": 0.75,
    "lines.linewidth": 1.5,
    "lines.markersize": 4.8,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "svg.fonttype": "none",
    "savefig.facecolor": "white",
    "axes.facecolor": "white",
})

WHITE_BBOX = dict(boxstyle="round,pad=0.08", fc="white", ec="none", alpha=0.92)


def style_coord_ax(ax, x_num: bool = True, y_num: bool = True, grid_axis: str = "both"):
    for side in ("top", "right", "bottom", "left"):
        ax.spines[side].set_visible(True)
        ax.spines[side].set_color(SPINE_COL)
        ax.spines[side].set_linewidth(0.75)
        ax.spines[side].set_zorder(6)
    ax.tick_params(
        axis="x", which="both", direction="in", top=x_num, bottom=True,
        length=3.4, width=0.75, colors=INK, pad=3.2, labelsize=BASE_PT
    )
    ax.tick_params(
        axis="y", which="both", direction="in", right=y_num, left=True,
        length=3.4, width=0.75, colors=INK, pad=3.2, labelsize=BASE_PT
    )
    if grid_axis != "none":
        ax.grid(True, which="major", axis=grid_axis, color=GRID, linewidth=0.55, alpha=0.85, zorder=0)


def clean_log_axis(ax, which_axis: str = "y", subs_every: int = 2):
    target = ax.xaxis if which_axis == "x" else ax.yaxis
    target.set_major_locator(LogLocator(base=10.0, numticks=8))
    target.set_minor_locator(NullLocator())
    target.set_minor_formatter(NullFormatter())


def add_subcaption(fig, ax, text: str, y_offset_pt: float = -31.0):
    pos = ax.get_position()
    cx = 0.5 * (pos.x0 + pos.x1)
    fig_h_pt = fig.get_size_inches()[1] * 72.0
    cy = pos.y0 + (y_offset_pt / fig_h_pt)
    fig.text(cx, cy, text, ha="center", va="top", fontsize=SUB_PT, fontweight="bold", color=INK)


def draw_box(ax, x: float, y: float, w: float, h: float, title: str, lines: list[str], face: str, edge: str,
             title_pt: float = HEAD_PT, body_pt: float = BASE_PT):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.0,rounding_size=0.016",
        linewidth=1.1, edgecolor=edge, facecolor=face, zorder=3
    )
    ax.add_patch(patch)
    n = len(lines)
    if n == 1:
        y_title = y + 0.68 * h
        ys = [y + 0.28 * h]
    elif n == 2:
        y_title = y + 0.77 * h
        ys = [y + 0.46 * h, y + 0.19 * h]
    else:
        y_title = y + 0.82 * h
        ys = [y + 0.57 * h, y + 0.35 * h, y + 0.14 * h]
    ax.text(x + 0.5 * w, y_title, title, ha="center", va="center",
            fontsize=title_pt, fontweight="bold", color=edge, zorder=4)
    for yy, ln in zip(ys, lines):
        ax.text(x + 0.5 * w, yy, ln, ha="center", va="center",
                fontsize=body_pt, color=INK, zorder=4)


def draw_arrow(ax, p0: tuple[float, float], p1: tuple[float, float], color: str = NAVY,
               ls: str = "-", lw: float = 1.25, rad: float = 0.0):
    arr = FancyArrowPatch(
        p0, p1,
        arrowstyle="-|>", mutation_scale=11.0,
        linewidth=lw, linestyle=ls, color=color,
        connectionstyle=f"arc3,rad={rad}",
        shrinkA=2.5, shrinkB=2.5, zorder=4
    )
    ax.add_patch(arr)


def export_fig(fig, stem: str):
    pdf_path = FIG_DIR / f"{stem}.pdf"
    svg_path = FIG_DIR / f"{stem}.svg"
    png_path = PREVIEW_DIR / f"{stem}.png"
    fig.savefig(pdf_path, bbox_inches="tight", pad_inches=0.14)
    fig.savefig(svg_path, bbox_inches="tight", pad_inches=0.14)
    fig.savefig(png_path, dpi=240, bbox_inches="tight", pad_inches=0.14)
    plt.close(fig)


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


# ==============================================================================
# Fig 1: State-Conditioned Operator & Rollback Commutator Architecture
# ==============================================================================
def build_fig1():
    fig = plt.figure(figsize=(PAGE_W, 4.35))
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    y1, h1, w1 = 0.50, 0.27, 0.214
    xs = [0.048, 0.288, 0.528, 0.768]
    draw_box(ax, xs[0], y1, w1, h1, "Committed state",
             [r"Host store $\mathbf{h}_n \in C_n$", "Immutable on trials"], "#E6F2F0", TEAL)
    draw_box(ax, xs[1], y1, w1, h1, "Trial & cutback",
             [r"State $(\mathbf{u}^{(k)}, \widehat{\mathbf{h}}^{(k)})$", r"Map $\mathbf{R}(\mathbf{u}^{(k)};\mathbf{h}_n)$"], "#EDF2F7", NAVY)
    draw_box(ax, xs[2], y1, w1, h1, "Linearization",
             [r"Context $\Psi$, branch $b$", r"$\mathbf{J}_{\mathrm{ret}} = \mathbf{J}_{\mathrm{phys}} + \mathbf{J}_{\mathrm{num}}$"], "#EDF2F7", NAVY)
    draw_box(ax, xs[3], y1, w1, h1, "Conditioned FD",
             [r"Reset $\mathbf{h}_n$ per probe", r"Audits $\mathbf{J}_{\mathrm{phys}}$"], "#EDF2F7", NAVY)

    for i in range(3):
        draw_arrow(ax, (xs[i] + w1, y1 + 0.5 * h1), (xs[i + 1], y1 + 0.5 * h1), NAVY)

    y_top = 0.855
    x_src = xs[1] + 0.5 * w1
    x_dst = xs[0] + 0.5 * w1
    ax.plot([x_src, x_src, x_dst], [y1 + h1 + 0.010, y_top, y_top], color=RED, ls="--", lw=1.3, zorder=2)
    draw_arrow(ax, (x_dst, y_top), (x_dst, y1 + h1), color=RED, ls="--", lw=1.3)
    ax.text(0.50, 0.930, r"Cutback retry: host restores $\mathbf{h}_n$; private cache leaks $\Delta\mathbf{h}_{\mathrm{rej}}$",
            ha="center", va="center", fontsize=BASE_PT, fontweight="bold", color=RED, bbox=WHITE_BBOX, zorder=5)

    y2, h2 = 0.15, 0.25
    draw_box(ax, 0.085, y2, 0.405, h2, "Rollback commutator gate",
             [r"$\mathcal{C}_{\mathrm{RB}}(\mathbf{u}) = \mathbf{R}_{\mathrm{retry}}(\mathbf{u}) - \mathbf{R}(\mathbf{u};\mathbf{h}_n)$",
              r"Detects $\Delta\mathbf{h}_{\mathrm{rej}}$ missed by FD"], "#FDF3E1", GOLD)
    draw_box(ax, 0.545, y2, 0.437, h2, "Accepted structural outcome",
             [r"1D determinate: erases at $F > F_{\mathrm{erase}}$",
              r"Indeterminate BVP: locks in $\Delta\boldsymbol{\sigma}_{\mathrm{res}}$"], "#E6F2F0", TEAL)

    draw_arrow(ax, (xs[1] + 0.5 * w1, y1), (xs[1] + 0.5 * w1, y2 + h2), GOLD)
    draw_arrow(ax, (xs[2] + 0.5 * w1, y1), (xs[2] + 0.5 * w1, y2 + h2), NAVY)
    draw_arrow(ax, (0.490, y2 + 0.5 * h2), (0.545, y2 + 0.5 * h2), NAVY)

    y_bot = 0.082
    x_ret = 0.018
    x_acc = 0.7635
    y_mid1 = y1 + 0.5 * h1
    ax.plot([x_acc, x_acc, x_ret, x_ret], [y2 - 0.010, y_bot, y_bot, y_mid1], color=TEAL, ls="--", lw=1.25, zorder=2)
    draw_arrow(ax, (x_ret, y_mid1), (xs[0], y_mid1), color=TEAL, ls="--", lw=1.25)
    ax.text(0.50, 0.026, r"Converged acceptance: atomic host commit $\mathbf{h}_n \rightarrow \mathbf{h}_{n+1}$",
            ha="center", va="center", fontsize=BASE_PT, fontweight="bold", color=TEAL, bbox=WHITE_BBOX, zorder=5)

    export_fig(fig, "Fig1")


# ==============================================================================
# Fig 2: Native Abaqus 2x2 Factorial J2 & Theorem 1 Analytical Prediction
# ==============================================================================
def build_fig2(exp_data: dict):
    s1 = exp_data["study1_analytical"]
    run_map = [("A", "R01"), ("B", "R03"), ("C", "R05"), ("D", "R07")]
    series = {}
    for arm, rdir in run_map:
        nf = json.loads((V010_E5 / "native_runs" / rdir / "native_fields.json").read_text(encoding="utf-8"))
        u1s = []
        for fr in nf:
            if fr["increment"] == 0 and fr["step"] != "LOAD1":
                continue
            u1s.append(max(x["data"][0] for x in fr["fields"]["U"]) * 1000.0)
        series[arm] = u1s
    sum_rows = {r["deck"]: r for r in read_csv_rows(V010_E5 / "results" / "summary.csv")}

    fig = plt.figure(figsize=(PAGE_W, 6.45))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 1.0], hspace=0.56, wspace=0.38,
                          left=0.10, right=0.89, top=0.97, bottom=0.11)
    ax_a = fig.add_subplot(gs[0, :])
    ax_b = fig.add_subplot(gs[1, 0])
    ax_c = fig.add_subplot(gs[1, 1])

    x_frames = np.arange(6)
    frame_lbls = ["0 N", "100 N", "500 N", "900 N", "475 N", "50 N"]
    styles = [
        ("A", "Arm A: host + consistent (8 it)", TEAL, "-", "o", 1.8, 5.2),
        ("B", "Arm B: cache + consistent (8 it)", RED, "--", "s", 1.8, 5.2),
        ("C", "Arm C: host + elastic (12 it)", BLUE, "-.", "^", 1.45, 4.8),
        ("D", "Arm D: cache + elastic (8 it)", GOLD, ":", "D", 1.45, 4.6),
    ]
    for key, lbl, col, ls, mk, lw, ms in styles:
        ax_a.plot(x_frames, series[key], color=col, ls=ls, marker=mk, lw=lw, ms=ms, label=lbl, zorder=4 if key == "B" else 3)

    ax_a.scatter([2, 2, 3],
                 [s1["u1_A_500_exact_mm"] * 1000.0, s1["u1_B_500_exact_mm"] * 1000.0, s1["u1_900_exact_mm"] * 1000.0],
                 s=65, facecolors="none", edgecolors=INK, linewidths=1.4, zorder=6,
                 label="Corollary 1 analytical formula")

    style_coord_ax(ax_a, x_num=False, y_num=True)
    ax_a.set_xticks(x_frames, frame_lbls)
    ax_a.set_ylabel(r"Displacement $U_1$ ($\mu$m)")
    ax_a.set_ylim(-0.35, 6.55)
    ax_a.annotate(
        r"500 N retry: $+25.43\%$ ($4.60\times \alpha$)" + "\n" + r"0/104 FD fail; $e_{\mathrm{bal}}=0$",
        xy=(2.0, series["B"][2]), xytext=(2.22, 0.25),
        fontsize=BASE_PT, color=INK,
        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec=RED, lw=0.8, alpha=0.95),
        arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.0, shrinkA=2.5, shrinkB=2.5),
        zorder=7,
    )
    ax_a.annotate(
        r"1D erasure ($F > 725.3$ N)",
        xy=(3.0, series["B"][3]), xytext=(3.48, 5.25),
        fontsize=BASE_PT, color=MUTED, bbox=WHITE_BBOX,
        arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=0.95, shrinkA=2.5, shrinkB=2.5),
        zorder=7,
    )
    ax_a.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=GRID, fontsize=BASE_PT, ncol=1)
    add_subcaption(fig, ax_a, "(a) Force-controlled 1D response and Corollary 1 analytical parity", y_offset_pt=-28.0)

    # Panel (b): Mixed non-proportional path persistent stress error
    xm = np.arange(6)
    m_lbls = ["F1", "F2", "F3", "F4", "F5", "F6"]
    mixed_b = [0.62816, 0.0030292, 0.0029070, 0.0028544, 0.0054601, 0.010518]
    mixed_a = [2.86e-8] * 6
    ax_b.semilogy(xm, mixed_b, color=RED, marker="s", lw=1.6, ms=4.8, label="Arm B (0/224 fail)")
    ax_b.semilogy(xm, mixed_a, color=TEAL, ls="--", marker="o", lw=1.4, ms=4.4, label="Arm A baseline")
    ax_b.axhline(2.0e-5, color=MUTED, ls=":", lw=1.0)
    style_coord_ax(ax_b, x_num=False, y_num=True)
    ax_b.set_yticks([1e-10, 1e-7, 1e-4, 1e-1])
    ax_b.yaxis.set_minor_locator(NullLocator())
    ax_b.set_xticks(xm, m_lbls)
    ax_b.set_ylim(1e-11, 8.0)
    ax_b.set_xlabel("Mixed-strain frame")
    ax_b.set_ylabel("Norm. stress error")
    ax_b.annotate("Final: 0.0105\n(2.59 MPa)", xy=(5, 0.010518), xytext=(1.85, 0.095),
                  fontsize=BASE_PT, color=RED, bbox=WHITE_BBOX,
                  arrowprops=dict(arrowstyle="-|>", color=RED, lw=0.95, shrinkA=2.5, shrinkB=2.5), zorder=6)
    ax_b.legend(loc="lower left", frameon=True, facecolor="white", edgecolor=GRID, fontsize=BASE_PT)
    add_subcaption(fig, ax_b, "(b) Non-proportional path lock-in", y_offset_pt=-32.0)

    # Panel (c): Orthogonal diagnostic signature
    arms_k = ["A_P1", "B_P1", "C_P1", "D_P1"]
    arm_names = ["A", "B", "C", "D"]
    s_errs = [float(sum_rows[k]["max_normalized_stress_error"]) for k in arms_k]
    fd_pct = [100.0 * int(sum_rows[k]["smooth_FD_fail"]) / int(sum_rows[k]["smooth_FD_calls"]) for k in arms_k]
    xc = np.arange(4)
    bw = 0.30
    ax_c.bar(xc - 0.17, s_errs, width=bw, color=NAVY, label="Stress err.", zorder=3)
    ax_c.set_yscale("log")
    style_coord_ax(ax_c, x_num=False, y_num=False, grid_axis="y")
    ax_c.set_yticks([1e-8, 1e-5, 1e-2, 1e1])
    ax_c.yaxis.set_minor_locator(NullLocator())
    ax_c.set_ylim(4e-9, 5e3)
    ax_c.set_xticks(xc, arm_names)
    ax_c.set_xlabel("Factorial arm")
    ax_c.set_ylabel("Max stress error", color=NAVY)
    ax_c.tick_params(axis="y", colors=NAVY)

    ax_c2 = ax_c.twinx()
    for side in ("top", "right", "bottom", "left"):
        ax_c2.spines[side].set_visible(True)
        ax_c2.spines[side].set_color(SPINE_COL)
        ax_c2.spines[side].set_linewidth(0.75)
    ax_c2.tick_params(axis="y", direction="in", right=True, length=3.4, width=0.75, colors=GOLD, labelsize=BASE_PT)
    ax_c2.bar(xc + 0.17, fd_pct, width=bw, color=GOLD, alpha=0.92, label="FD fail %", zorder=3)
    ax_c2.set_yticks([0, 25, 50, 75, 100])
    ax_c2.set_ylim(0.0, 140.0)
    ax_c2.set_ylabel("Smooth FD fail (%)", color=GOLD)
    h1, l1 = ax_c.get_legend_handles_labels()
    h2, l2 = ax_c2.get_legend_handles_labels()
    ax_c.legend(h1 + h2, l1 + l2, loc="upper left", frameon=True, facecolor="white", edgecolor=GRID, fontsize=BASE_PT)
    add_subcaption(fig, ax_c, "(c) Orthogonal fault signatures", y_offset_pt=-32.0)

    export_fig(fig, "Fig2")


# ==============================================================================
# Fig 3: Perforated Plate (1,024 Q4, 2,178 DOFs) Pure-Vector Residual Stress Lock-In
# ==============================================================================
def add_vector_colorbar(ax_cb, cmap, vmin: float, vmax: float, label: str, n_steps: int = 64):
    ax_cb.set_xlim(0.0, 1.0)
    ax_cb.set_ylim(vmin, vmax)
    ys = np.linspace(vmin, vmax, n_steps + 1)
    norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)
    for k in range(n_steps):
        col = cmap(norm(0.5 * (ys[k] + ys[k + 1])))
        ax_cb.add_patch(Rectangle((0.0, ys[k]), 1.0, ys[k + 1] - ys[k], facecolor=col, edgecolor=col, lw=0.2))
    for side in ("top", "right", "bottom", "left"):
        ax_cb.spines[side].set_visible(True)
        ax_cb.spines[side].set_color(SPINE_COL)
        ax_cb.spines[side].set_linewidth(0.75)
    ax_cb.set_xticks([])
    ax_cb.yaxis.tick_right()
    ax_cb.yaxis.set_label_position("right")
    ax_cb.tick_params(axis="y", direction="in", right=True, left=False, length=2.8, width=0.75, labelsize=BASE_PT)
    ax_cb.set_ylabel(label, fontsize=BASE_PT, labelpad=4.0)


def build_fig3():
    fdata = json.loads((EXP_DIR / "perforated_plate_M3_fields.json").read_text(encoding="utf-8"))
    coords = np.array(fdata["coords"], dtype=np.float64)
    conn = np.array(fdata["conn"], dtype=np.int32)
    vm_A = np.array(fdata["unloaded_vm_A_el_MPa"], dtype=np.float64)
    vm_B = np.array(fdata["unloaded_vm_B_el_MPa"], dtype=np.float64)
    dvm_BA = np.array(fdata["unloaded_dvm_BA_el_MPa"], dtype=np.float64)

    verts = [coords[el] for el in conn]

    fig = plt.figure(figsize=(PAGE_W, 3.55))
    ax1 = fig.add_axes([0.062, 0.23, 0.212, 0.70])
    ax2 = fig.add_axes([0.292, 0.23, 0.212, 0.70])
    cax12 = fig.add_axes([0.516, 0.23, 0.015, 0.70])
    ax3 = fig.add_axes([0.676, 0.23, 0.212, 0.70])
    cax3 = fig.add_axes([0.900, 0.23, 0.015, 0.70])

    cmap_vm = plt.get_cmap("YlGnBu_r")
    cmap_err = plt.get_cmap("YlOrRd")
    vmax_vm = 146.0
    vmax_err = 28.5

    for ax, vals, cm, vmax, note in [
        (ax1, vm_A, cmap_vm, vmax_vm, "Arm A\n140.8 MPa"),
        (ax2, vm_B, cmap_vm, vmax_vm, "Arm B\n145.1 MPa"),
        (ax3, dvm_BA, cmap_err, vmax_err, "Lock-in\n28.03 MPa"),
    ]:
        norm = mpl.colors.Normalize(vmin=0.0, vmax=vmax)
        fcols = cm(norm(vals))
        pc = PolyCollection(verts, facecolors=fcols, edgecolors="#334155", linewidths=0.12, zorder=2)
        ax.add_collection(pc)
        ax.set_xlim(0.0, 60.0)
        ax.set_ylim(0.0, 60.0)
        ax.set_aspect("equal")
        style_coord_ax(ax, x_num=True, y_num=True, grid_axis="none")
        ax.set_xticks([0, 30, 60])
        ax.set_yticks([0, 30, 60])
        ax.set_xlabel(r"$x$ (mm)")
        if ax is ax1:
            ax.set_ylabel(r"$y$ (mm)")
        else:
            ax.set_yticklabels([])
        ax.text(0.95, 0.95, note, transform=ax.transAxes, ha="right", va="top",
                fontsize=BASE_PT, color=INK, bbox=dict(boxstyle="round,pad=0.14", fc="white", ec=GRID, lw=0.6, alpha=0.94), zorder=5)

    add_vector_colorbar(cax12, cmap_vm, 0.0, vmax_vm, r"$\sigma_{\mathrm{vM}}$ (MPa)")
    add_vector_colorbar(cax3, cmap_err, 0.0, vmax_err, r"$\|\Delta\boldsymbol{\sigma}_{\mathrm{res}}\|_{\mathrm{vM}}$ (MPa)")

    add_subcaption(fig, ax1, r"(a) Arm A ($\bar{t}=0$)", y_offset_pt=-32.0)
    add_subcaption(fig, ax2, r"(b) Arm B ($\bar{t}=0$)", y_offset_pt=-32.0)
    add_subcaption(fig, ax3, "(c) Residual error", y_offset_pt=-32.0)

    export_fig(fig, "Fig3")


# ==============================================================================
# Fig 4: Perforated Plate Hysteresis, 3-Mesh Convergence & Iteration Scaling
# ==============================================================================
def build_fig4(exp_data: dict):
    meshes = exp_data["study2_perforated_plate"]["meshes"]
    m3 = meshes[-1]["arms"]

    fig = plt.figure(figsize=(PAGE_W, 6.25))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 1.0], hspace=0.56, wspace=0.36,
                          left=0.10, right=0.96, top=0.97, bottom=0.11)
    ax_a = fig.add_subplot(gs[0, :])
    ax_b = fig.add_subplot(gs[1, 0])
    ax_c = fig.add_subplot(gs[1, 1])

    t_A = [0.0] + [f["t_bar_MPa"] for f in m3["A"]["frame_trajectory"]]
    u_A = [0.0] + [f["u_y_crown_mm"] * 1000.0 for f in m3["A"]["frame_trajectory"]]
    t_B = [0.0] + [f["t_bar_MPa"] for f in m3["B"]["frame_trajectory"]]
    u_B = [0.0] + [f["u_y_crown_mm"] * 1000.0 for f in m3["B"]["frame_trajectory"]]

    ax_a.plot(u_A, t_A, color=TEAL, ls="-", marker="o", lw=1.8, ms=5.0, label="Arm A: host state (16 iter)")
    ax_a.plot(u_B, t_B, color=RED, ls="--", marker="s", lw=1.8, ms=5.0, label="Arm B: private cache (11 iter, 0/320 FD fail)")
    style_coord_ax(ax_a, x_num=True, y_num=True)
    ax_a.set_xlabel(r"Hole-crown displacement $u_y(0, R)$ ($\mu$m)")
    ax_a.set_ylabel(r"Traction $\bar{t}$ (MPa)")
    ax_a.set_xlim(-1.0, 44.0)
    ax_a.set_ylim(-14.0, 188.0)

    ax_a.annotate(
        r"100 MPa retry: $+0.731\ \mu\mathrm{m}$" + "\n" + r"$\|\mathcal{C}_{\mathrm{RB}}\|_{\mathrm{rel}} = 6.92\times 10^{-2}$",
        xy=(u_B[2], 100.0), xytext=(15.5, 92.0),
        fontsize=BASE_PT, color=RED, bbox=dict(boxstyle="round,pad=0.16", fc="white", ec=RED, lw=0.75, alpha=0.95),
        arrowprops=dict(arrowstyle="-|>", color=RED, lw=0.95, shrinkA=2.5, shrinkB=2.5), zorder=6
    )
    ax_a.annotate(
        r"Unloaded ($\bar{t}=0$): $+8.97\%$ offset ($28.03$ MPa lock-in)",
        xy=(u_B[5], 0.0), xytext=(8.5, 16.0),
        fontsize=BASE_PT, color=INK, bbox=dict(boxstyle="round,pad=0.16", fc="white", ec=NAVY, lw=0.75, alpha=0.95),
        arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=0.95, shrinkA=2.5, shrinkB=2.5), zorder=6
    )
    ax_a.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=GRID, fontsize=BASE_PT)
    add_subcaption(fig, ax_a, "(a) Perforated-plate load–unload hysteresis on fine mesh M3 (2,178 DOFs)", y_offset_pt=-31.0)

    xm = np.arange(3)
    lbls_m = ["M1", "M2", "M3"]
    max_dvm = [m["arms"]["B"]["unloaded_max_residual_stress_err_MPa"] for m in meshes]
    near_l2 = [m["arms"]["B"]["unloaded_near_hole_L2_stress_err_MPa"] for m in meshes]
    glob_l2 = [m["arms"]["B"]["unloaded_L2_residual_stress_err_MPa"] for m in meshes]

    ax_b.semilogy(xm, max_dvm, color=RED, marker="s", lw=1.6, ms=5.0, label="Peak vM")
    ax_b.semilogy(xm, near_l2, color=GOLD, ls="--", marker="^", lw=1.5, ms=5.0, label=r"Near $r\leq 2R$")
    ax_b.semilogy(xm, glob_l2, color=NAVY, ls="-.", marker="o", lw=1.5, ms=4.8, label=r"Plate $L_2$")
    style_coord_ax(ax_b, x_num=False, y_num=True)
    ax_b.set_yticks([1e0, 1e1, 1e2])
    ax_b.yaxis.set_minor_locator(NullLocator())
    ax_b.set_xticks(xm, lbls_m)
    ax_b.set_ylim(0.4, 120.0)
    ax_b.set_xlabel("Mesh level")
    ax_b.set_ylabel("Unloaded error (MPa)")
    ax_b.legend(loc="center right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=BASE_PT)
    add_subcaption(fig, ax_b, r"(b) Mesh convergence ($\bar{t}=0$)", y_offset_pt=-32.0)

    it_A = [m["arms"]["A"]["total_iters"] for m in meshes]
    it_B = [m["arms"]["B"]["total_iters"] for m in meshes]
    it_C = [m["arms"]["C"]["total_iters"] for m in meshes]
    it_D = [m["arms"]["D"]["total_iters"] for m in meshes]
    ax_c.plot(xm, it_C, color=BLUE, ls="-.", marker="^", lw=1.6, ms=5.0, label="Arm C")
    ax_c.plot(xm, it_D, color=GOLD, ls=":", marker="D", lw=1.5, ms=4.8, label="Arm D")
    ax_c.plot(xm, it_A, color=TEAL, ls="-", marker="o", lw=1.7, ms=4.8, label="Arm A")
    ax_c.plot(xm, it_B, color=RED, ls="--", marker="s", lw=1.6, ms=4.8, label="Arm B")
    style_coord_ax(ax_c, x_num=False, y_num=True)
    ax_c.set_xticks(xm, lbls_m)
    ax_c.set_yticks([0, 50, 100, 150, 200])
    ax_c.set_ylim(0, 208)
    ax_c.set_xlabel("Mesh level")
    ax_c.set_ylabel("Equilibrium iterations")
    ax_c.annotate("147 it (9.2x)", xy=(2, it_C[2]), xytext=(1.08, 102),
                  fontsize=BASE_PT, fontweight="bold", color=BLUE, bbox=WHITE_BBOX,
                  arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=0.95, shrinkA=2.5, shrinkB=2.5), zorder=6)
    ax_c.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=GRID, fontsize=BASE_PT, ncol=2)
    add_subcaption(fig, ax_c, "(c) Iteration scaling", y_offset_pt=-32.0)

    export_fig(fig, "Fig4")


# ==============================================================================
# Fig 5: Multiphase Poromechanics Branchwise Jacobian & Active-Set Verification
# ==============================================================================
def build_fig5():
    wp09 = read_csv_rows(EVIDENCE / "wp09_six_block_fd_results_run1.csv")
    i1 = read_csv_rows(EVIDENCE / "wp10_i1_fd_results_run1.csv")
    i3 = read_csv_rows(EVIDENCE / "wp10_i3_fd_results_run1.csv")
    kpp_raw = read_csv_rows(EVIDENCE / "wp10_i4_kpp_raw_fd_run1.csv")
    kpp_phys = read_csv_rows(EVIDENCE / "wp10_i4_kpp_physical_fd_run1.csv")
    classes = read_csv_rows(EVIDENCE / "wp10_i5b_final_classification.csv")

    def worst_by_h(rows, block):
        grp = defaultdict(list)
        for r in rows:
            if r["block_id"] == block and r["state_id"] in {"I0", "I1", "I2"}:
                if max(float(r["norm_fd"]), float(r["norm_kv"])) > 1e-16:
                    grp[float(r["h"])].append(max(float(r["relative_error_l2"]), 1e-16))
        hs = np.array(sorted(grp))
        return hs, np.array([max(grp[h]) for h in hs])

    def med_band_by_h(rows):
        grp = defaultdict(list)
        for r in rows:
            grp[float(r["h"])].append(max(float(r["relative_error_l2"]), 1e-17))
        hs = np.array(sorted(grp))
        return (
            hs,
            np.array([np.median(grp[h]) for h in hs]),
            np.array([min(grp[h]) for h in hs]),
            np.array([max(grp[h]) for h in hs]),
        )

    fig = plt.figure(figsize=(PAGE_W, 6.95))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 1.0], hspace=0.66, wspace=0.36,
                          left=0.11, right=0.96, top=0.97, bottom=0.145)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, :])

    h0, w_kpu_0 = worst_by_h(wp09, "KPU")
    h1, w_kpu_1 = worst_by_h(i1, "KPU")
    h2, w_kss_0 = worst_by_h(wp09, "KSS")
    h3, w_kss_1 = worst_by_h(i3, "KSS")
    ax_a.loglog(h0, w_kpu_0, color=RED, ls="--", marker="s", ms=4.2, label=r"Base $K_{pu}$")
    ax_a.loglog(h2, w_kss_0, color=GOLD, ls=":", marker="^", ms=4.4, label=r"Base $K_{ss}$")
    ax_a.loglog(h1, w_kpu_1, color=TEAL, ls="-", marker="o", ms=4.2, label=r"Exact $K_{pu}$")
    ax_a.loglog(h3, w_kss_1, color=BLUE, ls="-.", marker="D", ms=4.0, label=r"Exact $K_{ss}$")
    ax_a.axhline(1e-5, color=MUTED, ls="--", lw=0.9)
    style_coord_ax(ax_a, x_num=True, y_num=True)
    ax_a.set_xticks([1e-7, 1e-5, 1e-3])
    ax_a.set_yticks([1e-15, 1e-10, 1e-5, 1e0])
    ax_a.xaxis.set_minor_locator(NullLocator())
    ax_a.yaxis.set_minor_locator(NullLocator())
    ax_a.set_ylim(1e-16, 25.0)
    ax_a.set_xlabel(r"Perturbation $h$")
    ax_a.set_ylabel(r"Worst rel. $L_2$ error")
    ax_a.legend(loc="lower left", frameon=True, facecolor="white", edgecolor=GRID, fontsize=BASE_PT, ncol=2)
    add_subcaption(fig, ax_a, "(a) Coupling-block completion", y_offset_pt=-33.0)

    hr, mr, lr, ur = med_band_by_h(kpp_raw)
    hp, mp, lp, up = med_band_by_h(kpp_phys)
    ax_b.fill_between(hr, lr, ur, color=RED, alpha=0.14, lw=0)
    ax_b.loglog(hr, mr, color=RED, ls="--", marker="s", ms=4.2, label=r"Returned $K_{pp}$")
    ax_b.fill_between(hp, lp, up, color=TEAL, alpha=0.14, lw=0)
    ax_b.loglog(hp, mp, color=TEAL, ls="-", marker="o", ms=4.2, label=r"Physical $K_{pp}$")
    ax_b.axhline(1e-5, color=MUTED, ls="--", lw=0.9, label="Gate")
    style_coord_ax(ax_b, x_num=True, y_num=True)
    ax_b.set_xticks([1e-7, 1e-5, 1e-3])
    ax_b.set_yticks([1e-15, 1e-11, 1e-7, 1e-3])
    ax_b.xaxis.set_minor_locator(NullLocator())
    ax_b.yaxis.set_minor_locator(NullLocator())
    ax_b.set_ylim(1e-16, 1e-1)
    ax_b.set_xlabel(r"Perturbation $h$")
    ax_b.set_ylabel(r"Median rel. $L_2$ error")
    ax_b.legend(loc="center right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=BASE_PT)
    add_subcaption(fig, ax_b, r"(b) $\mathbf{J}_{\mathrm{phys}}$ vs. $\mathbf{J}_{\mathrm{ret}}$", y_offset_pt=-33.0)

    dirs = [f"Clipped series {r['direction_id']}" for r in classes]
    xc = np.arange(len(dirs))
    bw = 0.22
    b64 = [float(r["i5_original_best_relative_l2"]) for r in classes]
    b128 = [float(r["high_precision_best_relative_l2"]) for r in classes]
    ora = [float(r["analytic_oracle_relative_l2"]) for r in classes]
    ax_c.bar(xc - bw, b64, width=bw, color=RED, label="binary64 FD", zorder=3)
    ax_c.bar(xc, b128, width=bw, color=BLUE, label="binary128 FD", zorder=3)
    ax_c.bar(xc + bw, ora, width=bw, color=TEAL, label="Active-set oracle", zorder=3)
    ax_c.axhline(1e-5, color=MUTED, ls="--", lw=0.9, label=r"Gate ($10^{-5}$)")
    ax_c.set_yscale("log")
    style_coord_ax(ax_c, x_num=False, y_num=True, grid_axis="y")
    ax_c.set_yticks([1e-16, 1e-12, 1e-8, 1e-4, 1e0])
    ax_c.yaxis.set_minor_locator(NullLocator())
    ax_c.set_xticks(xc, dirs)
    ax_c.set_ylim(1e-18, 50.0)
    ax_c.set_ylabel(r"Best rel. $L_2$ error")
    ax_c.legend(loc="upper right", ncol=2, frameon=True, facecolor="white", edgecolor=GRID, fontsize=BASE_PT)
    add_subcaption(fig, ax_c, "(c) Active-set disambiguation of binary64 cancellation on clipped branches", y_offset_pt=-24.0)
    fig.text(0.5, 0.016, "\u00a0", ha="center", va="bottom", fontsize=4.0, color="white")

    export_fig(fig, "Fig5")


# ==============================================================================
# Fig 6: Coupled u-pw-Sn Multi-Element Quadratic Newton Recovery & Patch Closure
# ==============================================================================
def build_fig6(exp_data: dict):
    poro = exp_data["study3_poromechanics"]["meshes"]
    p3 = poro[-1]["newton_comparison"]
    patch_rows = read_csv_rows(EVIDENCE / "wp10_i6_patch_results_run1.csv")

    fig = plt.figure(figsize=(PAGE_W, 6.95))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 1.0], hspace=0.64, wspace=0.36,
                          left=0.11, right=0.96, top=0.97, bottom=0.145)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, :])

    r_jphys = p3["J_phys"]["residual_history"]
    r_qn = p3["quasi_newton_075"]["residual_history"]
    r_guard = p3["unscaled_guard_1e12"]["residual_history"][:26]
    ax_a.semilogy(range(len(r_jphys)), r_jphys, color=TEAL, ls="-", marker="o", lw=1.7, ms=4.8,
                  label=r"$\mathbf{J}_{\mathrm{phys}}$ ($q=1.97$)")
    ax_a.semilogy(range(len(r_qn)), r_qn, color=GOLD, ls="--", marker="^", lw=1.5, ms=4.5,
                  label="Quasi-Newton")
    ax_a.semilogy(range(len(r_guard)), r_guard, color=RED, ls="-.", marker="s", lw=1.45, ms=3.8, markevery=4,
                  label=r"$+10^{-12}\mathbf{I}_{16}$ (149 it)")
    ax_a.axhline(1e-12, color=MUTED, ls=":", lw=0.9)
    style_coord_ax(ax_a, x_num=True, y_num=True)
    ax_a.set_yticks([1e-14, 1e-10, 1e-6, 1e-2, 1e2])
    ax_a.yaxis.set_minor_locator(NullLocator())
    ax_a.set_xlim(0, 25)
    ax_a.set_ylim(1e-15, 2e3)
    ax_a.set_xlabel("Iteration $k$")
    ax_a.set_ylabel("Scaled residual")
    ax_a.legend(loc="upper right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=BASE_PT)
    add_subcaption(fig, ax_a, "(a) Convergence on P3 (612 DOFs)", y_offset_pt=-32.0)

    xp = np.arange(3)
    p_lbls = ["P1", "P2", "P3"]
    it_jp = [m["newton_comparison"]["J_phys"]["iters"] for m in poro]
    it_qn = [m["newton_comparison"]["quasi_newton_075"]["iters"] for m in poro]
    it_gd = [m["newton_comparison"]["unscaled_guard_1e12"]["iters"] for m in poro]

    ax_b.plot(xp, it_gd, color=RED, ls="-.", marker="s", lw=1.6, ms=5.0, label=r"$+10^{-12}\mathbf{I}_{16}$")
    ax_b.plot(xp, it_qn, color=GOLD, ls="--", marker="^", lw=1.5, ms=5.0, label="Quasi-Newton")
    ax_b.plot(xp, it_jp, color=TEAL, ls="-", marker="o", lw=1.7, ms=5.0, label=r"$\mathbf{J}_{\mathrm{phys}}$ (5 it)")
    style_coord_ax(ax_b, x_num=False, y_num=True)
    ax_b.set_xticks(xp, p_lbls)
    ax_b.set_yticks([0, 50, 100, 150])
    ax_b.set_ylim(0, 198)
    ax_b.set_xlabel("Mesh level")
    ax_b.set_ylabel("Iterations to $10^{-12}$")
    ax_b.annotate("149 it", xy=(2, 149), xytext=(1.18, 102),
                  fontsize=BASE_PT, color=RED, fontweight="bold", bbox=WHITE_BBOX,
                  arrowprops=dict(arrowstyle="-|>", color=RED, lw=0.95, shrinkA=2.5, shrinkB=2.5), zorder=6)
    ax_b.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=GRID, fontsize=BASE_PT)
    add_subcaption(fig, ax_b, "(b) Mesh-scaling of iterations", y_offset_pt=-32.0)

    mode_map = {
        "TX": "TX", "TY": "TY", "ROT": "RO", "EXX": "Ex", "EYY": "Ey", "GXY": "Gx",
        "P_UNIFORM": "P0", "P_AFFINE_X": "Px", "P_AFFINE_Y": "Py",
        "S_UNIFORM": "S0", "S_AFFINE_X": "Sx", "S_AFFINE_Y": "Sy", "MIXED_AFFINE": "Mx",
    }
    m_names = [mode_map.get(r["mode_id"], r["mode_id"]) for r in patch_rows] + ["C1", "C2", "C3"]
    m_vals = [max(float(r["interior_scaled_error"]), float(r["balance_scaled_error"]), 1e-17) for r in patch_rows]
    comm_vals = [m["cutback_rollback_study"]["rollback_commutator_rel"] for m in poro]
    fd_leak_vals = [m["cutback_rollback_study"]["leak_local_fd_rel_err"] for m in poro]

    x_all = np.arange(len(m_names))
    ax_c.bar(x_all[:13], m_vals, width=0.56, color=TEAL, label="13/13 patch modes", zorder=3)
    ax_c.bar(x_all[13:] - 0.16, fd_leak_vals, width=0.30, color=BLUE, label="Contaminated FD", zorder=3)
    ax_c.bar(x_all[13:] + 0.16, comm_vals, width=0.30, color=RED, label=r"Commutator $\|\mathcal{C}_{\mathrm{RB}}\|$", zorder=3)
    ax_c.axhline(1e-8, color=MUTED, ls="--", lw=0.9)
    ax_c.axvline(12.5, ymax=0.76, color=SPINE_COL, ls=":", lw=0.85)
    ax_c.set_yscale("log")
    style_coord_ax(ax_c, x_num=False, y_num=True, grid_axis="y")
    ax_c.set_yticks([1e-16, 1e-12, 1e-8, 1e-4, 1e0])
    ax_c.yaxis.set_minor_locator(NullLocator())
    ax_c.set_xticks(x_all, m_names)
    ax_c.set_ylim(1e-18, 2e3)
    ax_c.set_ylabel("Discrepancy")
    ax_c.legend(loc="upper left", ncol=3, frameon=True, facecolor="white", edgecolor=GRID, fontsize=BASE_PT)
    add_subcaption(fig, ax_c, "(c) Patch closure (13/13) and cutback commutator detection (C1–C3)", y_offset_pt=-24.0)
    fig.text(0.5, 0.016, "\u00a0", ha="center", va="bottom", fontsize=4.0, color="white")

    export_fig(fig, "Fig6")


# ==============================================================================
# Fig 7: Four-Stage Automated CI Regression Pipeline
# ==============================================================================
def build_fig7():
    fig = plt.figure(figsize=(PAGE_W, 3.45))
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    stages = [
        ("Stage 1: Pre-commit", "Ownership Scan",
         [r"Classes $C_n, T_k, A_k, D_k$", "Flag SAVE caches", "Check RC1–RC6"], "#EDF2F7", NAVY),
        ("Stage 2: Commit", "Branch Jacobian",
         [r"Restore $\mathbf{h}_n$ per probe", r"Split $\mathbf{J}_{\mathrm{phys}}, \mathbf{J}_{\mathrm{num}}$", "Clipped-branch oracle"], "#E6F2F0", TEAL),
        ("Stage 3: Cutback", "Commutator Gate",
         ["Force step cutback", r"Assert $\|\mathcal{C}_{\mathrm{RB}}\| \leq \tau_{\mathrm{RB}}$", "Audit unloaded $F=0$"], "#FDF3E1", GOLD),
        ("Stage 4: Release", "Mesh Scaling",
         [r"Verify $q \approx 2.0$ vs. $h_e$", "Check stress lock-in", "Archive ledger"], "#FCECE9", RED),
    ]

    w, h, y = 0.224, 0.54, 0.25
    xs = [0.008, 0.262, 0.516, 0.768]
    for i, (x, (badge, title, lines, face, edge)) in enumerate(zip(xs, stages)):
        ax.add_patch(FancyBboxPatch((x + 0.010, y + h + 0.045), w - 0.020, 0.115,
                                    boxstyle="round,pad=0.0,rounding_size=0.02",
                                    facecolor="white", edgecolor=edge, linewidth=0.95, zorder=3))
        ax.text(x + 0.5 * w, y + h + 0.102, badge, ha="center", va="center",
                fontsize=BASE_PT, fontweight="bold", color=edge, zorder=4)
        draw_box(ax, x, y, w, h, title, lines, face, edge, title_pt=HEAD_PT, body_pt=BASE_PT)
        if i < 3:
            draw_arrow(ax, (x + w, y + 0.5 * h), (xs[i + 1], y + 0.5 * h), NAVY, lw=1.3)

    ax.add_patch(FancyBboxPatch((0.015, 0.03), 0.97, 0.15,
                                boxstyle="round,pad=0.0,rounding_size=0.015",
                                facecolor=PALE, edgecolor=SPINE_COL, linewidth=0.75, zorder=2))
    ax.text(0.50, 0.105,
            "Stage 2 catches tangent & diagonal-guard defects (Arm C); Stage 3 catches silent rollback state leaks (Arm B).",
            ha="center", va="center", fontsize=BASE_PT, color=INK, zorder=4)

    export_fig(fig, "Fig7")


def verify_all_figures():
    summary = []
    for i in range(1, 8):
        fp = FIG_DIR / f"Fig{i}.pdf"
        doc = fitz.open(fp)
        page = doc[0]
        w_mm = page.rect.width * 25.4 / 72.0
        h_mm = page.rect.height * 25.4 / 72.0
        rasters = len(page.get_images(full=True))
        fonts = sorted(set((f[3] or "") for f in page.get_fonts()))
        type3 = sum(1 for f in page.get_fonts() if (f[2] or "") == "Type3")
        min_pt = 999.0
        for blk in page.get_text("dict").get("blocks", []):
            for ln in blk.get("lines", []):
                for sp in ln.get("spans", []):
                    if sp.get("text", "").strip():
                        min_pt = min(min_pt, float(sp["size"]))
        ok = (rasters == 0 and type3 == 0 and min_pt >= 7.0 and w_mm <= 190.0
              and all(any(k in fn for k in ("TimesNewRoman", "Times", "STIX")) for fn in fonts))
        summary.append({
            "file": fp.name, "ok": ok, "w_mm": round(w_mm, 2), "h_mm": round(h_mm, 2),
            "min_pt": round(min_pt, 2), "rasters": rasters, "type3": type3, "fonts": fonts,
        })
        assert ok, f"Figure gate failed on {fp.name}: {summary[-1]}"
    print(json.dumps({"figures_audited": len(summary), "all_ok": True, "details": summary}, indent=2))


def main():
    exp_data = json.loads((EXP_DIR / "cas_experiments_summary.json").read_text(encoding="utf-8"))
    build_fig1()
    build_fig2(exp_data)
    build_fig3()
    build_fig4(exp_data)
    build_fig5()
    build_fig6(exp_data)
    build_fig7()
    verify_all_figures()


if __name__ == "__main__":
    main()
