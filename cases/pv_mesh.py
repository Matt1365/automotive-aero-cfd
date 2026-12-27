# Mesh pictures of the Ahmed body cases with ParaView (pvbatch under xvfb-run).
#   pvbatch pv_mesh.py <case> [views]
#   case  : a folder in ~/run/a1, e.g. ahmed25_fine
#   views : any of overview side slant wake surface (default: all)
# Pictures go to ~/cfd/active-aero-cfd/results/mesh_views/<case>_<view>.png
import sys, os
from paraview.simple import *
case = sys.argv[1]
views = sys.argv[2:] or ['overview', 'side', 'slant', 'wake', 'surface']
C = os.path.expanduser('~/run/a1/' + case)
OUT = os.path.expanduser('~/cfd/active-aero-cfd/results/mesh_views'); os.makedirs(OUT, exist_ok=True)
foam = os.path.join(C, 'case.foam')
if not os.path.exists(foam): open(foam, 'w').close()
r = OpenFOAMReader(FileName=foam); r.CaseType = 'Reconstructed Case'
try: r.Decomposepolyhedra = 0
except Exception: pass
r.UpdatePipelineInformation()
avail = list(r.GetProperty('MeshRegions').GetAvailable())
walls = [b for b in avail if b.startswith('patch/') and b.split('/')[1] in ('ahmed', 'body', 'stilts', 'stilt')]
print('regions', avail); print('walls', walls)
r.MeshRegions = ['internalMesh', 'patch/symmetry', 'patch/floor'] + walls
r.CellArrays = []
t0 = r.TimestepValues[0] if r.TimestepValues else 0
def block(names):
    e = ExtractBlock(Input=r)
    e.Selectors = sum([['/Root/' + n.replace('patch/', 'boundary/'), '/Root/' + n] for n in names], [])
    return e
body = block(walls); sym = block(['patch/symmetry']); floor = block(['patch/floor']); internal = block(['internalMesh'])
v = CreateRenderView() if not GetActiveView() else GetActiveView()
v.ViewSize = [1920, 1080]; v.OrientationAxesVisibility = 0; v.Background = [1, 1, 1]
try: v.UseColorPaletteForBackground = 0
except Exception: pass
v.ViewTime = t0
Render(v)
def edges(src, col, ecol=(0.30, 0.30, 0.34), w=1.0):
    d = Show(src, v); d.Representation = 'Surface With Edges'
    d.ColorArrayName = ['POINTS', '']; d.DiffuseColor = list(col); d.EdgeColor = list(ecol); d.LineWidth = w
    d.Ambient = 0.25; d.Diffuse = 0.85
    return d
def box(src, x0, x1, z1, y1=0.8):
    c = Clip(Input=src); c.ClipType = 'Box'; c.ClipType.Position = [x0, -0.01, -0.01]
    c.ClipType.Length = [x1 - x0, y1 + 0.01, z1 + 0.01]; c.Invert = 1; c.Crinkleclip = 1
    return c
label = Text(Text=''); dl = Show(label, v); dl.FontSize = 26; dl.Color = [0, 0, 0]; dl.WindowLocation = 'Upper Left Corner'
def shot(name, text):
    label.Text = text; Render(v)
    SaveScreenshot(os.path.join(OUT, f'{case}_{name}.png'), v, ImageResolution=[1920, 1080])
    print('saved', name)
def clear():
    for s in list(GetSources().values()):
        try: Hide(s, v)
        except Exception: pass
    Show(label, v)
internal.UpdatePipeline(t0)
ncell = int(internal.GetDataInformation().GetNumberOfCells())
tag = case.replace('ahmed', 'Ahmed body ').replace('_', ', ').replace('25', '25 deg').replace('35', '35 deg') + f': {ncell:,} cells'.replace(',', ' ')
for vw in views:
    clear(); v.CameraParallelProjection = 0
    if vw == 'overview':
        edges(box(sym, -0.6, 2.2, 0.75), (0.93, 0.95, 1.0), w=0.6)
        edges(box(floor, -0.6, 2.2, 0.1, 0.7), (0.92, 0.92, 0.92), w=0.6)
        edges(body, (0.86, 0.86, 0.88), ecol=(0.45, 0.45, 0.5), w=0.4)
        v.CameraPosition = [1.95, 1.05, 0.62]; v.CameraFocalPoint = [0.62, 0.05, 0.16]; v.CameraViewUp = [0, 0, 1]; v.CameraViewAngle = 30
        shot(vw, tag + '  (body surface, symmetry plane and floor)')
    elif vw == 'side':
        edges(box(sym, -0.4, 2.2, 0.75), (0.93, 0.95, 1.0), w=0.5)
        v.CameraParallelProjection = 1; v.CameraFocalPoint = [0.85, 0, 0.30]; v.CameraPosition = [0.85, -5, 0.30]
        v.CameraViewUp = [0, 0, 1]; v.CameraParallelScale = 0.33
        shot(vw, tag + '  (symmetry plane)')
    elif vw == 'slant':
        edges(box(sym, 0.7, 1.4, 0.5), (0.93, 0.95, 1.0), w=0.8)
        v.CameraParallelProjection = 1; v.CameraFocalPoint = [1.0, 0, 0.25]; v.CameraPosition = [1.0, -5, 0.25]
        v.CameraViewUp = [0, 0, 1]; v.CameraParallelScale = 0.12
        shot(vw, tag + '  (rear slant and base, symmetry plane)')
    elif vw == 'wake':
        s = Slice(Input=internal); s.SliceType = 'Plane'; s.SliceType.Origin = [0.95, 0, 0]; s.SliceType.Normal = [1, 0, 0]
        try: s.Crinkleslice = 1
        except Exception: pass
        sc = Clip(Input=s); sc.ClipType = 'Box'; sc.ClipType.Position = [0.7, -0.01, -0.01]; sc.ClipType.Length = [0.5, 0.45, 0.55]; sc.Invert = 1
        edges(sc, (0.93, 0.95, 1.0), w=0.5)
        v.CameraParallelProjection = 1; v.CameraFocalPoint = [0.95, 0.2, 0.24]; v.CameraPosition = [6, 0.2, 0.24]
        v.CameraViewUp = [0, 0, 1]; v.CameraParallelScale = 0.27
        shot(vw, tag + '  (cells cut by the plane x = 0.95 m through the rear slant, seen from behind)')
    elif vw == 'surface':
        edges(body, (0.88, 0.88, 0.90), ecol=(0.40, 0.40, 0.46), w=0.35)
        v.CameraPosition = [1.55, 0.62, 0.55]; v.CameraFocalPoint = [0.80, 0.08, 0.2]; v.CameraViewUp = [0, 0, 1]; v.CameraViewAngle = 30
        shot(vw, tag + '  (surface mesh of the body)')
