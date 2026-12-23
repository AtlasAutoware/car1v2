"""Traxxas Slash 4x4 stand-in for the car 1 v2 renders, with the Holmes Hobbies Puller Pro 540 where it really sits.

Used by share/car1v2_scene.py. It replaces the chassis in car_scene.py, which had the motor lying across the car
under the right side pod. On a Slash 4x4 the motor lies ALONG the car: at the back of the right-hand bay of the tub,
its front face bolted to a plate on the gearbox at the rear, its leads and sensor socket toward the nose. The battery
bay is on the left and the centre driveshaft runs between them.

Where the numbers come from:
  Puller Pro 540 2200 kV: 36 mm can, 53 mm long, 3.175 mm shaft (holmeshobbies.com, SKU 120100055). Black can, bare
      metal cooling rings over the middle, a gold solder tab and three black 13 AWG leads (the maker's photo). The
      split into caps and rings is scaled off that photo.
  Motor position, tub outline, spine and mount: scaled off the overhead photos of a Slash 4x4 in the F1TENTH build
      guide (f1tenth-doc.readthedocs.io, "Lower Level Chassis"), using the 324 mm wheelbase. ESTIMATES until
      somebody measures ours (docs/MEASURE_FIRST.md item 8).
  Heights: kit.py's estimates (tub rim and floor).
Everything else (arms, shocks, tread, wheels) is drawn to look right, not measured.

Units mm, car frame of kit.py: +x forward, +y left, +z up, deck top at z 0.
"""
import math

import cadquery as cq
import numpy as np

import kit
from kit import P, box, cylz, cyl

Z_RIM, Z_FLOOR, TOWER_TOP = kit.Z_RIM, kit.Z_FLOOR, kit.TOWER_TOP
SAG = 9.0                                                   # suspension settled under the car's weight (drawn, not measured)
R_TYRE = P['TYRE_D'] / 2
TYRE_W = P['TYRE_W']
Y_TYRE = P['TRACK'] / 2 - TYRE_W / 2
Z_AXLE = Z_RIM + P['TYRE_TOP_ABOVE_RIM'] - R_TYRE + SAG
Z_GROUND = Z_AXLE - R_TYRE
FRONT, REAR = kit.FRONT_AXLE, kit.REAR_AXLE

MX0, MX1 = P['MOTOR_X']                                      # rear (mounting) face and front (leads) end of the can
MY = P['MOTOR_Y']
MZ = Z_RIM + P['MOTOR_AXIS_ABOVE_RIM']
MR = P['MOTOR_D'] / 2

# half width of the tub along x: narrow at the nose, full width past the wheels, tapering in at the gearbox
OUTLINE = [(-150, 40), (-128, 48), (-98, 73), (72, 73), (150, 34), (196, 25)]


def outline(off=0.0, x_cut=0.0):
    r = [(x + (x_cut if i == 0 else -x_cut if i == len(OUTLINE) - 1 else 0), -(h - off)) for i, (x, h) in enumerate(OUTLINE)]
    return r + [(x, -y) for (x, y) in reversed(r)]


def comp(*shapes):
    sol = []
    for s in shapes:
        for x in (s.vals() if hasattr(s, 'vals') else [s]):
            sol.extend(x.Solids() if hasattr(x, 'Solids') else [x])
    return cq.Workplane('XY').add(cq.Compound.makeCompound(sol))


def between(p0, p1, d):
    v = [p1[i] - p0[i] for i in range(3)]
    L = math.sqrt(sum(c * c for c in v))
    return cq.Workplane('XY').add(cq.Solid.makeCylinder(d / 2, L, cq.Vector(*p0), cq.Vector(*[c / L for c in v])))


def tube(pts, d):
    """a smooth round lead through the points"""
    path = cq.Workplane('XY').spline([cq.Vector(*p) for p in pts])
    a, b = np.array(pts[0], float), np.array(pts[1], float)
    return cq.Workplane(cq.Plane(origin=tuple(a), normal=tuple(b - a))).circle(d / 2).sweep(path)


