# 3D vortex views of the 35 deg SA-IDDES run with ParaView (pvbatch).
#   pvbatch pv_vortex3d.py test       one still per Q level, to choose the level
#   pvbatch pv_vortex3d.py time  Q    one frame per saved time 0.52 to 0.54 s
#   pvbatch pv_vortex3d.py orbit Q    120 frames orbiting the body at the last time
import sys, os, math
from paraview.simple import *
mode = sys.argv[1] if len(sys.argv) > 1 else 'test'
QLEV = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0e5
CASE = os.path.expanduser('~/run/a1/ahmed35_fine_iddes_nostilts')
OUT = os.path.expanduser('~/cfd/active-aero-cfd/results/vortex3d_' + mode)
os.makedirs(OUT, exist_ok=True)
foam = os.path.join(CASE, 'case.foam')
if not os.path.exists(foam): open(foam, 'w').close()

r = OpenFOAMReader(FileName=foam)
r.CaseType = 'Reconstructed Case'
r.MeshRegions = ['internalMesh', 'patch/body', 'patch/ahmed']
r.CellArrays = ['U']
r.UpdatePipelineInformation()
print('blocks', r.GetProperty('MeshRegions').GetAvailable() if hasattr(r.GetProperty('MeshRegions'),'GetAvailable') else '')
times = [t for t in r.TimestepValues if t >= 0.5199]
print('times', len(times), times[:3], times[-1:])

internal = ExtractBlock(Input=r); internal.Selectors = ['/Root/internalMesh']
bodyb = ExtractBlock(Input=r); bodyb.Selectors = ['/Root/boundary/body', '/Root/boundary/ahmed', '/Root/patch/body', '/Root/patch/ahmed']
pts = CellDatatoPointData(Input=internal)
clip = Clip(Input=pts); clip.ClipType = 'Box'
clip.ClipType.Position = [0.80, 0.0, 0.0]; clip.ClipType.Length = [1.30, 0.32, 0.45]; clip.Invert = 1
grad = Gradient(Input=clip)
try:
    grad.ScalarArray = ['POINTS', 'U']
except Exception:
    grad.InputArray = ['POINTS', 'U']
grad.ComputeQCriterion = 1
grad.QCriterionArrayName = 'Qpv'
mag = Calculator(Input=grad); mag.ResultArrayName = 'speed'; mag.Function = 'mag(U)/40'
iso = Contour(Input=mag); iso.ContourBy = ['POINTS', 'Qpv']; iso.Isosurfaces = [QLEV]; iso.ComputeScalars = 0
isoM = Reflect(Input=iso); isoM.Plane = 'Y Min'
bodyM = Reflect(Input=bodyb); bodyM.Plane = 'Y Min'

view = CreateRenderView() if not GetActiveView() else GetActiveView()
view.ViewSize = [1920, 1080]; view.OrientationAxesVisibility = 0
view.Background = [1, 1, 1]
try: view.UseColorPaletteForBackground = 0
except Exception: pass
d_iso = Show(isoM, view); ColorBy(d_iso, ('POINTS', 'speed'))
lut = GetColorTransferFunction('speed'); lut.ApplyPreset('Plasma (matplotlib)', True); lut.RescaleTransferFunction(0.0, 1.3)
d_iso.Specular = 0.3
bar = GetScalarBar(lut, view); bar.Title = '|u| / U'; bar.ComponentTitle = ''
bar.TitleFontSize = 28; bar.LabelFontSize = 24; bar.TitleColor = [0, 0, 0]; bar.LabelColor = [0, 0, 0]
bar.WindowLocation = 'Any Location'; bar.Position = [0.03, 0.2]; bar.ScalarBarLength = 0.5
d_body = Show(bodyM, view); d_body.ColorArrayName = ['POINTS', '']; d_body.DiffuseColor = [0.62, 0.62, 0.64]; d_body.Specular = 0.4
title = Text(Text='Ahmed body, 35 deg slant, SA-IDDES: Q-criterion iso-surface coloured by speed')
dt = Show(title, view); dt.FontSize = 30; dt.Color = [0, 0, 0]; dt.WindowLocation = 'Upper Left Corner'
tlabel = Text(Text=''); dl = Show(tlabel, view); dl.FontSize = 28; dl.Color = [0, 0, 0]; dl.WindowLocation = 'Upper Right Corner'

def camera(az=0.0):
    c = view.GetActiveCamera()
    fx, fy, fz = 1.30, 0.0, 0.15
    R, el = 2.1, math.radians(30)
    a = math.radians(-40 + az)
    view.CameraFocalPoint = [fx, fy, fz]
    view.CameraPosition = [fx + R*math.cos(el)*math.cos(a), fy + R*math.cos(el)*math.sin(a), fz + R*math.sin(el)]
    view.CameraViewUp = [0, 0, 1]; view.CameraViewAngle = 30

Render(view)

def frame(t, path, az=0.0, label=None):
    view.ViewTime = t
    tlabel.Text = label if label is not None else 't = %.5f s' % t
    camera(az); Render(view)
    SaveScreenshot(path, view, ImageResolution=[1920, 1080])

if mode == 'test':
    for q in (2.0e5, 3.0e5):
        iso.Isosurfaces = [q]
        frame(times[-1], os.path.join(OUT, 'test_Q%.0e.png' % q), label='Q = %.0e 1/s2' % q)
elif mode == 'time':
    for k, t in enumerate(times):
        frame(t, os.path.join(OUT, 'f%04d.png' % k))
elif mode == 'orbit':
    for k in range(120):
        frame(times[-1], os.path.join(OUT, 'f%04d.png' % k), az=3.0*k)
print('written to', OUT)
