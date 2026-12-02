---
title: |
  3D medical images\
  DICOM and NIfTI
subtitle: "Digital Health, Mastère Spécialisé · 2026"
author: "Paul Dubois"
date: "Lecture and exercises"
---

# 1. What is a 3D image?

## A volume is a 3D array

![](img/three_planes.png)

::: notes
A CT or an MRI is a stack of 2D images, and in Python it becomes one numpy array with
three axes. Each cell is a voxel (a volume pixel), with one intensity.
This one is the brain angiography we open in the exercises: 350 x 448 x 144 voxels.
Three ways to cut it, three names doctors use every day: axial (seen from the feet),
coronal (seen from the front), sagittal (seen from the side).
Note the aspect: the voxels are 0.47 mm wide but 0.7 mm thick. They are not cubes, so
a slice drawn with square pixels is stretched. The voxel size is part of the image,
not a detail.
:::

## Three things make an image

- **The array**: the intensities, `shape = (350, 448, 144)`
- **The voxel size**: how big one voxel is, in mm (`0.47 x 0.47 x 0.70`)
- **The orientation**: where the array sits in the patient (left or right, front or back, head or feet)

::: notes
The whole lesson is about these three things and how each file format stores them.
A PNG screenshot keeps only the array (and loses the intensities too, since it is 8
bits). This is why we never exchange medical images as JPEG or PNG.
The orientation question is not academic: operating on the wrong side is a known,
documented, never-event in surgery. Software that flips an image without saying so
contributes to it.
:::

# 2. DICOM, the hospital standard

## DICOM: the patient, then the study, then the series

![](img/dicom_hierarchy.png)

::: notes
DICOM (Digital Imaging and COmmunications in Medicine) is both a file format and a
network protocol. Every scanner, every PACS (the hospital image archive), every
viewing station speaks it. It dates from the 1980s and 1990s and is still the only
format that leaves a scanner.
The hierarchy: one patient has studies (one exam, one visit), each study has series
(one acquisition: with and without contrast, two different MRI sequences), each
series has instances. For CT and most MRI, one instance is one file, and one file is
one slice.
Each level has a unique identifier (UID), a long string of digits with dots. Those
UIDs are how the PACS links the files together, not the file names.
:::

## Inside a DICOM file

```default
Modality              'CT'
PatientName           ''
PatientID             'LIDC-IDRI-0001'
SliceThickness        '2.500000'
ImagePositionPatient  [-166, -172, -208]
PixelSpacing          [0.703, 0.703]
RescaleIntercept      '-1024'
PixelData             524288 values
```

A header of tags (89 in this file), then the pixels of **one** slice.

::: notes
A few tags of the CT we use in the notebook. Each tag has a number, (group, element),
for example (0010,0010) for PatientName, a keyword, a type (the VR: CS code string,
PN person name, DS decimal string...) and a value; pydicom prints all four, the slide
keeps the keyword and the value (positions rounded to the mm).
Things to point out. PatientName is empty: this CT comes from a public research
archive and was de-identified. In a hospital file, this line has the real name,
and so do the birth date, the referring physician, sometimes the institution.
ImagePositionPatient is the position of this slice in mm: that is the orientation
information. PixelSpacing is the voxel size in the plane, SliceThickness the third.
RescaleIntercept: the stored integers are not Hounsfield units yet, you must apply
slope and intercept.
:::

## DICOM files are not in order

![](img/slice_order.png)

::: notes
The 133 files of this CT are called 00000001.dcm to 00000133.dcm, and the file name
says nothing about where the slice is: sort them by name and the volume is a
shuffled deck of cards.
The only reliable order is ImagePositionPatient (or, less reliably, InstanceNumber).
Every conversion tool sorts the slices by position; if you stack DICOM slices by
hand, you must do it too. That is exercise 2 of the notebook.
:::

## De-identification

A DICOM header can hold: name, birth date, sex, patient ID, accession number, dates, referring physician, institution, sometimes text burnt into the pixels.

- Before any research use, these tags are removed or replaced (DICOM PS3.15 defines profiles for that)
- `PatientIdentityRemoved = 'YES'` and `DeidentificationMethod` say it was done
- The UIDs are replaced too: they can be traced back to the hospital

::: notes
GDPR applies: a DICOM file from a hospital is personal health data. Removing the name
is not enough. Dates combined with an age and a rare disease can identify someone;
the accession number links back to the hospital information system.
The LIDC files have been through a de-identification pipeline, and they say so in
the header. In the notebook, students list the identifying fields and check what is
left in them.
Also mention burnt-in text: ultrasound and some screenshots have the name written in
the pixels themselves, which no tag editing removes.
:::

# 3. NIfTI, the research format

## One file instead of a folder

![](img/dicom_vs_nifti.png)

::: notes
NIfTI (Neuroimaging Informatics Technology Initiative, 2004) was designed by the
neuroimaging community for analysis, not for the hospital. One file, `.nii` or
compressed `.nii.gz`, with a 348 byte header followed by the whole array.
What the header keeps: the shape, the data type, the voxel size, and the affine
(next slide). What it drops: almost everything else, including who the patient is.
That is convenient for research and for sharing, and it is why datasets like the one
we use (OpenNeuro, the Medical Segmentation Decathlon, BraTS) are distributed in NIfTI.
dcm2niix (by Chris Rorden, who also wrote NiiVue) is the standard converter: it reads
a DICOM folder, sorts the slices, and writes one NIfTI per series, with a JSON
sidecar holding the useful acquisition parameters.
:::

## DICOM or NIfTI?

