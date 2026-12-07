# Flush placeholder for the missing Caps Lock key of a MacBook Pro A1278 (2010).
# Engraved with cuneiform DUB.SAR (𒁾𒊬, "scribe", lit. "tablet-writer").
# Run: freecad.cmd build_plug.py      (outputs land next to this script)
import FreeCAD as App, Part, MeshPart, os, zlib, struct
import numpy as np
from FreeCAD import Vector as V

OUT = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else \
      "/home/brokkoli/GITHUB/prints/a1278_capslock_plug"

# ---------------- parameters (mm) ----------------
W_OPEN, H_OPEN = 31.0, 15.63   # measured opening
CLR    = 0.10                  # clearance per side
D      = 3.0                   # depth from flush
T_TOP  = 1.2                   # top skin
T_WALL = 1.0                   # side walls
CHAM   = 0.3                   # top edge chamfer
ENG    = 0.6                   # engraving depth (4 layers @ 0.15)
GLYPH_W, GLYPH_H = 27.0, 12.0  # max glyph box
TEXT   = "\U0001207E\U000122AC"  # 𒁾𒊬 DUB SAR
FONT   = "/usr/share/fonts/truetype/noto/NotoSansCuneiform-Regular.ttf"
LINE   = 0.4                   # extrusion width for the printability check
RADII  = (1.0, 1.5)            # corner-radius variants to export

W, H = W_OPEN - 2*CLR, H_OPEN - 2*CLR

def rrect(w, h, r, z0, dz):
    b = Part.makeBox(w, h, dz, V(-w/2, -h/2, z0))
    es = [e for e in b.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6]
    return b.makeFillet(r, es)

def glyph():
    # Glyph contours overlap (nonzero fill rule), so build one face per contour and
    # classify by winding: FreeCAD returns outer contours counter-clockwise, holes clockwise.
    def signed_area(w):
        p = [(v.x, v.y) for v in w.discretize(Deflection=0.01)]
        return 0.5*sum(x1*y2 - x2*y1 for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]))
    solids, holes = [], []
    for ch in Part.makeWireString(TEXT, FONT, 10.0, 0.0):
        for w in ch:
            (solids if signed_area(w) > 0 else holes).append(Part.Face(Part.Wire(w)))
    g = solids[0].multiFuse(solids[1:]) if len(solids) > 1 else solids[0]
    if holes:
        g = g.cut(holes[0].multiFuse(holes[1:]) if len(holes) > 1 else holes[0])
    g = g.removeSplitter()
    print("contours: %d filled, %d holes" % (len(solids), len(holes)))
    bb = g.BoundBox
    g = g.scale(min(GLYPH_W/bb.XLength, GLYPH_H/bb.YLength))
    c = g.BoundBox.Center
    g.translate(V(-c.x, -c.y, 0))
    return g

def build(r_c, g):
    o = rrect(W, H, r_c, 0, D)
    o = o.makeChamfer(CHAM, [e for e in o.Edges
                             if all(abs(v.Point.z - D) < 1e-6 for v in e.Vertexes)])
    body = o.cut(rrect(W-2*T_WALL, H-2*T_WALL, max(r_c-T_WALL, 0.3), -1, 1+D-T_TOP))
    rib_r, rib_p = 0.4, 0.15   # crush ribs, lower 2 mm only
    for x in (-W/4, W/4):
        for s in (1, -1):
            body = body.fuse(Part.makeCylinder(rib_r, 2.0, V(x, s*(H/2+rib_p-rib_r), 0)))
    for s in (1, -1):
        body = body.fuse(Part.makeCylinder(rib_r, 2.0, V(s*(W/2+rib_p-rib_r), 0, 0)))
    cutter = g.translated(V(0, 0, D-ENG)).extrude(V(0, 0, ENG+1))
    return body.cut(cutter).removeSplitter()

def check(g):
    """Raster check: which engraved areas / material ribs are narrower than one line."""
    res = 0.02
    bb = g.BoundBox
    xs = np.arange(bb.XMin-1, bb.XMax+1, res) + res/2
    ys = np.arange(bb.YMin-1, bb.YMax+1, res) + res/2
    X, Y = np.meshgrid(xs, ys)
    ins = np.zeros(X.shape, bool)
    for w in g.Wires:
        pts = [(p.x, p.y) for p in w.discretize(Deflection=0.005)]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if y1 == y2: continue
            m = (y1 > Y) != (y2 > Y)
            ins ^= m & (X < x1 + (Y-y1)*(x2-x1)/(y2-y1))
    n = int(round(LINE/2/res))
    dk = [(i, j) for i in range(-n, n+1) for j in range(-n, n+1) if i*i+j*j <= n*n]
    er = lambda a: np.logical_and.reduce([np.roll(np.roll(a, i, 0), j, 1) for i, j in dk])
    di = lambda a: np.logical_or.reduce([np.roll(np.roll(a, i, 0), j, 1) for i, j in dk])
    eng_ok = di(er(ins)); mat = ~ins; mat_ok = di(er(mat))
    print("glyph %.1f x %.1f mm" % (bb.XLength, bb.YLength))
    print("engraving >= %.1f mm wide: %.0f%%" % (LINE, 100*eng_ok.sum()/ins.sum()))
    print("material ribs < %.1f mm: %.2f mm^2" % (LINE, (mat & ~mat_ok).sum()*res*res))
    img = np.full(X.shape + (3,), 235, np.uint8)
    img[eng_ok] = (50, 50, 50)            # prints fine
    img[ins & ~eng_ok] = (220, 40, 40)    # engraving too thin -> fills in
    img[mat & ~mat_ok] = (40, 90, 230)    # rib too thin -> disappears
    img = np.repeat(np.repeat(img[::-1], 2, 0), 2, 1)
    h, w = img.shape[:2]
    raw = b"".join(b"\x00" + img[i].tobytes() for i in range(h))
    ck = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t+d) & 0xffffffff)
    open(os.path.join(OUT, "glyph_check.png"), "wb").write(
        b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + ck(b"IDAT", zlib.compress(raw, 9)) + ck(b"IEND", b""))

g = glyph()
check(g)
doc = App.newDocument("CapsLockPlug")
for r in RADII:
    s = build(r, g)
    name = "capslock_plug_dubsar_r" + str(r).replace(".", "p")
    doc.addObject("Part::Feature", name).Shape = s
    p = s.copy()
    p.rotate(V(0, 0, D/2), V(1, 0, 0), 180)   # decorated face on the bed
    p.translate(V(0, 0, -p.BoundBox.ZMin))
    MeshPart.meshFromShape(Shape=p, LinearDeflection=0.005, AngularDeflection=0.1) \
        .write(os.path.join(OUT, name + ".stl"))
    print(name, "valid:", s.isValid())
doc.saveAs(os.path.join(OUT, "capslock_plug_dubsar.FCStd"))
print("done")
