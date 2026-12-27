"""Ahmed body (Ahmed et al. 1984) as a half model for the symmetry plane y = 0.

The cut face lies 5 mm behind the symmetry plane and the stilts reach 5 mm below the
ground, so that both lie outside the fluid domain and snappyHexMesh trims them cleanly.

Coordinates in metres: x streamwise from the nose, y spanwise, z up from the ground.
Body 1.044 x 0.389 x 0.288 m, front edges rounded with R = 0.100 m,
slant of length 0.222 m (measured along the surface) at angle phi,
ground clearance 0.050 m, four stilts of diameter 0.030 m.
"""
import argparse, math
import cadquery as cq

L, W, H, R = 1.044, 0.389, 0.288, 0.100
CLEAR, SLANT = 0.050, 0.222
STILT_D, STILT_X, STILT_Y = 0.030, (0.163, 0.633), 0.1010


def body(phi_deg, half=True, stilts=True):
    phi = math.radians(phi_deg)
    dx, dz = SLANT * math.cos(phi), SLANT * math.sin(phi)
    box = cq.Workplane("XY").box(L, W, H, centered=False).translate((0, -W / 2, CLEAR))
    box = box.edges("<X").fillet(R)
    # slant: remove the wedge above the plane through the rear top edge
    cut = (cq.Workplane("XZ")
           .polyline([(L - dx, CLEAR + H), (L + 0.01, CLEAR + H - dz - 0.01 * math.tan(phi)),
                      (L + 0.01, CLEAR + H + 0.1), (L - dx, CLEAR + H + 0.1)]).close()
           .extrude(W, both=True))
    solid = box.cut(cut)
    for x in (STILT_X if stilts else ()):
        for y in (-STILT_Y, STILT_Y):
            leg = cq.Workplane("XY").circle(STILT_D / 2).extrude(CLEAR + 0.010).translate((x, y, -0.005))
            solid = solid.union(leg)
    if half:
        keep = cq.Workplane("XY").box(2 * L, W, 2 * H, centered=False).translate((-L / 2, -0.005, -0.01))
        solid = solid.intersect(keep)
    return solid, dx, dz


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--phi", type=float, default=25.0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-stilts", action="store_true")
    a = ap.parse_args()
    s, dx, dz = body(a.phi, stilts=not a.no_stilts)
    out = a.out or f"ahmed_{int(a.phi)}deg_half{'_nostilts' if a.no_stilts else ''}.stl"
    cq.exporters.export(s, out, tolerance=0.0005, angularTolerance=0.1)
    bb = s.val().BoundingBox()
    print(f"phi={a.phi} slant dx={dx:.4f} dz={dz:.4f} base height={H-dz:.4f}")
    print(f"bbox x[{bb.xmin:.4f},{bb.xmax:.4f}] y[{bb.ymin:.4f},{bb.ymax:.4f}] z[{bb.zmin:.4f},{bb.zmax:.4f}]")
    print(f"volume={s.val().Volume():.5f} m3, frontal area (half)={(W/2)*H:.5f} m2 -> {out}")
