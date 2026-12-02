#!/usr/bin/env python3
"""Download the two public imaging datasets used by the imaging session.

1. A NIfTI volume and its segmentation: subject sub-013 of the Lausanne TOF-MRA
   aneurysm cohort (OpenNeuro ds003949, CC0). A brain angiography of
   350 x 448 x 144 voxels, and a mask of the same size around the aneurysm.
2. A DICOM series: the chest CT of patient LIDC-IDRI-0001 (The Cancer Imaging
   Archive, LIDC-IDRI collection, CC BY 3.0), 133 slices, one file per slice.

About 63 MB in all. Files that are already there are not downloaded again.
The notebook's first code cell does the same thing, for the students.

Usage: get_imaging_data.py [outdir]   (default: ../imaging/data from this script)
"""

from __future__ import annotations

import sys
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OPENNEURO = "https://s3.amazonaws.com/openneuro.org/ds003949"
TCIA = "https://services.cancerimagingarchive.net/nbia-api/services/v1/getImage"
LIDC_SERIES = "1.3.6.1.4.1.14519.5.2.1.6279.6001.179049373636438705059720603192"

FILES = {
    "sub-013_angio.nii.gz": f"{OPENNEURO}/sub-013/ses-20101220/anat/"
    "sub-013_ses-20101220_angio.nii.gz",
    "sub-013_aneurysm_mask.nii.gz": f"{OPENNEURO}/derivatives/manual_masks/sub-013/"
    "ses-20101220/anat/sub-013_ses-20101220_desc-Lesion_1_mask.nii.gz",
    "LIDC-IDRI-0001.zip": f"{TCIA}?SeriesInstanceUID={LIDC_SERIES}",
}


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "imaging" / "data"
    out.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        path = out / name
        if not path.exists():
            print(f"downloading {name}")
            urllib.request.urlretrieve(url, path)
    series = out / "LIDC-IDRI-0001"
    if not series.exists():
        with zipfile.ZipFile(out / "LIDC-IDRI-0001.zip") as z:
            z.extractall(series)
    print(f"{out}: {sorted(p.name for p in out.iterdir())}")


if __name__ == "__main__":
    main()
