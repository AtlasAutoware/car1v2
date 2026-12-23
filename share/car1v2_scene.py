"""Whole-car scene of car 1 v2 (stage 1) for the renders.

    python3 share/car1v2_scene.py                 writes share/scene_car1v2/*.stl and scene.json (about 1 minute)
    python3 share/render_car.py -- --scene scene_car1v2 --prefix car1v2_ car_front_left car_rear_right car_side car_top car_exploded

Built from the same models as mech/car1v2_assembly.py: the printed kit (mech/kit.py), the canopy (mech/extras.py)
and the E-stop bracket (mech/car1v2.py). The chassis, wheels and motor are the stand-in in share/slash4x4.py. The power board
is its KiCad 3D model (boards/power/out/render/atlas_power.glb, from `boards/tools/run_kicad.sh "" glb-power`);
without that file the kit's plain board outline stands in. On the team laptop that export carries the board, its
copper and its silkscreen but no components (kicad-cli did not find the footprints' 3D models), so the board is
bare in these pictures apart from the FET heatsink bar. boards/power/out/render/power_iso.png shows it populated.

Stand-ins, NOT models of the real parts: the Slash 4x4 chassis and wheels, the Holmes Puller Pro 540, the SICK TiM561
(60 x 61 x 85.75 mm), the LUCID Triton (29 x 29 x 45 mm) and its lens, the Jetson dev kit with its heatsink and fan, the
FSESC case and the fan. Overall sizes are the makers'; the details are drawn from product photos. No maker's marks.

Not in the scene, as in the assembly, because nobody has measured where they go yet: the LiPo pack, the JK BMS,
the fuse, the XT90-S, the UBEC and every cable except the motor's own three leads. The E-stop bracket's place is the builders' choice.
"""
import json
import math
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'mech'))
sys.path.insert(0, HERE)
import kit  # noqa: E402
import extras  # noqa: E402
import car1v2  # noqa: E402
import car_scene as cs  # noqa: E402  (the small helpers and the pod fan)
import slash4x4  # noqa: E402  (chassis, wheels, motor)
from kit import P, box, cylz, cyl  # noqa: E402

SCENE = os.path.join(HERE, 'scene_car1v2')
add, comp = cs.add, cs.comp


def bbox(shape):
    v = shape.vals()
    return (v[0] if len(v) == 1 else shape.combine().val()).BoundingBox()