def tub():
    h = Z_RIM - Z_FLOOR
    lower = cq.Workplane('XY').polyline(outline(7)).close().extrude(9, taper=-37.8)
    upper = cq.Workplane('XY').polyline(outline(0)).close().extrude(h - 9).translate((0, 0, 9))
    body = lower.union(upper).translate((0, 0, Z_FLOOR))
    # the hollow between the inner and outer walls, open at the top, with honeycomb ribs left standing in it
    outer_in = cq.Workplane('XY').polyline(outline(2.2, 3)).close().extrude(h)
    inner_out = cq.Workplane('XY').polyline(outline(13.5, 16)).close().extrude(h + 2)
    rail = outer_in.cut(inner_out).translate((0, 0, Z_RIM - 13))
    ribs = []
    for sy in (1, -1):
        for i in range(28):                                  # a zigzag of thin ribs, as on the real tub
            x = -102 + 6.4 * i
            y = sy * (kit_half(x) - 7.8)
            ribs.append(box(-6.2, 6.2, -0.75, 0.75, -14, -1.2).rotate((0, 0, 0), (0, 0, 1), 58 if i % 2 else -58).translate((x, y, Z_RIM)))
    body = body.cut(rail)
    ribs = comp(*ribs)
    # the two bays either side of the spine the driveshaft runs in
    bay = cq.Workplane('XY').polyline(outline(15.5, 40)).close().extrude(h).translate((0, 0, Z_FLOOR + 2.6))
    body = body.cut(bay)
    floor_ribs = []
    for i in range(14):
        for j in range(4):
            x, y = -44 + 13.0 * i, -16 - 11.3 * j
            x += 6.5 * (j % 2)
            if abs(y) + 7 < kit_half(x) - 15.5 and x < 128:
                hexa = cq.Workplane('XY').polygon(6, 14.6).polygon(6, 12.4).extrude(1.6)
                floor_ribs.append(hexa.rotate((0, 0, 0), (0, 0, 1), 30).translate((x, y, Z_FLOOR + 2.6)))
    spine = [box(-98, 150, y - 1.1, y + 1.1, Z_FLOOR + 2, Z_RIM - 6) for y in (-8.5, 8.5)]
    return body, ribs, comp(*floor_ribs), comp(*spine)


def kit_half(x):
    xs, hs = [p[0] for p in OUTLINE], [p[1] for p in OUTLINE]
    return float(np.interp(x, xs, hs))


