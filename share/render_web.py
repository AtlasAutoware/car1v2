"""The car 1 v2 picture on atlasautoware.org/car-v2, rendered with Blender Cycles from share/scene_car1v2/.

    python3 share/car1v2_scene.py
    python3 share/render_web.py [--quick] [--samples 160] [--out share/car1v2_web.png] [--without deck,power,jetson,canopy,sensors]

Writes a 1400 x 900 picture with a transparent background: the car, and the shadow it throws as see-through black, so
the page's own red (#dc2626) is the floor. The camera is the one the site's picture of today's car uses (no
perspective, 52 degrees round to the car's right, 28 degrees up), so the two line up under the page's slider.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
opt = lambda k, d: args[args.index(k) + 1] if k in args else d       # noqa: E731
QUICK = '--quick' in args
N = int(opt('--samples', 24 if QUICK else 160))
OUT = os.path.abspath(opt('--out', os.path.join(HERE, 'car1v2_web.png')))
SCALE = float(opt('--scale', 0.5 if QUICK else 1.0))
HIDE = [g for g in opt('--without', '').split(',') if g]          # groups to leave out: deck, power, jetson, canopy, sensors
CROP = opt('--crop', '')                                          # x0,y0,x1,y1 in the 1400 x 900 picture
sys.argv = [sys.argv[0], '--scene', 'scene_car1v2', '--samples', str(N), '--size', f'{int(1400 * SCALE)}x{int(900 * SCALE)}']
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import mathutils  # noqa: E402
import numpy as np  # noqa: E402
import render_car as rc  # noqa: E402

MM = rc.MM
RED = (0.7157, 0.0194, 0.0194)                                    # #dc2626, linear
AZ, EL, PX_PER_MM, CX, CY = -52.157, 28.027, 2.04822, 700.08, 356.12   # solved from the earlier picture, to half a pixel


def camera():
    sc = bpy.context.scene
    a, e = math.radians(AZ), math.radians(EL)
    back = mathutils.Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    up = mathutils.Vector((-math.sin(e) * math.cos(a), -math.sin(e) * math.sin(a), math.cos(e)))
    right = up.cross(back)
    # the car's origin lands on pixel (CX, CY); the picture's centre is (700, 450)
    c = right * ((700 - CX) / PX_PER_MM) - up * ((450 - CY) / PX_PER_MM)
    cam = bpy.data.cameras.new('web')
    cam.type = 'ORTHO'
    cam.ortho_scale = 1400 / PX_PER_MM * MM
    cam.clip_end = 10
    o = bpy.data.objects.new('web', cam)
    sc.collection.objects.link(o)
    o.location = c * MM + back * 2.0
    o.rotation_euler = mathutils.Matrix((right, up, back)).transposed().to_euler()
    sc.camera = o


def lights():
    """a red room with a big soft light over the car's right shoulder and a small one low in front"""
    sc = bpy.context.scene
    wd = bpy.data.worlds.new('room')
    sc.world = wd
    wd.use_nodes = True
    bg = wd.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (*RED, 1)
    bg.inputs['Strength'].default_value = AMBIENT

    def area(loc, size, energy, target=(0, 0, -0.03), color=(1, 1, 1)):
        L = bpy.data.lights.new('area', 'AREA')
        L.shape, (L.size, L.size_y), L.energy, L.color = 'RECTANGLE', size, energy, color
        o = bpy.data.objects.new('area', L)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (mathutils.Vector(target) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        o.visible_camera = False
        return o
    area((-0.75, 0.55, 1.55), (0.9, 0.9), KEY)
    area((0.55, -1.35, 0.75), (1.1, 0.6), FILL)
    area((-1.1, -0.9, 0.5), (0.7, 0.5), SIDE)
    area((-0.25, -0.75, 0.02), (0.5, 0.12), LOW, target=(-0.08, -0.03, -0.05))     # low, to light the motor under the deck


KEY, FILL, SIDE, LOW, AMBIENT = (float(v) for v in opt('--light', '34,12,6,2.2,0.22').split(','))


EXPOSURE = 0.5                                                    # stops; brings the plastics level with the site's other pictures


def floor():
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0, 0, rc.MAN['ground_z'] * MM))
    f = bpy.context.active_object
    m = rc.principled('red_floor', RED, rough=0.9, spec=0.0)
    f.data.materials.append(m)
    return f


def shot(path, transparent, exr=False):
    sc = bpy.context.scene
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = 'OPEN_EXR' if exr else 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.color_depth = '16'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    return np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]


def main():
    sc = rc.reset()
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = EXPOSURE
    sc.cycles.adaptive_threshold = 0.02 if QUICK else 0.008
    if CROP:
        x0, y0, x1, y1 = (float(v) for v in CROP.split(','))
        sc.render.use_border = True
        sc.render.border_min_x, sc.render.border_max_x = x0 / 1400, x1 / 1400
        sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / 900, 1 - y0 / 900
    rc.build(rc.materials())
    if HIDE:
        rc.set_visible(HIDE, False)
    camera()
    lights()
    fl = floor()
    tmp = OUT[:-4]
    # 1. the car alone, with the red floor still throwing its colour up at it
    fl.visible_camera = False
    car = shot(tmp + '_car.png', True)
    if CROP:
        return
    # 2 and 3. the bare floor with and without the car's shadow; their ratio is the shadow
    fl.visible_camera = True
    objs = [o for g, os_ in rc.GROUP_OBJS.items() if g not in HIDE for o in os_]
    objs += [c for o in objs for c in o.children_recursive]
    for o in objs:
        o.visible_camera = False
    sc.cycles.samples = max(32, N // 2)
    shade = shot(tmp + '_shade.exr', False, True)
    for o in objs:
        o.hide_render = True
    bare = shot(tmp + '_bare.exr', False, True)
    lum = np.clip(shade[..., 0] / np.maximum(bare[..., 0], 1e-4), 0, 1)
    sh = np.clip((1 - lum) * 1.06 - 0.06, 0, 1) * 0.68             # open floor is fully clear; as deep as the site's other shadows
    h, w = sh.shape                                               # and it fades out before the picture's edge
    fade = lambda n: np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / (0.065 * w), 0, 1)      # noqa: E731
    ey, ex = fade(h), fade(w)
    sh *= (ey * ey * (3 - 2 * ey))[:, None] * (ex * ex * (3 - 2 * ex))[None, :]
    a = car[..., 3]
    out = np.zeros_like(car)
    alpha = a + (1 - a) * sh
    # Blender's PNG has straight colour. The shadow is black, so only the car's colour counts.
    out[..., :3] = car[..., :3] * (a / np.maximum(alpha, 1e-4))[..., None]
    out[..., 3] = alpha
    from PIL import Image
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(OUT)
    for s in ('_car.png', '_shade.exr', '_bare.exr'):
        os.remove(tmp + s)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
