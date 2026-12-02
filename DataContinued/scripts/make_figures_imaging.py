#!/usr/bin/env python3
"""Render the illustration figures of the imaging slides (DICOM, NIfTI, 3D data).

The diagrams are drawn, and the images come from the two public datasets the
notebook uses, so the students see on the slides the very volumes they open in
the exercises: the Lausanne angiography sub-013 (NIfTI, with its aneurysm mask)
and the chest CT LIDC-IDRI-0001 (DICOM). Run scripts/get_imaging_data.py first.

Usage: make_figures_imaging.py [outdir]   (default: ../imaging/img from this script)
"""

from __future__ import annotations

import sys
from pathlib import Path

import nibabel as nib
import numpy as np
import pydicom
from slidefig import (
    AMBER,
    BLUE,
    GREEN,
    GREY,
    INK,
    MONO,
    PURPLE,
    RED,
    WIDE,
    arrow,
    blank,
    box,
    plt,
    save,
)

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "imaging" / "data"
ANGIO = DATA / "sub-013_angio.nii.gz"
MASK = DATA / "sub-013_aneurysm_mask.nii.gz"
SERIES = DATA / "LIDC-IDRI-0001"


def _angio():
    img = nib.load(ANGIO)
    return img, np.asarray(img.dataobj, dtype=np.float32)


def _ct():
    """The CT series as Hounsfield units, slices sorted by their position."""
    slices = [pydicom.dcmread(f) for f in SERIES.glob("*.dcm")]
    slices.sort(key=lambda d: float(d.ImagePositionPatient[2]))
    hu = np.stack(
        [
            d.pixel_array * float(d.RescaleSlope) + float(d.RescaleIntercept)
            for d in slices
        ]
    )
    return slices, hu


def _show(ax, plane, title, aspect=1.0, cmap="gray", vmin=None, vmax=None):
    ax.imshow(plane.T, origin="lower", cmap=cmap, aspect=aspect, vmin=vmin, vmax=vmax)
    ax.set_title(title)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


# ============================================================ 1. a 3D image
def fig_three_planes(out: Path) -> None:
    img, vol = _angio()
    i, j, k = (s // 2 for s in vol.shape)
    dx, dy, dz = img.header.get_zooms()
    vmax = np.percentile(vol, 99.5)
    fig, axes = plt.subplots(
        1, 3, figsize=WIDE, gridspec_kw={"width_ratios": [350, 350, 448]}
    )
    _show(axes[0], vol[:, :, k], f"axial: vol[:, :, {k}]", dy / dx, vmax=vmax)
    _show(axes[1], vol[:, j, :], f"coronal: vol[:, {j}, :]", dz / dx, vmax=vmax)
    _show(axes[2], vol[i, :, :], f"sagittal: vol[{i}, :, :]", dz / dy, vmax=vmax)
    for ax in axes:
        ax.title.set_family(MONO)
    fig.suptitle(
        f"one volume, shape {vol.shape}, voxel {dx:.2f} x {dy:.2f} x {dz:.2f} mm:"
        " three ways to cut it",
        fontsize=13,
    )
    save(fig, out, "three_planes")


# ================================================================ 2. DICOM
def fig_dicom_hierarchy(out: Path) -> None:
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax)
    levels = [
        ("Patient", "a person\n\nPatientID\nPatientName\nPatientBirthDate\nPatientSex", BLUE),
        ("Study", "one visit, one exam\n\nStudyInstanceUID\nStudyDate\nAccessionNumber", PURPLE),
        ("Series", "one acquisition\n\nSeriesInstanceUID\nModality\nSeriesDescription", GREEN),
        ("Instance", "one file = one slice\n\nSOPInstanceUID\nImagePositionPatient\nPixelData", AMBER),
    ]  # fmt: skip
    for n, (name, tags, colour) in enumerate(levels):
        x = 0.13 + n * 0.245
        box(ax, (x, 0.72), 0.19, 0.14, name, ec=colour, fs=15, lw=2.4)
        ax.text(x, 0.58, tags, ha="center", va="top", fontsize=11, family=MONO)
        if n < 3:
            arrow(ax, (x + 0.098, 0.72), (x + 0.147, 0.72), color=GREY, lw=2)
            ax.text(x + 0.1225, 0.81, "1 → n", ha="center", fontsize=10, color=GREY)
    ax.text(
        0.5,
        0.12,
        "a CT exam = 1 patient, 1 study, a few series, and one .dcm file per slice"
        " (often hundreds)",
        ha="center",
        fontsize=12.5,
        color=INK,
    )
    save(fig, out, "dicom_hierarchy")