def tim561():
    """SICK TiM561-2050101: 60 x 61 x 85.75 mm (SICK datasheet 1071419). Light grey housing, black top plate with four
    screws, black tapered hood, a black band round the sides, a pale panel in front. The split between housing and
    hood is scaled off a product photo; it puts the 62.46 mm scan plane in the middle of the hood, as it should be."""
    xf, z0 = P['LIDAR_FRONT_X'], P['PLINTH_T'] - 1.0              # it sits in the plinth's 1 mm pocket
    xr, xc = xf - 61.0, xf - 30.5
    zt, top = z0 + 37.5, z0 + 85.75
    # the front face bows out a little
    plan = lambda o: (cq.Workplane('XY').moveTo(xr + o, -30 + o).lineTo(xf - 3.5, -30 + o).threePointArc((xf - o, 0), (xf - 3.5, 30 - o))   # noqa: E731
                      .lineTo(xr + o, 30 - o).close())
    house = plan(0).extrude(zt - z0).translate((0, 0, z0)).edges('|Z').fillet(3.0).edges('<Z').chamfer(2.0)
    band = plan(-0.25).extrude(8.5).translate((0, 0, z0 + 15.0)).edges('|Z').fillet(3.0)
    keep = box(xr - 1, xf - 8, -31, 31, z0, zt)                   # the band stops short of the front panel
    house = house.cut(band.intersect(keep))
    add('lidar_house', house, 'sick_grey', 'sensors')
    add('lidar_band', band.intersect(keep), 'gloss_black', 'sensors')
    panel = plan(-0.2).extrude(zt - z0 - 7).translate((0, 0, z0 + 4.5)).intersect(box(xf - 6, xf + 1, -17, 17, z0, zt))
    add('lidar_panel', panel, 'sick_panel', 'sensors')
    lid = plan(-0.3).extrude(4.0).translate((0, 0, zt)).edges('|Z').fillet(3.0).edges('>Z').chamfer(0.8)
    add('lidar_lid', lid, 'gloss_black', 'sensors')
    scr = [cylz(xc + sx * 25.0 - 1.0, sy * 25.2, zt + 4.0, zt + 6.2, 5.6).cut(cylz(xc + sx * 25.0 - 1.0, sy * 25.2, zt + 5.0, zt + 7, 2.6))
           for sx in (1, -1) for sy in (1, -1)]
    add('lidar_screws', comp(*scr), 'steel', 'sensors')
    hood = cq.Workplane('XY').add(cq.Solid.makeCone(26.0, 20.6, top - zt - 14.0, cq.Vector(xc, 0, zt + 4.0), cq.Vector(0, 0, 1)))
    add('lidar_hood', hood, 'hood_black', 'sensors')
    cap = cylz(xc, 0, top - 10.0, top, 41.4).edges('>Z').fillet(1.4)
    cap = cap.cut(cylz(xc, 0, top - 0.6, top + 1, 11.0)).union(cylz(xc, 0, top - 1.2, top - 0.1, 6.0))
    add('lidar_cap', cap, 'cap_black', 'sensors')
    unit = box(xr - 17.37, xr + 1, -20, 20, z0 + 1, z0 + 18).edges('|X').fillet(2)
    add('lidar_connector_unit', unit, 'gloss_black', 'sensors')
    add('lidar_sockets', comp(*[cyl((xr - 17.37, sy * 10.0, z0 + 9.5), 12.0, 7, (-1, 0, 0)) for sy in (1, -1)]), 'nickel', 'sensors')


def triton():
    """LUCID Triton TRI023S-CC: 29 x 29 x 45 mm, black, corners cut, round C-mount (thinklucid.com), with a 4 mm C-mount
    lens. The lens is kit.py's envelope, 31 x 30.5 mm: nobody has measured the Edmund lens that is on ours."""
    L = P['CAM_LENS_L']
    xf = P['LIDAR_FRONT_X'] - L
    x0, zb = xf - 45.0, kit.ARCH_TOP + 4.0
    zc = zb + 14.5
    body = box(x0, xf - 2, -14.5, 14.5, zb, zb + 29).edges('|X').chamfer(2.4)
    for k in range(5):                                           # shallow grooves along the sides
        body = body.cut(box(x0 + 12 + 5.2 * k, x0 + 13.4 + 5.2 * k, -15, 15, zb - 1, zb + 30).cut(box(x0, xf, -14.0, 14.0, zb + 0.5, zb + 28.5)))
    add('camera_body', body, 'camera_black', 'sensors')
    add('camera_mount', cyl((xf - 2, 0, zc), 28.6, 3.0, (1, 0, 0)), 'camera_black', 'sensors')
    add('camera_mount_ring', cyl((xf + 1, 0, zc), 26.0, 1.6, (1, 0, 0)), 'steel', 'sensors')
    d = P['CAM_LENS_D']
    barrel = cyl((xf + 2.6, 0, zc), d - 3.0, 8.0, (1, 0, 0)).union(cyl((xf + 10.4, 0, zc), d, L - 10.4, (1, 0, 0)).faces('>X').chamfer(1.0))
    barrel = barrel.cut(cyl((xf + 21.0, 0, zc), d + 1, 1.0, (1, 0, 0)).cut(cyl((xf + 20.0, 0, zc), d - 1.2, 4, (1, 0, 0))))
    bore = cq.Workplane('XY').add(cq.Solid.makeCone(d / 2 - 7.5, d / 2 - 2.6, 6.0, cq.Vector(xf + L - 6.0, 0, zc), cq.Vector(1, 0, 0)))
    add('lens_barrel', barrel.cut(bore), 'lens_black', 'sensors')
    knurl = [cyl((xf + 12.4, (d / 2) * math.cos(math.radians(9 * i)), zc + (d / 2) * math.sin(math.radians(9 * i))), 1.1, 7.0, (1, 0, 0)) for i in range(40)]
    add('lens_knurl', comp(*knurl), 'lens_black', 'sensors')
    r = 26.0
    ball = cq.Workplane('XY').add(cq.Solid.makeSphere(r, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), -90, 90, 360)).translate((xf + L - 3.4 - r, 0, zc))
    add('lens_glass', ball.intersect(cyl((xf + L - 6.0, 0, zc), d - 13.0, 4, (1, 0, 0))), 'lens_glass', 'sensors')
    add('camera_socket', cyl((x0, 6.0, zc), 13.5, 6.0, (-1, 0, 0)), 'nickel', 'sensors')


