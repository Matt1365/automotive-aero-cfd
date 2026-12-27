# Pictures of the mesh-generation stages written by mesh_stages.sh (pvbatch under xvfb-run).
#   pvbatch pv_mesh_stages.py [case]
import sys, os
from paraview.simple import *
case = sys.argv[1] if len(sys.argv) > 1 else 'ahmed25_fine'
C = os.path.expanduser('~/run/mesh_stages/' + case)
OUT = os.path.expanduser('~/cfd/active-aero-cfd/results/mesh_stages'); os.makedirs(OUT, exist_ok=True)
STAGES = [os.path.join(C, f's{k}') for k in range(4) if os.path.isdir(os.path.join(C, f's{k}'))]
print('stages', STAGES)
r = OpenFOAMReader(FileName=os.path.join(STAGES[-1], 'case.foam')); r.CaseType = 'Reconstructed Case'
try: r.SkipZeroTime = 0
except Exception: pass
try: r.Decomposepolyhedra = 0
except Exception: pass
r.UpdatePipelineInformation()
avail = list(r.GetProperty('MeshRegions').GetAvailable())
walls = [b for b in avail if b.startswith('patch/') and b.split('/')[1] in ('ahmed', 'body', 'stilts')]
r.MeshRegions = ['internalMesh', 'patch/symmetry', 'patch/floor'] + walls; r.CellArrays = []
print('walls', walls)
def block(names):
    e = ExtractBlock(Input=r); e.Selectors = sum([['/Root/' + n.replace('patch/', 'boundary/'), '/Root/' + n] for n in names], []); return e
def box(src, x0, x1, z1, y1=0.8):
    c = Clip(Input=src); c.ClipType = 'Box'; c.ClipType.Position = [x0, -0.01, -0.01]
    c.ClipType.Length = [x1 - x0, y1 + 0.01, z1 + 0.01]; c.Invert = 1; c.Crinkleclip = 1; return c
v = CreateRenderView() if not GetActiveView() else GetActiveView()
v.ViewSize = [1920, 1080]; v.OrientationAxesVisibility = 0; v.Background = [1, 1, 1]
try: v.UseColorPaletteForBackground = 0
except Exception: pass
def edges(src, col, ecol=(0.30, 0.30, 0.34), w=0.6):
    d = Show(src, v); d.Representation = 'Surface With Edges'; d.ColorArrayName = ['POINTS', '']
    d.DiffuseColor = list(col); d.EdgeColor = list(ecol); d.LineWidth = w; d.Ambient = 0.25; return d
internal = block(['internalMesh'])
symA = box(block(['patch/symmetry']), -0.6, 2.2, 0.75)
floorA = box(block(['patch/floor']), -0.6, 2.2, 0.1, 0.7)
bodyB = block(walls) if walls else None
# the symmetry-plane cells of the internal mesh, also for the background mesh (no patches yet)
cut = Slice(Input=internal); cut.SliceType = 'Plane'; cut.SliceType.Origin = [0, 0.0005, 0]; cut.SliceType.Normal = [0, 1, 0]
try: cut.Crinkleslice = 1
except Exception: pass
cutA = box(cut, -0.6, 2.2, 0.75)
names = {0: 'background mesh (blockMesh)', 1: 'castellated: refined, cells inside the body removed',
         2: 'snapped to the body surface', 3: 'wall layers added'}
for k, sd in enumerate(STAGES):
    r.FileName = os.path.join(sd, 'case.foam'); r.UpdatePipelineInformation()
    if k > 0: r.MeshRegions = ['internalMesh', 'patch/symmetry', 'patch/floor'] + walls
    else: r.MeshRegions = ['internalMesh', 'patch/symmetry', 'patch/floor']
    r.UpdatePipeline()
    t = 0
    for s in list(GetSources().values()):
        try: Hide(s, v)
        except Exception: pass
    edges(cutA, (0.93, 0.95, 1.0))
    edges(floorA, (0.92, 0.92, 0.92))
    if bodyB is not None and k > 0: edges(bodyB, (0.86, 0.86, 0.88), ecol=(0.45, 0.45, 0.5), w=0.4)
    for vw in ('3d', 'side', 'slant'):
        Render(v)
        if vw == '3d':
            v.CameraParallelProjection = 0
            v.CameraPosition = [1.95, 1.05, 0.62]; v.CameraFocalPoint = [0.62, 0.05, 0.16]; v.CameraViewUp = [0, 0, 1]; v.CameraViewAngle = 30
        else:
            fx, fz, sc = (0.85, 0.30, 0.40) if vw == 'side' else (1.0, 0.25, 0.12)
            v.CameraParallelProjection = 1; v.CameraFocalPoint = [fx, 0, fz]; v.CameraPosition = [fx, -5, fz]
            v.CameraViewUp = [0, 0, 1]; v.CameraParallelScale = sc
        Render(v)
        SaveScreenshot(os.path.join(OUT, f'{case}_stage{k}_{vw}.png'), v, ImageResolution=[1920, 1080])
    print('stage', k, sd, names.get(k, ''))