def fig_dicom_vs_nifti(out: Path) -> None:
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax)
    ax.text(
        0.25, 0.94, "DICOM: a folder of files", ha="center", fontsize=15, color=BLUE
    )
    ax.text(0.75, 0.94, "NIfTI: one file", ha="center", fontsize=15, color=GREEN)
    for n in range(6):
        x, y = 0.08 + n * 0.022, 0.62 - n * 0.06
        ax.add_patch(
            plt.Rectangle((x, y), 0.2, 0.22, fc="white", ec=BLUE, lw=1.5, zorder=n)
        )
        ax.add_patch(
            plt.Rectangle(
                (x, y + 0.13), 0.2, 0.09, fc="#eaf1f8", ec=BLUE, lw=1.2, zorder=n
            )
        )
        ax.text(x + 0.1, y + 0.175, "header: ~100 tags", ha="center", va="center",
                fontsize=9, family=MONO, zorder=n)  # fmt: skip
        ax.text(x + 0.1, y + 0.06, "pixels: 1 slice", ha="center", va="center",
                fontsize=9, family=MONO, zorder=n)  # fmt: skip
    ax.text(0.25, 0.1, "00000001.dcm ... 00000133.dcm", ha="center", fontsize=11,
            family=MONO)  # fmt: skip
    ax.add_patch(plt.Rectangle((0.6, 0.2), 0.3, 0.6, fc="white", ec=GREEN, lw=2))
    ax.add_patch(plt.Rectangle((0.6, 0.62), 0.3, 0.18, fc="#e6f6e8", ec=GREEN, lw=1.5))
    ax.text(0.75, 0.71, "header (348 bytes)\nshape, voxel size, affine", ha="center",
            va="center", fontsize=10.5, family=MONO)  # fmt: skip
    ax.text(0.75, 0.41, "pixels: the whole\n3D array", ha="center", va="center",
            fontsize=11, family=MONO)  # fmt: skip
    ax.text(0.75, 0.1, "sub-013_angio.nii.gz", ha="center", fontsize=11, family=MONO)
    ax.text(0.5, 0.5, "dcm2niix\n→", ha="center", va="center", fontsize=14, color=INK)
    save(fig, out, "dicom_vs_nifti")


def fig_slice_order(out: Path) -> None:
    files = sorted(SERIES.glob("*.dcm"))
    z = [
        float(pydicom.dcmread(f, stop_before_pixels=True).ImagePositionPatient[2])
        for f in files
    ]
    fig, axes = plt.subplots(1, 2, figsize=WIDE)
    axes[0].plot(range(1, len(z) + 1), z, "o", ms=3.5, color=RED)
    axes[0].set_xlabel("file name: 00000001.dcm, 00000002.dcm, ...")
    axes[0].set_ylabel("ImagePositionPatient z (mm)")
    axes[0].set_title("sorted by file name: shuffled", color=RED)
    axes[1].plot(range(1, len(z) + 1), sorted(z), "o", ms=3.5, color=GREEN)
    axes[1].set_xlabel("slice, sorted by position")
    axes[1].set_title("sorted by ImagePositionPatient: a volume", color=GREEN)
    save(fig, out, "slice_order")


# =============================================================== 3. NIfTI
def fig_affine(out: Path) -> None:
    img = nib.load(ANGIO)
    a = img.affine
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax)
    ax.text(0.12, 0.55, "voxel\n(i, j, k)", ha="center", va="center", fontsize=16,
            color=BLUE)  # fmt: skip
    rows = "\n".join(
        "[" + "  ".join(f"{v:8.2f}" for v in a[r]) + " ]" for r in range(4)
    )
    ax.text(0.47, 0.55, rows, ha="center", va="center", fontsize=13, family=MONO)
    ax.text(0.47, 0.85, "affine (4 x 4), stored in the header", ha="center",
            fontsize=12, color=GREY)  # fmt: skip
    ax.text(0.84, 0.55, "patient\n(x, y, z) in mm", ha="center", va="center",
            fontsize=16, color=GREEN)  # fmt: skip
    arrow(ax, (0.19, 0.55), (0.24, 0.55), color=INK, lw=2.2)
    arrow(ax, (0.71, 0.55), (0.76, 0.55), color=INK, lw=2.2)
    centre = np.array(img.shape) // 2
    xyz = nib.affines.apply_affine(a, centre)
    ax.text(
        0.5,
        0.14,
        f"diagonal = voxel size (mm), last column = position of voxel (0, 0, 0)\n"
        f"example: voxel {tuple(int(v) for v in centre)} → "
        f"({xyz[0]:.1f}, {xyz[1]:.1f}, {xyz[2]:.1f}) mm",
        ha="center",
        fontsize=12,
        family=MONO,
    )
    save(fig, out, "affine")