def devkit(comps):
    """NVIDIA's Orin Nano dev kit: carrier, module under its heatsink and fan, the I/O edge and the header"""
    add('devkit_pcb', comps['devkit_pcb'], 'pcb_black', 'jetson')
    add('devkit_bottom_parts', comps['devkit_bottom_parts'], 'plastic_black', 'jetson')
    add('devkit_headers', comps['devkit_headers'], 'plastic_black', 'jetson')
    add('devkit_io', comps['devkit_io'], 'nickel', 'jetson')
    b = bbox(comps['jetson_module_and_sink'])
    x0, x1, y0, y1, z0, z1 = b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax
    add('module_pcb', box(x0, x1, y0, y1, z0 + 4.5, z0 + 5.7), 'pcb_dark', 'jetson')
    add('sodimm_socket', box(x0 - 3, x1 + 3, y1 - 6, y1 + 4, z0, z0 + 5.5), 'plastic_black', 'jetson')
    zf = z1 - 9.0                                               # fins up to here, the fan frame above
    plate = box(x0 + 2, x1 - 2, y0 + 1, y1 - 1, z0 + 5.7, z0 + 10.0).edges('|Z').fillet(1.5)
    n = int((x1 - x0 - 6) / 2.2)
    fins = [box(x0 + 3 + 2.2 * i, x0 + 4.2 + 2.2 * i, y0 + 1.5, y1 - 1.5, z0 + 10.0, zf) for i in range(n)]
    add('jetson_heatsink', comp(plate, *fins), 'anodized_dark', 'jetson')
    fx, fy = (x0 + x1) / 2, (y0 + y1) / 2
    shroud = box(fx - 21, fx + 21, y0 + 2, y1 - 2, zf, z1).edges('|Z').fillet(3)
    shroud = shroud.cut(cylz(fx, fy, zf + 0.5, z1 + 1, 38.0))
    add('jetson_fan_frame', shroud, 'plastic_black', 'jetson')
    blades = [box(4.0, 18.5, -3.2, 3.2, 0, 1.2).rotate((0, 0, 0), (1, 0, 0), 25).rotate((0, 0, 0), (0, 0, 1), 360 / 7 * i)
              .translate((fx, fy, z1 - 5.0)) for i in range(7)]
    add('jetson_fan_rotor', comp(cylz(fx, fy, z1 - 7.0, z1 - 2.5, 14.0), *blades), 'plastic_black', 'jetson')