| | DICOM | NIfTI |
|---|---|---|
| Used by | scanners, PACS, the hospital | research, analysis, AI |
| Files | one per slice (hundreds) | one per volume |
| Header | dozens to hundreds of tags, identity included | voxel size and orientation only |
| Python | `pydicom` | `nibabel` |
| Viewers | any hospital station, 3D Slicer | NiiVue, 3D Slicer, ITK-SNAP, FSLeyes |

::: notes
You receive DICOM from the hospital, you convert it to NIfTI to work.
The usual pipeline of an imaging project: export DICOM from the PACS, de-identify it,
convert to NIfTI with dcm2niix, then do everything else (segmentation, measurements,
deep learning) on NIfTI files.
Other formats exist (NRRD in 3D Slicer, MHD in ITK, MGZ in FreeSurfer), and NiiVue and
Slicer read most of them. The idea is always the same: an array, a voxel size, an
orientation.
:::

## The affine: from voxels to millimetres

![](img/affine.png)

::: notes
The affine is a 4 x 4 matrix that turns a voxel index (i, j, k) into a position
(x, y, z) in millimetres in the scanner, the patient's coordinate system.
Here it is almost diagonal: the diagonal is the voxel size, the last column the
position of the first voxel. When the head is tilted in the scanner, the 3 x 3 block
also holds a rotation.
nibabel gives it as `img.affine`, and `nibabel.affines.apply_affine(affine, ijk)`
applies it. The last exercise of the notebook uses it to locate the aneurysm in mm.
Convention: nibabel works in RAS+ (x towards the Right, y towards the Anterior, z
towards the Superior). DICOM uses LPS+, so a converter flips two signs. This is a
classic source of left/right bugs.
:::

# 4. Intensities

## Windowing

![](img/windowing.png)

::: notes
CT intensities are Hounsfield units: air -1000, fat about -100, water 0, soft tissue
20 to 80, bone 400 and more. They range over 3000 values; a screen shows 256 greys.
A window chooses which range of HU is mapped to black...white: everything below the
window is black, everything above is white. It is written as a level (the centre)
and a width.
The same slice, four windows: the lung window shows the parenchyma, the soft tissue
window the heart and vessels, the bone window the spine and ribs. The "no window"
version is useless, mostly because of the -2048 padding around the circular field
of view.
MRI has no such unit: its intensities are relative, and the window is chosen by
looking at the histogram. That is what we do in the notebook on the angiography.
:::

## From 3D to 2D: the maximum intensity projection

![](img/mip.png)

::: notes
In a time of flight angiography (TOF-MRA), flowing blood is bright and everything
else is grey. On one slice you see a few dots; the vessels cross the slices.
A maximum intensity projection (MIP) keeps, along each ray through the volume, the
brightest voxel. In numpy it is one line: `vol.max(axis=1)` projects towards the
front, `vol.max(axis=0)` towards the side.
The result is the image radiologists use to read an angiography: the circle of Willis
appears, and an aneurysm is a small bright bulge on an artery.
:::

## Segmentation masks

![](img/overlay.png)

::: notes
A segmentation is a second volume, with the same shape and the same affine as the
image, that holds 0 outside and 1 (or a label number) inside the structure. Here a
radiologist marked the aneurysm of sub-013.
Because it is just an array of the same shape, everything is a numpy operation: the
number of voxels is `mask.sum()`, the volume in mm3 is that count times the volume of
one voxel, the centre is the mean of the voxel coordinates.
In this dataset the mask is a sphere drawn around the aneurysm, not its exact
outline: the volume we compute is the volume of that sphere. That is a property of
the annotation, worth knowing before you report a number.
:::

# 5. Looking at the images

## NiiVue, inside VS Code

![](img/niivue.png)

::: notes
Screenshot: the NiiVue extension documentation (niivue-vscode, BSD 2-Clause licence).
Install: Extensions (`Ctrl+Shift+X`), search NiiVue, install. Open a `.nii.gz` from the
explorer: it opens like a code file. `Ctrl+L` adds an overlay (the mask on top of the
image). `1` axial, `2` sagittal, `3` coronal, `4` 3D render, `5` all of them. Right
mouse drag: windowing; scroll: change slice. `Ctrl+Shift+H`: the header.
NiiVue is a web viewer (WebGL), packaged as a VS Code extension, so it works in the
same window as the notebook, and also through SSH on a remote server.
It reads NIfTI, NRRD and many other formats, and DICOM too. For the exercises: open
the angiography, press 4 for the 3D render, then add the mask with Ctrl+L and pick a
red colormap for it.
:::

## 3D Slicer, the complete application

![](img/slicer.png)

::: notes
Screenshot: our angiography (sub-013) and its aneurysm mask in red, in the four
standard views through the aneurysm, with a volume rendering of the vessels.
Free and open source, Windows, macOS, Linux: download from slicer.org. DICOM module:
Import DICOM files, then Load (it sorts and assembles the series). Add Data: open a
NIfTI, tick Segmentation for the mask. Segment Editor: draw, threshold, grow a
segmentation by hand. Volume Rendering and Segment Statistics: 3D view, volumes in mm3.
3D Slicer is what a research team uses when NiiVue is not enough: it imports DICOM
folders properly, converts between formats, has tools to segment by hand or
semi-automatically, and computes statistics on segments.
Two things to try: import the LIDC folder through the DICOM module (and see that it
finds one patient, one study, one series), then load the angiography with its mask,
and compare the volume Segment Statistics gives with the one computed in the notebook.
It is a big application; the first launch is slow, and the interface takes some getting
used to. The Welcome module has tutorials.
:::