# ======================================================= 4. intensities
def fig_windowing(out: Path) -> None:
    _, hu = _ct()
    plane = hu[len(hu) // 2]
    windows = [
        ("no window", float(plane.min()), float(plane.max())),
        ("lung: L -600, W 1600", -1400.0, 200.0),
        ("soft tissue: L 40, W 400", -160.0, 240.0),
        ("bone: L 400, W 1800", -500.0, 1300.0),
    ]
    fig, axes = plt.subplots(1, 4, figsize=WIDE)
    for ax, (name, lo, hi) in zip(axes, windows, strict=True):
        ax.imshow(plane, cmap="gray", vmin=lo, vmax=hi)
        ax.set_title(name, fontsize=11)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xlabel(f"[{lo:.0f}, {hi:.0f}] HU", family=MONO, fontsize=10)
    fig.suptitle(
        "the same CT slice (Hounsfield units): the window decides what you see",
        fontsize=13,
    )
    save(fig, out, "windowing")


def fig_mip(out: Path) -> None:
    img, vol = _angio()
    dx, dy, dz = img.header.get_zooms()
    front, side = vol.max(axis=1), vol.max(axis=0)
    # a projection is bright everywhere: start the grey scale at its median
    lo, hi = np.percentile(front, 50), np.percentile(front, 99.7)
    fig, axes = plt.subplots(
        1, 3, figsize=WIDE, gridspec_kw={"width_ratios": [350, 350, 448]}
    )
    plane = vol[:, :, vol.shape[2] // 2]
    _show(axes[0], plane, "one axial slice", dy / dx, vmax=np.percentile(vol, 99.8))
    _show(axes[1], front, "MIP, front: vol.max(axis=1)", dz / dx, vmin=lo, vmax=hi)
    _show(axes[2], side, "MIP, side: vol.max(axis=0)", dz / dy, vmin=lo, vmax=hi)
    fig.suptitle(
        "maximum intensity projection: keep the brightest voxel along each ray",
        fontsize=13,
    )
    save(fig, out, "mip")


def fig_overlay(out: Path) -> None:
    _img, vol = _angio()
    mask = np.asarray(nib.load(MASK).dataobj) > 0
    ci, cj, ck = np.argwhere(mask).mean(axis=0).round().astype(int)
    vmax = np.percentile(vol, 99.8)
    half = 45
    fig, axes = plt.subplots(1, 2, figsize=WIDE)
    for ax, zoom in zip(axes, (False, True), strict=True):
        plane, m = vol[:, :, ck], mask[:, :, ck]
        if zoom:
            sl = (slice(ci - half, ci + half), slice(cj - half, cj + half))
            plane, m = plane[sl], m[sl]
        _show(
            ax,
            plane,
            "zoom on the mask" if zoom else "axial slice through the aneurysm",
            vmax=vmax,
        )
        ax.contour(m.T, levels=[0.5], colors=RED, linewidths=2)
    fig.suptitle(
        "the segmentation is a second volume, same shape, 1 inside the aneurysm",
        fontsize=13,
    )
    save(fig, out, "overlay")


FIGURES = [
    fig_three_planes,
    fig_dicom_hierarchy,
    fig_dicom_vs_nifti,
    fig_slice_order,
    fig_affine,
    fig_windowing,
    fig_mip,
    fig_overlay,
]


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "imaging" / "img"
    out.mkdir(parents=True, exist_ok=True)
    for fn in FIGURES:
        fn(out)
        print(out / f"{fn.__name__.removeprefix('fig_')}.png")


if __name__ == "__main__":
    main()