def motor(add):
    """Holmes Hobbies Puller Pro 540, axis along x. Sizes from the maker; the look from the maker's photo."""
    L = MX1 - MX0
    ax = lambda x, d, w: cyl((x, MY, MZ), d, w, (1, 0, 0))      # noqa: E731
    front_l, ring_l = 8.5, 25.0                              # front cap and ringed middle, scaled off the photo
    cap_f = ax(MX0, 2 * MR, front_l).faces('<X').chamfer(1.6)
    x_sens = MX0 + front_l + ring_l
    cap_r = ax(x_sens, 2 * MR, L - front_l - ring_l).faces('>X').chamfer(1.2)
    add('motor_cap_front', cap_f, 'motor_black', 'chassis')
    add('motor_cap_sensor', cap_r, 'motor_black', 'chassis')
    core = ax(MX0 + front_l, 2 * MR - 1.0, ring_l)
    add('motor_core', core, 'motor_bare', 'chassis')
    n = 14
    pitch = ring_l / n
    bare, black = [], []
    for i in range(n):
        x = MX0 + front_l + pitch * i
        bare.append(ax(x, 2 * MR, pitch * 0.55))
        black.append(ax(x + pitch * 0.55, 2 * MR - 0.7, pitch * 0.45))
    add('motor_rings_bare', comp(*bare), 'motor_bare', 'chassis')
    add('motor_rings_black', comp(*black), 'motor_black', 'chassis')
    # four cap screws round the sensor end, the bearing boss and the shaft end
    scr = []
    for a in (45, 135, 225, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        scr.append(cyl((MX1 - 4.5, MY + (MR - 1.0) * c, MZ + (MR - 1.0) * s), 3.6, 1.8, (0, c, s)))
    add('motor_screws', comp(*scr), 'steel_black', 'chassis')
    add('motor_boss', comp(ax(MX1, 15.0, 1.4)), 'motor_black', 'chassis')
    add('motor_shaft', ax(MX0 - 14.0, 3.175, 16.0), 'steel', 'chassis')
    # sensor socket, facing the nose
    add('motor_sensor_socket', box(MX1 - 1, MX1 + 3.0, MY - 5.5, MY + 5.5, MZ - 13.5, MZ - 9.0), 'plastic_black', 'chassis')
    # solder tabs near the sensor end, on top, and the three phase leads. The leads run back over
    # the can and up through the deck's phase opening to the ESC, which has its motor end there (kit PHASE_OPENING).
    po = P['PHASE_OPENING']
    tabs, leads = [], []
    for i, a in enumerate((62, 84, 106)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        y, z = MY + c * MR, MZ + s * MR
        xt = MX1 - 11.0
        tab = box(-3.4, 3.4, -2.6, 2.6, -1.0, 3.0).rotate((0, 0, 0), (1, 0, 0), a - 90).translate((xt, y, z))
        tabs.append(tab)
        out = lambda r, x: (x, MY + c * (MR + r), MZ + s * (MR + r))      # noqa: E731
        yo = po[3] - 5.0 - 6.2 * i
        leads.append(tube([out(3.4, xt - 1.5), out(4.2, xt - 9), out(4.0, MX0 + 24), out(5.5, MX0 + 9),
                           ((po[0] + po[1]) / 2 + 1.5, yo, -20.0), ((po[0] + po[1]) / 2, yo, -1.0),
                           ((po[0] + po[1]) / 2 + 1.0, yo + 3, 9.0)], 4.2))
    add('motor_tabs', comp(*tabs), 'gold', 'chassis')
    add('motor_leads', comp(*leads), 'wire_black', 'chassis')


def drivetrain(add):
    # motor plate on the front of the gearbox, spur gear under its cover, gearbox, centre driveshaft
    plate = box(MX0 - 4.0, MX0, MY - 21, 14, Z_FLOOR + 3, MZ + 22).edges('|X').fillet(6)
    plate = plate.cut(cyl((MX0 - 5, MY, MZ), 11, 6, (1, 0, 0)))
    add('motor_plate', plate, 'plastic_dark', 'chassis')
    scr = [cyl((MX0 - 5.2, MY + 12.5 * s, MZ), 5.5, 1.4, (1, 0, 0)) for s in (1, -1)]
    add('motor_plate_screws', comp(*scr), 'steel_black', 'chassis')
    cover = cyl((MX0 - 15, -2, MZ + 1), 50, 11, (1, 0, 0)).union(cyl((MX0 - 15, MY, MZ), 24, 11, (1, 0, 0)))
    add('spur_cover', cover.edges('<X').fillet(2), 'plastic_black', 'chassis')
    g = box(REAR - 24, MX0 - 15, -27, 27, Z_FLOOR + 3, Z_RIM + 16).edges('|X').fillet(8)
    add('gearbox', g, 'plastic_black', 'chassis')
    add('centre_shaft', between((MX0, 0, MZ - 1), (FRONT - 24, 0, Z_AXLE - 4), 7.5), 'plastic_black', 'chassis')
    add('centre_shaft_yoke', cyl((MX0, 0, MZ - 1), 12, 15, (1, 0, 0)), 'steel', 'chassis')


def coilover(top, bot):
    L = math.dist(top, bot)
    v = [(bot[i] - top[i]) / L for i in range(3)]
    at = lambda s: tuple(top[i] + v[i] * s for i in range(3))      # noqa: E731
    body = comp(between(at(-2), at(9), 19), between(at(9), at(0.6 * L), 15))
    rod = comp(between(at(0.6 * L), at(L - 5), 4.0))
    ends = comp(between(at(L - 9), at(L), 14), cyl((top[0] - 5, top[1], top[2] - 1), 9, 10, (1, 0, 0)))
    turns, h, r = 7.5, 0.74 * L - 10, 11.2
    helix = cq.Wire.makeHelix(h / turns, h, r)
    spring = cq.Workplane('XZ').center(r, 0).circle(1.35).sweep(cq.Workplane('XY').add(helix), isFrenet=True)
    z, d = cq.Vector(0, 0, 1), cq.Vector(*v)
    k = z.cross(d)
    spring = spring.rotate((0, 0, 0), k.toTuple(), math.degrees(math.acos(max(-1, min(1, z.dot(d)))))).translate(at(10))
    return body, rod, ends, spring


def suspension(add):
    for name, ax, s in (('front', FRONT, 1), ('rear', REAR, -1)):
        tx = P['FRONT_TOWER_X'] if s > 0 else P['REAR_TOWER_X']
        bulk = box(ax - 24, ax + 20, -26, 26, Z_AXLE - 17, Z_RIM + 8).edges('|X').fillet(6)
        nose = box(ax + 18, ax + 33, -24, 24, Z_AXLE - 17, Z_AXLE + 6).edges('|Y').fillet(5) if s > 0 else \
            box(ax - 34, ax - 22, -24, 24, Z_AXLE - 17, Z_AXLE + 6).edges('|Y').fillet(5)
        add(f'{name}_bulkhead', comp(bulk, nose), 'plastic_black', 'chassis')
        T = P['TOWER_T']
        prof = [(-24, Z_RIM), (24, Z_RIM), (58, TOWER_TOP - 8), (55, TOWER_TOP), (-55, TOWER_TOP), (-58, TOWER_TOP - 8)]
        plate = cq.Workplane('YZ').polyline(prof).close().extrude(T).translate((tx - T / 2, 0, 0))
        for yy in (-36, -18, 0, 18, 36):
            plate = plate.cut(cyl((tx - 5, yy, TOWER_TOP - 11), 8, 10, (1, 0, 0)))
        add(f'{name}_tower', plate, 'plastic_black', 'chassis')
        px, py = P['FRONT_POST'] if s > 0 else P['REAR_POST']
        add(f'{name}_body_posts', comp(*[cylz(px, k * py, TOWER_TOP - 4, P['POST_TOP'], P['POST_D']) for k in (1, -1)]),
            'plastic_black', 'chassis')
        for sy in (1, -1):
            S = 'L' if sy > 0 else 'R'
            yi, yh = sy * 24.0, sy * (Y_TYRE - 16.0)
            low = [between((ax + d, yi, Z_RIM - 20), (ax + 0.45 * d, yh, Z_AXLE - 15), 8.5) for d in (-19, 19)]
            web = cq.Workplane('XY').polyline([(ax - 15, yi), (ax + 15, yi), (ax + 7, yh), (ax - 7, yh)]).close().extrude(3)
            sl = math.degrees(math.atan2((Z_AXLE - 15) - (Z_RIM - 20), abs(yh - yi)))
            web = web.rotate((0, yi, 0), (1, yi, 0), sy * sl).translate((0, 0, Z_RIM - 21.5))
            add(f'{name}_arm_{S}', comp(*low, web), 'plastic_black', 'chassis')
            add(f'{name}_link_{S}', between((tx + 5 * s, sy * 22, Z_RIM + 10), (ax, yh, Z_AXLE + 16), 4.2), 'steel', 'chassis')
            hub = box(ax - 10, ax + 10, min(yh - 5, yh + 5), max(yh - 5, yh + 5), Z_AXLE - 20, Z_AXLE + 21).edges('|Y').fillet(4)
            add(f'{name}_hub_{S}', hub, 'plastic_dark', 'chassis')
            add(f'{name}_axle_{S}', between((ax, sy * 24, Z_RIM - 12), (ax, yh, Z_AXLE), 8.5), 'plastic_dark', 'chassis')
            top = (tx + 9 * s, sy * 50.0, TOWER_TOP - 6)
            bot = (ax + 2 * s, sy * (Y_TYRE - 40.0), Z_AXLE - 8)
            b, r, e, sp = coilover(top, bot)
            add(f'{name}_shock_body_{S}', comp(b, e), 'plastic_black', 'chassis')
            add(f'{name}_shock_rod_{S}', r, 'chrome', 'chassis')
            add(f'{name}_shock_spring_{S}', sp, 'spring_white', 'chassis')
    # steering links and servo (INJORA INJS235, right-hand side, kit SERVO)
    x0, x1, y0, y1, dz = P['SERVO']
    add('steering_servo', box(x0 + 1, x1 - 1, y0 + 6, y1 - 6, Z_FLOOR + 4, Z_RIM + dz - 12).edges('|Z').fillet(1.5), 'motor_black', 'chassis')
    add('steering_links', comp(*[between((FRONT - 26, k * 14, Z_RIM - 2), (FRONT - 16, k * (Y_TYRE - 18), Z_AXLE + 4), 4.2)
                                 for k in (1, -1)]), 'steel', 'chassis')


def rim():
    """one wheel's black rim about the origin, axle along y, outside face at +y"""
    R = 36.0
    y1 = TYRE_W / 2
    barrel = cq.Workplane('XZ').circle(R).circle(R - 2.5).extrude(TYRE_W - 5).translate((0, y1 - 1.5, 0))
    ring = cq.Workplane('XZ').circle(R + 1.8).circle(R - 7.0).extrude(3.4).translate((0, y1 + 0.4, 0)).edges('>Y').fillet(0.8)
    bolts = [cq.Workplane('XZ').circle(1.1).extrude(1.6).translate((0, y1 + 1.0, R - 2.8)).rotate((0, 0, 0), (0, 1, 0), 15 * i + 7)
             for i in range(24)]
    fy = y1 - 6.0
    spokes = []
    for i in range(8):
        w = cq.Workplane('XZ').polyline([(-3.2, 9), (3.2, 9), (5.6, R - 5), (-5.6, R - 5)]).close().extrude(4.0).translate((0, fy, 0))
        spokes.append(w.rotate((0, 0, 0), (0, 1, 0), 45 * i))
    hub = cq.Workplane('XZ').circle(11.5).extrude(9).translate((0, fy + 1.5, 0))
    back = cq.Workplane('XZ').circle(R - 2).extrude(1.5).translate((0, -4, 0))
    nut = cq.Workplane('XZ').polygon(6, 11.0).extrude(6.0).translate((0, fy + 7.5, 0))
    flange = cq.Workplane('XZ').circle(7.2).extrude(1.6).translate((0, fy + 3.0, 0))
    end = cq.Workplane('XZ').circle(2.6).extrude(4.0).translate((0, fy + 10.0, 0))
    return comp(barrel, ring, *spokes, hub, back), comp(*bolts), comp(nut, flange), end


def tyre_mesh(n_a=2400, n_p=150):
    """an all-terrain tyre as (vertices, faces): a revolved profile with zigzag ribs across the tread and rows of
    small blocks on the shoulders, about the origin with the axle along y"""
    w, R = TYRE_W / 2, R_TYRE
    # profile: inner bead, sidewall, shoulder, crown, and back; t in [-1, 1] across the tyre
    ctl = np.array([[-w + 2.5, 35.5], [-w + 0.4, 41], [-w, 46], [-w + 1.6, R - 5.0], [-w + 6, R - 2.4], [-w + 12, R - 1.6], [0, R - 1.2],
                    [w - 12, R - 1.6], [w - 6, R - 2.4], [w - 1.6, R - 5.0], [w, 46], [w - 0.4, 41], [w - 2.5, 35.5]])
    from scipy.interpolate import PchipInterpolator
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(ctl, axis=0).T))]
    u = np.linspace(0, s[-1], n_p)
    y, r = PchipInterpolator(s, ctl[:, 0])(u), PchipInterpolator(s, ctl[:, 1])(u)
    ty, tr = np.gradient(y), np.gradient(r)
    nl = np.hypot(ty, tr)
    ny, nr = -tr / nl, ty / nl                               # outward normal of the profile
    a = np.linspace(0, 2 * np.pi, n_a, endpoint=False)
    A, Y = np.meshgrid(a, y, indexing='ij')
    tri = lambda q: 2 * np.abs(q - np.floor(q + 0.5))          # noqa: E731
    sstep = lambda q, lo, hi: np.clip((q - lo) / (hi - lo), 0, 1) ** 2 * (3 - 2 * np.clip((q - lo) / (hi - lo), 0, 1))   # noqa: E731
    # ribs across the crown
    phase = 62 * A / (2 * np.pi) + 0.42 * tri(Y / 7.4)
    ribs = sstep(tri(phase), 0.34, 0.56) * (1 - sstep(np.abs(Y), 12.6, 13.6))
    # shoulder blocks: two staggered rows a side
    ay = np.abs(Y)
    blocks = np.zeros_like(A)
    for c, ph in ((15.6, 0.0), (19.3, 0.5)):
        q = tri(44 * A / (2 * np.pi) + ph + 0.25 * (Y > 0))
        blocks = np.maximum(blocks, sstep(q, 0.36, 0.52) * (1 - sstep(np.abs(ay - c), 1.15, 1.75)))
    crown = (r > R - 9.0)[None, :]
    H = (1.9 * ribs + 2.6 * blocks) * crown
    Ys = Y + H * ny[None, :]
    Rs = r[None, :] + H * nr[None, :]
    V = np.stack([Rs * np.cos(A), Ys, Rs * np.sin(A)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n_a), np.arange(n_p - 1), indexing='ij')
    k = (i + 1) % n_a
    a0, a1, b0, b1 = i * n_p + j, i * n_p + j + 1, k * n_p + j, k * n_p + j + 1
    F = np.concatenate([np.stack([a0, a1, b0], -1).reshape(-1, 3), np.stack([b0, a1, b1], -1).reshape(-1, 3)])
    return V, F


