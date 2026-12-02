"""Take the 3D Slicer screenshot of the imaging slides (imaging/img/slicer.png).

Run it with Slicer itself, from DataContinued/ (a Slicer window opens for a few
seconds, then closes):

  Slicer --no-splash --python-script scripts/slicer_screenshot.py

It loads the angiography and its aneurysm mask, shows the four standard views
through the centre of the aneurysm and a volume rendering of the vessels, and
saves the main window. Run scripts/get_imaging_data.py first.
"""

from pathlib import Path

import ctk
import numpy as np
import qt
import slicer
import vtk

ROOT = Path.cwd()
DATA = ROOT / "imaging" / "data"
OUT = ROOT / "imaging" / "img" / "slicer.png"

vol = slicer.util.loadVolume(str(DATA / "sub-013_angio.nii.gz"))
seg = slicer.util.loadSegmentation(str(DATA / "sub-013_aneurysm_mask.nii.gz"))
seg.GetSegmentation().GetNthSegment(0).SetName("aneurysm")
seg.GetSegmentation().GetNthSegment(0).SetColor(0.9, 0.15, 0.15)
seg.CreateClosedSurfaceRepresentation()

# window: show the vessels
d = vol.GetDisplayNode()
d.AutoWindowLevelOff()
d.SetWindowLevel(500, 250)

# volume rendering: only the bright voxels (the vessels) are opaque
vr = slicer.modules.volumerendering.logic()
vrd = vr.CreateDefaultVolumeRenderingNodes(vol)
prop = vrd.GetVolumePropertyNode().GetVolumeProperty()
op = prop.GetScalarOpacity()
op.RemoveAllPoints()
for x, y in ((0, 0), (280, 0), (450, 0.25), (1100, 0.9)):
    op.AddPoint(x, y)
col = prop.GetRGBTransferFunction()
col.RemoveAllPoints()
col.AddRGBPoint(0, 0.8, 0.8, 0.8)
col.AddRGBPoint(1100, 1, 1, 1)
prop.ShadeOn()
vrd.SetVisibility(True)
sd = seg.GetDisplayNode()
sd.SetOpacity3D(1.0)
sd.SetSliceIntersectionThickness(3)

# four-up layout, slices through the aneurysm
slicer.app.layoutManager().setLayout(slicer.vtkMRMLLayoutNode.SlicerLayoutFourUpView)
arr = slicer.util.arrayFromSegmentBinaryLabelmap(
    seg, seg.GetSegmentation().GetNthSegmentID(0), vol
)
kji = np.argwhere(arr > 0).mean(axis=0)
ijk = [kji[2], kji[1], kji[0], 1]
m = vtk.vtkMatrix4x4()
vol.GetIJKToRASMatrix(m)
ras = m.MultiplyPoint(ijk)[:3]
for name in ("Red", "Yellow", "Green"):
    w = slicer.app.layoutManager().sliceWidget(name)
    w.sliceLogic().FitSliceToAll()
    w.sliceLogic().GetSliceNode().JumpSliceByOffsetting(*ras)
view = slicer.app.layoutManager().threeDWidget(0).threeDView()
view.resetFocalPoint()
view.lookFromViewAxis(ctk.ctkAxesWidget.Anterior)
view.resetCamera()
cam = slicer.app.layoutManager().threeDWidget(0).threeDView().cameraNode().GetCamera()
cam.Elevation(35)
cam.OrthogonalizeViewUp()
cam.Zoom(1.7)
slicer.util.selectModule("Segmentations")

mw = slicer.util.mainWindow()
mw.resize(1600, 1000)
mw.showNormal()


def shot():
    slicer.app.processEvents()
    mw.grab().save(str(OUT))
    slicer.app.exit(0)


qt.QTimer.singleShot(6000, shot)