def build():
    kb = kit.build()
    S, comps, parts, ex_k, info = kb
    ex = extras.build(kb)
    slash4x4.build(add)                                          # chassis, wheels and motor, group 'chassis'
    # printed parts (PETG-CF)
    for k in ('deck_rear', 'deck_mid', 'deck_front', 'splice_rear_left', 'splice_rear_right', 'splice_front_left',
              'splice_front_right', 'bumper', 'side_pod_left', 'side_pod_right', 'camera_arch', 'esc_cradle', 'canopy_leg'):
        add(k, parts[k], 'petg_cf', 'deck')
    add('devkit_tray', parts['devkit_tray'], 'petg_cf', 'jetson')
    add('stack_canopy', ex[1]['stack_canopy'], 'petg_cf', 'canopy')
    add('lidar_plinth', parts['lidar_plinth'], 'petg_cf', 'deck')
    add('camera_cradle', parts['camera_cradle'], 'petg_cf', 'deck')
    eb = car1v2.estop_bracket()
    eb = eb[0] if isinstance(eb, tuple) else eb
    b, rb = eb.val().BoundingBox(), parts['deck_rear'].val().BoundingBox()
    add('estop_bracket', eb.translate((rb.xmin + 14 - b.xmin, -(b.ymin + b.ymax) / 2, rb.zmax - b.zmin)), 'petg_cf', 'deck')
    # the donated sensors (23 Dec 2026: they are on the car from the start, not kept for a later upgrade)
    tim561()
    triton()
    # power board: the plain outline only when there is no KiCad model
    glb = os.path.join(ROOT, 'boards', 'power', 'out', 'render', 'atlas_power.glb')
    have_glb = os.path.exists(glb)
    if not have_glb:
        add('power_pcb', comps['power_pcb'], 'pcb_dark', 'power')
        add('power_parts_tall', comps['power_parts_tall'], 'plastic_black', 'power')
    add('fet_bar', comps['fet_bar'], 'alu', 'power')            # the FET heatsink bar, with or without the KiCad model
    add('fet_shield_acrylic', parts['laser_fet_shield'], 'clear_plastic', 'power')
    add('power_standoffs_7mm', comps['power_standoffs_7mm'], 'brass', 'power')
    add('tray_standoffs_25mm', comps['tray_standoffs_25mm'], 'brass', 'power')
    add('canopy_standoffs', comps['canopy_standoffs'], 'brass', 'jetson')
    devkit(comps)
    add('fsesc_case', comps['esc_case'].edges('|Z').fillet(2.0), 'alu_dark', 'deck')
    cs.side_fan()                                               # the 40 mm pod fan (Noctua colours)
    pb = bbox(comps['power_pcb'])
    return dict(have_glb=have_glb, power_at=[kit.POWER[0], kit.POWER[2], P['POWER_Z']])


def export():
    os.makedirs(SCENE, exist_ok=True)
    inf = build()
    man = {'objects': [], 'cables': [], 'boards': {}, 'units': 'mm'}
    for name, shape, mat, group in cs.OBJ:
        cq.exporters.export(shape, os.path.join(SCENE, name + '.stl'), tolerance=0.08, angularTolerance=0.12)
        man['objects'].append(dict(name=name, file=name + '.stl', material=mat, group=group))
    # tyres: one mesh, placed four times
    import trimesh
    V, F = slash4x4.tyre_mesh()
    trimesh.Trimesh(V, F, process=False).export(os.path.join(SCENE, 'tyre.stl'))
    for name, at in slash4x4.tyre_places():
        man['objects'].append(dict(name=name, file='tyre.stl', material='rubber', group='chassis', at=list(at)))
    if inf['have_glb']:
        man['boards'] = {'power': dict(glb='boards/power/out/render/atlas_power.glb', at=inf['power_at'])}
    man['exploded'] = {'power': 45, 'jetson': 120, 'canopy': 195}      # lift per group in the exploded view, mm
    man['ground_z'] = slash4x4.Z_GROUND
    man['focus'] = [10.0, 0.0, -40.0]
    json.dump(man, open(os.path.join(SCENE, 'scene.json'), 'w'), indent=1)
    print(len(man['objects']), 'objects ->', SCENE, '| power board model:', inf['have_glb'])


if __name__ == '__main__':
    export()