def wheels(add):
    r, bolts, nut, end = rim()
    for name, ax in (('front', FRONT), ('rear', REAR)):
        for sy in (1, -1):
            S = 'L' if sy > 0 else 'R'
            put = lambda q: (q if sy > 0 else q.rotate((0, 0, 0), (0, 0, 1), 180)).translate((ax, sy * Y_TYRE, Z_AXLE))   # noqa: E731
            add(f'{name}_rim_{S}', put(r), 'rim', 'chassis')
            add(f'{name}_rim_bolts_{S}', put(bolts), 'steel_black', 'chassis')
            add(f'{name}_wheel_nut_{S}', put(nut), 'blue_anodized', 'chassis')
            add(f'{name}_axle_end_{S}', put(end), 'steel', 'chassis')


def tyre_places():
    """[(name, (x, y, z))] for the tyre mesh, which is written once and placed four times"""
    return [(f'{n}_tyre_{"L" if sy > 0 else "R"}', (ax, sy * Y_TYRE, Z_AXLE)) for n, ax in (('front', FRONT), ('rear', REAR)) for sy in (1, -1)]


def build(add):
    body, ribs, hexes, spine = tub()
    add('tub', body, 'tub_grey', 'chassis')
    add('tub_ribs', ribs, 'tub_grey', 'chassis')
    add('tub_floor_ribs', hexes, 'tub_grey', 'chassis')
    add('tub_spine', spine, 'tub_grey', 'chassis')
    motor(add)
    drivetrain(add)
    suspension(add)
    wheels(add)
