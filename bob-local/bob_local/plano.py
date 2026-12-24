"""Blueprints: the model fills in pieces with a position and a size, and this file turns them into a Bob script. Nothing it writes can be a syntax error."""
import json, math, random, re
SHAPES = ['box', 'open_box', 'cylinder', 'cone', 'sphere', 'wheel', 'profile', 'roof', 'bar', 'ladder', 'sandbags', 'glass', 'hoop', 'rack', 'gun', 'guard']
LOOK = {'painted_metal': 'roughness=0.5,dirt=0.35,wear=0.4', 'bare_steel': 'metallic=0.9,roughness=0.42,dirt=0.4', 'rubber': 'roughness=0.9,dirt=0.4', 'glass': 'roughness=0.06,metallic=0.1', 'wood': 'roughness=0.8,shader="wood",dirt=0.5', 'zinc': 'metallic=0.7,roughness=0.5,shader="stripes",scale=6,dirt=0.6', 'plaster': 'roughness=0.92,dirt=0.7', 'concrete': 'roughness=0.9,shader="noise",dirt=0.5', 'fabric': 'roughness=0.95,dirt=0.3', 'plastic': 'roughness=0.45', 'light': 'emissive=(1,0.93,0.8),emission=1.5'}
AX = {'x': 0, 'y': 1, 'z': 2}
num = {'type': 'number'}; vec = {'type': 'array', 'items': num, 'minItems': 3, 'maxItems': 3}
# Ollama writes the fields of an answer in alphabetical order. The numbers make it decide what a piece is and where it goes before giving coordinates.
KEYS = {'1_name': 'name', '2_where': 'where', '3_shape': 'shape', '4_size': 'size', '5_at': 'at', '6_points': 'points', '7_axis': 'axis', '8_copies': 'copies', '9_material': 'material', 'color': 'color'}
PIECES = {'type': 'object', 'properties': {'pieces': {'type': 'array', 'minItems': 5, 'maxItems': 34, 'items': {'type': 'object', 'properties': {
    '1_name': {'type': 'string'}, '2_where': {'type': 'string'}, '3_shape': {'type': 'string', 'enum': SHAPES}, '4_size': vec, '5_at': vec, '6_points': {'type': 'array', 'minItems': 2, 'maxItems': 14, 'items': {'type': 'array', 'items': num, 'minItems': 2, 'maxItems': 3}},
    '7_axis': {'type': 'string', 'enum': ['x', 'y', 'z']}, '8_copies': {'type': 'string', 'enum': ['one', 'left_right', 'front_back', 'four_corners']}, '9_material': {'type': 'string', 'enum': list(LOOK)}, 'color': vec}, 'required': ['1_name', '2_where', '3_shape', '4_size', '5_at', '8_copies', '9_material', 'color']}}}, 'required': ['pieces']}


FIXES = json.loads(json.dumps(PIECES)); FIXES['properties']['pieces']['minItems'] = 1   # a correction may be a single piece


ADDS = json.loads(json.dumps(FIXES)); ADDS['properties']['pieces']['maxItems'] = 14; ADDS['properties']['remove'] = {'type': 'array', 'items': {'type': 'string'}}


def merge(old, new, locked=(), remove=()):
    """New pieces replace those of the same name; size zero removes one. Of a locked piece (from a ready blueprint) only the look can change."""
    by = {p['name']: p for p in old if p['name'] not in remove}
    for p in new:
        if p['name'] not in locked: by[p['name']] = p
        elif p['name'] in by: by[p['name']].update(material=p['material'], color=p['color'])
    return [p for p in by.values() if any(p['size'])]


def summary(pieces):
    """A blueprint in a few words: what is there and the room it takes. Cheaper than the whole JSON, and the model does not copy it back."""
    g = lambda v: ('%.2f' % v).rstrip('0').rstrip('.'); L = []
    for p in pieces: lo, hi = bounds(p); two = len(spots(p)) > 1; L.append('- %s (%s%s): x %s..%s, y %s..%s, z %s..%s' % (p['name'], p.get('where', ''), ', repeated at the other side' if two else '', *[g(v) for k in zip(lo, hi) for v in k]))
    return '\n'.join(L)


def read(a):
    """The model's fields -> ours. It gives the height of the bottom of each piece, which is easier to get right than the middle."""
    r = []
    for q in a['pieces']: p = {KEYS[k]: v for k, v in q.items() if k in KEYS}; p['name'] = re.sub(r'\W', '_', p['name'].lower()).strip('_')[:24]; p['center'] = [p['at'][0], p['at'][1], p['at'][2] + abs(p['size'][2]) / 2]; r.append(p)
    return r


def write(pieces):
    n = lambda v: [round(x, 3) + 0 for x in v]; return {'pieces': [{k: v for k, v in (('1_name', p['name']), ('2_where', p.get('where', '')), ('3_shape', p['shape']), ('4_size', n(p['size'])), ('5_at', n([*p['center'][:2], p['center'][2] - p['size'][2] / 2])), ('6_points', p.get('points')), ('7_axis', p.get('axis')), ('8_copies', p.get('copies', 'one')), ('9_material', p['material']), ('color', n(p['color']))) if v is not None} for p in pieces]}


GUIDE = '''You fill in blueprints for 3D objects: a JSON list of pieces. A program builds them exactly as you say.
AXES: x = right, y = forward (the FRONT of the object is at +y), z = up. Metres. The object stands on z=0 and its middle is x=0, y=0.
Each piece, in this order: 1_name; 2_where: in a few words, where it goes and what it touches; 3_shape; 4_size [x,y,z]: its full width, length and height; 5_at [x, y, bottom]: its middle in x and y, and the height of its BOTTOM; 8_copies; 9_material; color [r,g,b] from 0 to 1.
Work out 5_at for each piece from 2_where: every piece has its own place. Something on the ground has bottom 0. A piece on top of another has as bottom the other's bottom plus its height. The front end of an object of length L is at y = L/2, the back end at y = -L/2. Every piece must touch another one.
SHAPES
 box: solid with soft edges. Walls, doors, beams, bumpers, seats, tables.
 open_box: box with no lid and thin walls. Cargo beds, crates, boats without a pointed bow.
 cylinder, cone: set "7_axis": the direction it points. Drums, pipes, poles, barrels, headlights (axis y).
 sphere. wheel: tyre with metal rim, axle along x; size [width, diameter, diameter].
 profile: a side outline, for anything not square: car bodies, cabins, hoods, hulls, tails, wedges. Needs "6_points": [[y,z],...] from 0 to 1 inside its own size, y 0 = rear end, 1 = front end, z 0 = bottom, 1 = top. Go around the outline.
 roof: gable roof. ladder, sandbags (a wall of bags along x). glass: dark window pane; make it thin and let it stick out 0.01 from the wall.
 hoop: a bent tube like an upside-down U, across x: roll bars, frames over a bed. rack: a luggage rack or grating with rails. gun: a machine gun pointing to +y, its mount at the bottom. guard: bull bar of tubes.
 bar: a round bar through "6_points": [[x,y,z],...] in metres from the ground; 4_size[0] is its thickness. Roll bars, railings, frames, handles, antennas, weapon barrels.
COPIES: left_right repeats the piece at -x. front_back at -y. four_corners at all four. Use them for wheels, doors, mirrors, legs, lights.
COLOURS are dull in real life: olive (0.37,0.40,0.25), rubber (0.05,0.05,0.05), steel (0.35,0.35,0.34), wood (0.36,0.26,0.17), zinc (0.5,0.5,0.48), whitewash (0.75,0.72,0.65), glass (0.05,0.07,0.08).
Use 14 to 30 pieces. Big shapes first, then what makes it recognisable, then small details.'''
o = [.37, .4, .25]; k = [.05, .05, .05]; s = [.3, .3, .29]; w = [.36, .26, .17]
P = lambda n, sh, c, z, cp='one', m='painted_metal', col=o, **e: {'name': n, 'shape': sh, 'center': c, 'size': z, 'copies': cp, 'material': m, 'color': col, **e}
EXAMPLES = {
    'vehicle': ('a 1950s open army jeep, 1.6 wide, 3.4 long, 1.8 tall', [
        P('chassis', 'box', [0, 0, .48], [1.0, 3.2, .14], m='bare_steel', col=[.12, .12, .11]), P('wheels', 'wheel', [.66, 1.05, .37], [.22, .74, .74], 'four_corners', 'rubber', k), P('tub', 'open_box', [0, -.6, .8], [1.5, 1.95, .55]),
        P('hood', 'profile', [0, .95, .84], [1.15, 1.25, .5], points=[[0, 0], [1, 0], [1, .8], [.9, .92], [0, 1]]), P('fenders', 'profile', [.64, 1.05, .8], [.32, 1.2, .22], 'left_right', points=[[0, 0], [.12, .75], [.25, 1], [1, 1], [1, .7], [.35, .7], [.2, 0]]),
        P('grille', 'box', [0, 1.59, .82], [1.1, .05, .44]), P('slots', 'box', [.12, 1.62, .84], [.05, .02, .32], 'left_right', 'rubber', k), P('headlights', 'cylinder', [.38, 1.62, .9], [.18, .07, .18], 'left_right', 'light', [.9, .88, .8], axis='y'),
        P('front_bumper', 'box', [0, 1.66, .55], [1.5, .12, .18], m='bare_steel', col=s), P('windscreen_frame', 'bar', [0, .32, 1.3], [.05, .05, .5], points=[[-.7, .32, 1.05], [-.7, .22, 1.52], [.7, .22, 1.52], [.7, .32, 1.05]]), P('windscreen', 'glass', [0, .27, 1.29], [1.34, .02, .4], m='glass', col=[.05, .07, .08]),
        P('dashboard', 'box', [0, .22, 1.0], [1.4, .12, .2]), P('steering_wheel', 'cylinder', [-.35, -.02, 1.12], [.42, .04, .42], m='rubber', col=k, axis='y'), P('seats', 'box', [.36, -.45, .82], [.48, .48, .14], 'left_right', 'fabric', [.3, .28, .2]), P('seat_backs', 'box', [.36, -.72, 1.05], [.48, .1, .46], 'left_right', 'fabric', [.3, .28, .2]),
        P('spare_wheel', 'cylinder', [.3, -1.68, .95], [.7, .2, .7], m='rubber', col=k, axis='y'), P('fuel_can', 'box', [-.45, -1.66, .92], [.34, .16, .46]), P('roll_bar', 'bar', [0, -1.1, 1.4], [.06, .06, .8], m='bare_steel', col=s, points=[[-.68, -1.1, .95], [-.68, -1.1, 1.72], [.68, -1.1, 1.72], [.68, -1.1, .95]]), P('mirrors', 'box', [.82, .3, 1.22], [.14, .04, .2], 'left_right', 'bare_steel', s)]),
    'building': ('a small wooden guard hut with a porch, 3 wide, 4 long, 3.2 tall', [
        P('floor', 'box', [0, 0, .15], [3, 4, .3], m='wood', col=w), P('back_wall', 'box', [0, -1.92, 1.35], [2.9, .12, 2.15], m='plaster', col=[.75, .72, .65]), P('side_walls', 'box', [1.42, -.7, 1.35], [.12, 2.5, 2.15], 'left_right', 'plaster', [.75, .72, .65]), P('front_wall', 'box', [0, .5, 1.35], [2.9, .12, 2.15], m='plaster', col=[.75, .72, .65]),
        P('door', 'box', [-.6, .57, 1.25], [.85, .06, 1.95], m='wood', col=[.25, .17, .1]), P('window', 'glass', [.75, .57, 1.55], [.8, .04, .7], m='glass', col=[.05, .07, .08]), P('window_frame', 'bar', [.75, .58, 1.55], [.06, .06, .7], m='wood', col=w, points=[[.35, .58, 1.2], [.35, .58, 1.9], [1.15, .58, 1.9], [1.15, .58, 1.2], [.35, .58, 1.2]]),
        P('porch_posts', 'box', [1.35, 1.85, 1.35], [.12, .12, 2.1], 'left_right', 'wood', w), P('porch_beam', 'box', [0, 1.85, 2.42], [3, .14, .14], m='wood', col=w), P('roof', 'roof', [0, 0, 2.85], [3.7, 4.6, .8], m='zinc', col=[.5, .47, .43]), P('step', 'box', [-.6, 2.15, .08], [1, .35, .16], m='concrete', col=[.5, .5, .47]), P('bench', 'box', [.7, .85, .7], [1.2, .35, .06], m='wood', col=w), P('bench_legs', 'box', [.7, .85, .48], [1.0, .25, .4], m='wood', col=w), P('lamp', 'sphere', [-1.1, .66, 2.2], [.14, .14, .14], m='light', col=[1, .9, .7])]),
    'boat': ('a wooden rowing canoe with a small motor, 1.4 wide, 6 long, 1.2 tall', [
        P('hull_bottom', 'profile', [0, 0, .2], [1.0, 5.8, .4], m='wood', col=w, points=[[0, .3], [.08, 0], [.85, 0], [1, 1], [0, 1]]), P('hull_sides', 'profile', [.6, 0, .5], [.08, 6, .55], 'left_right', 'wood', w, points=[[0, 0], [.9, 0], [1, 1], [0, .85]]), P('bow', 'profile', [0, 2.7, .52], [1.15, .55, .6], m='wood', col=w, points=[[0, 0], [.3, 0], [1, 1], [0, 1]]), P('transom', 'box', [0, -2.94, .5], [1.2, .1, .5], m='wood', col=w),
        P('benches', 'box', [0, .9, .58], [1.2, .28, .05], 'front_back', 'wood', [.42, .31, .2]), P('motor', 'box', [0, -3.05, .85], [.3, .34, .4], m='plastic', col=[.08, .08, .09]), P('motor_leg', 'box', [0, -3.1, .4], [.1, .16, .7], m='bare_steel', col=s), P('fuel_tank', 'box', [.3, -2.4, .5], [.35, .45, .25], m='plastic', col=[.45, .1, .07]), P('rail', 'bar', [0, 0, .78], [.04, .04, .1], 'left_right', 'bare_steel', s, points=[[.6, -2.8, .76], [.6, 0, .8], [.55, 2.8, .84]])]),
    'prop': ('a field table with a radio, 1.2 wide, 0.7 long, 1.5 tall', [
        P('top', 'box', [0, 0, .74], [1.2, .7, .04], m='wood', col=w), P('legs', 'box', [.54, .3, .36], [.05, .05, .72], 'four_corners', 'bare_steel', s), P('braces', 'bar', [0, 0, .3], [.025, .025, .5], 'front_back', 'bare_steel', s, points=[[-.54, .3, .1], [.54, .3, .65]]), P('radio', 'box', [-.2, 0, .91], [.45, .32, .3]), P('radio_panel', 'box', [-.2, .165, .91], [.4, .02, .25], m='bare_steel', col=[.12, .12, .12]),
        P('knobs', 'cylinder', [-.08, .19, .85], [.05, .04, .05], m='plastic', col=k, axis='y'), P('dial', 'cylinder', [-.28, .185, .95], [.12, .03, .12], m='light', col=[.8, .8, .6], axis='y'), P('antenna', 'bar', [-.38, -.1, 1.2], [.012, .012, .5], m='bare_steel', col=s, points=[[-.38, -.1, 1.04], [-.4, -.12, 1.5]]), P('handset', 'box', [.25, .05, .79], [.07, .22, .06], m='plastic', col=k), P('papers', 'box', [.4, -.12, .765], [.21, .3, .012], m='plastic', col=[.8, .78, .7])])}
EXAMPLES['weapon'] = EXAMPLES['aircraft'] = EXAMPLES['prop']
WHERE = dict(l.split(': ') for l in """chassis: under the body, along the whole length
wheels: at the four corners, on the ground
tub: on the chassis, rear two thirds
hood: on the chassis, in front of the tub
fenders: over the front wheels, beside the hood
grille: front face of the hood
slots: on the grille
headlights: on the grille, left and right
front_bumper: front end of the chassis
windscreen_frame: across the tub, just behind the hood
windscreen: inside its frame
dashboard: across the tub, behind the windscreen
steering_wheel: on the dashboard, driver side
seats: inside the tub, behind the dashboard
seat_backs: at the back of the seats
spare_wheel: outside the back of the tub, right
fuel_can: outside the back of the tub, left
roll_bar: over the back of the tub, side to side
mirrors: sides of the windscreen frame
floor: on the ground, whole hut
back_wall: on the floor, rear edge
side_walls: on the floor, left and right
front_wall: on the floor, behind the porch
door: on the front wall, left
window: on the front wall, right
window_frame: around the window
porch_posts: on the floor, front corners
porch_beam: on top of the posts
roof: on top of walls and posts
step: on the ground, in front of the door side
bench: on its legs, against the front wall
bench_legs: on the floor, under the bench
lamp: on the front wall, high
hull_bottom: on the ground, whole length
hull_sides: outer edges of the bottom, left and right
bow: front end, closing the sides
transom: rear end, closing the sides
benches: across the hull, between the sides
motor: on the transom, outside
motor_leg: under the motor, behind the transom
fuel_tank: on the bottom, near the motor
rail: along the top of the sides
top: on the legs
legs: at the four corners, on the ground
braces: diagonals between front and back legs
radio: on the table, left
radio_panel: front face of the radio
knobs: on the panel, right
dial: on the panel, left
antenna: on top of the radio, rear corner
handset: on the table, beside the radio
papers: on the table, right""".splitlines())
for _, q in EXAMPLES.values():
    for v in q: v['where'] = WHERE[v['name']]
f = lambda v: ('%.4f' % v).rstrip('0').rstrip('.') if abs(v) > 5e-5 else '0'
fs = lambda v: ','.join(map(f, v))
clip = lambda v, a, b: max(a, min(b, float(v)))


def spots(p):
    x, y, z = p['center']; c = p.get('copies', 'one'); r = [(1, 1)]
    if c in ('left_right', 'four_corners'): r += [(-1, 1)]
    if c in ('front_back', 'four_corners'): r += [(a, -1) for a, _ in list(r)]
    return r if any(abs(v) > .01 for v in (x, y)) or p['shape'] == 'bar' else [(1, 1)]


def bounds(p):
    if p['shape'] == 'bar' and path(p): q = path(p); t = p['size'][0] / 2; return [min(v[i] for v in q) - t for i in range(3)], [max(v[i] for v in q) + t for i in range(3)]
    return [c - z / 2 for c, z in zip(p['center'], p['size'])], [c + z / 2 for c, z in zip(p['center'], p['size'])]


def path(p): L = [q for q in p.get('points') or [] if len(q) == 3]; return [q for i, q in enumerate(L) if i == 0 or math.dist(q, L[i - 1]) > 1e-3]


def tidy(pieces):
    """Repair what can be repaired without asking: signs, zero sizes, repeated names, missing data."""
    r = []; seen = set()
    for p in pieces:
        p = dict(p); n = re.sub(r'\W', '_', p['name'].lower()).strip('_')[:24] or 'piece'; n = n if n[0].isalpha() else 'p' + n
        while n in seen: n += 'b'
        seen.add(n); p['name'] = n; p['size'] = [max(abs(v), .008) for v in p['size']]; p['color'] = [clip(v / 255 if max(p['color']) > 1.01 else v, 0, 1) for v in p['color']]
        if p['shape'] == 'bar' and len(path(p)) < 2: p['shape'] = 'cylinder' if max(p['size']) > 0 else 'box'; p['axis'] = 'xyz'[p['size'].index(max(p['size']))]
        if p['shape'] == 'profile' and len([q for q in p.get('points') or [] if len(q) >= 2]) < 3: p['shape'] = 'box'
        if p['shape'] == 'wheel': d = max(p['size'][1:]); p['size'] = [min(p['size'][0], d * .6), d, d]
        r.append(p)
    return r


def crosses(q):
    """Does the outline cut itself?"""
    n = len(q); t = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return any(t(q[i], q[(i + 1) % n], q[j]) * t(q[i], q[(i + 1) % n], q[(j + 1) % n]) < 0 and t(q[j], q[(j + 1) % n], q[i]) * t(q[j], q[(j + 1) % n], q[(i + 1) % n]) < 0 for i in range(n) for j in range(i + 2, n) if (j + 1) % n != i)


def bob(p):
    """One piece as Bob statements: [(name, shape, material)]."""
    x, y, z = p['size']; sh = p['shape']; m = min(x, y, z); look = LOOK[p['material']]; col = p['color']; ax = p.get('axis') or 'xyz'[p['size'].index(max(p['size']))]; r = min(m * .28, .035); soft = ' | bevel(all,%s,segs=2)' % f(r) if m > .02 else ''; e = None
    if sh == 'open_box' and m > .12: t = min(.05, m * .2); e = 'box(%s) | cut(box(%s,z0=%s))%s' % (fs((x, y, z)), fs((x - 2 * t, y - 2 * t, z * 2)), f(t - z / 2), '')
    elif sh in ('cylinder', 'cone'): i = AX[ax]; o2 = [v for j, v in enumerate((x, y, z)) if j != i]; k = ('cyl(0.5,1,segs=32)' if sh == 'cylinder' else 'cone(0.5,0.02,1,segs=32)'); turn = {'x': ' | rot(0,90,0)', 'y': ' | rot(-90,0,0)', 'z': ''}[ax]; e = k + (' | bevel(all,0.03,segs=2)' if sh == 'cylinder' and min(x, y, z) > .1 else '') + turn + ' | scale(%s)' % fs((x, y, z))
    elif sh == 'sphere': e = 'icosphere(0.5,3) | scale(%s)' % fs((x, y, z))
    elif sh == 'wheel': return [(p['name'], 'wheel(%s,%s)' % (f(y / 2), f(x)), col, look), (p['name'] + '_rims', 'rim(%s,%s)' % (f(y / 2), f(x)), [.3, .31, .27], LOOK['bare_steel'])]
    elif sh == 'profile':
        q = []
        for v in p['points']:
            v = (clip(v[0], 0, 1), clip(v[1], 0, 1))
            if not q or math.dist(v, q[-1]) > .004: q.append(v)
        if len(q) > 3 and math.dist(q[0], q[-1]) < .004: q.pop()
        if crosses(q): c = [sum(v[i] for v in q) / len(q) for i in (0, 1)]; q.sort(key=lambda v: math.atan2(v[1] - c[1], v[0] - c[0]))
        area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))) / 2
        if len(q) >= 3 and area > .02: e = 'side([%s],%s)' % (','.join('(%s)' % fs(((v[0] - .5) * y, (v[1] - .5) * z)) for v in q), f(x))
    elif sh == 'roof' and z > .12 and min(x, y) > .3: e = 'gable(%s) | move(0,0,%s)' % (fs((x, y, max(z - .07, .05))), f(-z / 2))
    elif sh == 'ladder': e = 'ladder(%s,%s) | move(0,0,%s)' % (f(max(z, .6)), f(clip(x, .3, .7)), f(-z / 2))
    elif sh == 'sandbags': n = max(1, round(x / .49)); rows = max(1, round((z - .02) / .145)); e = 'sandbags(%d,%d) | move(%s)' % (n, rows, fs((-(n - 1) * .245, 0, -z / 2)))
    elif sh == 'hoop': e = 'hoop(%s,%s,%s) | move(0,0,%s)%s' % (f(max(x, y, .3)), f(max(z, .15)), f(clip(min(x, y) / 2, .015, .04)), f(-z / 2), ' | rot(0,0,90)' if y > x else '')
    elif sh == 'rack': e = 'rack(%s,%s,%s) | move(0,0,%s)' % (f(max(x, .2)), f(max(y, .2)), f(max(z, .04)), f(-z / 2))
    elif sh == 'guard': e = 'guard(%s,%s) | move(0,0,%s)' % (f(max(x, .5)), f(max(z, .25)), f(-z / 2))
    elif sh == 'gun': e = 'gun(%s,%s) | move(0,0,%s)' % (f(max(y, .5)), f(clip(z, .12, .35)), f(-z / 2))
    elif sh == 'bar': t = max(p['size'][0], .006) / 2; q = path(p); return [(p['name'], 'tube([%s],%s,segs=10)' % (','.join('(%s)' % fs([a - b for a, b in zip(v, p['center'])]) for v in q), f(t)), col, look)]
    if sh == 'glass': look = LOOK['glass']
    return [(p['name'], e or 'box(%s)%s' % (fs((x, y, z)), soft), col, look)]


def script(pieces, pre='', places=None):
    """places: [(x,y,z,turn)] puts copies of the whole object in a scene; None leaves it at the origin."""
    L = []; pieces = [dict(p, name=pre + p['name']) for p in pieces]
    for p in pieces:
        for name, e, col, look in bob(p):
            S = spots(p); c = p['center']; mv = lambda a, b: ' | move(%s)' % fs((c[0] * a, c[1] * b, c[2]))
            def flip(a, b): return (' | scale(%d,%d,1)' % (a, b) if (a, b) != (1, 1) and p['shape'] in ('bar', 'profile') else '') + mv(a, b)
            if len(S) == 1: q = e + mv(1, 1)
            else: L.append('_%s = %s' % (name, e)); q = 'join(_%s%s, [%s])' % (name, flip(*S[0]), ', '.join('_%s%s' % (name, flip(*k)) for k in S[1:]))
            L.append('%s%s = %s | mat("%s_%s", color=(%s), %s)' % ('_o_' if places else '', name, q, name, p['material'], fs(col), look))
            for i, (a, b, h, turn) in enumerate(places or []): L.append('%s_%d = _o_%s | rot(0,0,%s) | move(%s)' % (name, i + 1, name, f(turn), fs((a, b, h))))
    return '\n'.join(L) + '\n'


def snap(pieces):
    """Last resort for small mistakes: slide each floating piece until it touches the rest."""
    for _ in range(25):
        t = [re.match(r'"(\w+)" floats: it is ([\d.]+) m away from "(\w+)" along (.)', n) for n in notes(pieces, [0, 0, 0], 99)[0]]; t = [m for m in t if m and float(m.group(2)) < .6]
        if not t: break
        m = min(t, key=lambda m: float(m.group(2))); by = {p['name']: p for p in pieces}; p, q = by[m.group(1)], by[m.group(3)]; i = AX[m.group(4)]; (a, b), (c, d) = bounds(p), bounds(q)
        up = (a[i] + b[i]) < (c[i] + d[i]); v = (float(m.group(2)) + .012) * (1 if up else -1); p['center'][i] += v
        if p['shape'] == 'bar': p['points'] = [[x + v * (j == i) for j, x in enumerate(k)] for k in path(p)]
    return pieces


def notes(pieces, size, most=9, locked=()):
    """What a person would say on seeing it: floating pieces, wrong overall size, under the ground."""
    B = []
    for p in pieces:
        lo, hi = bounds(p)
        for a, b in spots(p): B.append((p['name'], [min(lo[0] * a, hi[0] * a), min(lo[1] * b, hi[1] * b), lo[2]], [max(lo[0] * a, hi[0] * a), max(lo[1] * b, hi[1] * b), hi[2]]))
    n = []; near = lambda p, q: all(p[1][i] <= q[2][i] + .03 and q[1][i] <= p[2][i] + .03 for i in range(3)); grupo = {i for i in range(len(B)) if B[i][1][2] < .06} or {0}; cola = list(grupo)
    while cola:
        i = cola.pop()
        for j in range(len(B)):
            if j not in grupo and near(B[i], B[j]): grupo.add(j); cola.append(j)
    for i in range(len(B)):
        if i in grupo or any(B[i][0] in t for t in n): continue
        best = min((max(max(B[i][1][a] - B[j][2][a], B[j][1][a] - B[i][2][a]) for a in range(3)), j) for j in grupo); a = max(range(3), key=lambda a: max(B[i][1][a] - B[best[1]][2][a], B[best[1]][1][a] - B[i][2][a])); n.append('"%s" floats: it is %.2f m away from "%s" along %s. Move it or make it longer.' % (B[i][0], best[0], B[best[1]][0], 'xyz'[a]))
    spot = {}
    for p in [p for p in pieces if p['name'] not in locked]: spot.setdefault((*(round(v, 2) for v in p['center'][:2]), round(p['center'][2] * 4) / 4) if any(abs(v) > .01 for v in p['center'][:2]) else None, []).append(p['name'])
    for k, v in spot.items():
        if k and len(v) > 4: n.insert(0, 'These pieces are all inside each other at x=%.2f y=%.2f z=%.2f: %s. Give each one its own place.' % (*k, ', '.join(v[:12])))
    for p in pieces:   # confundir alto con grosor: paredes de 10 cm
        if p['shape'] == 'open_box' and p['name'] not in locked and p['size'][2] < .16 * min(p['size'][:2]) and min(p['size'][:2]) > .6 and not re.search('floor|tray|lid', p['name']): n.insert(0, '"%s" is only %.2f m tall, a flat tray. The walls of an open_box are thin by themselves: 4_size is its whole width, length and HEIGHT.' % (p['name'], p['size'][2]))
    lo = [min(b[1][i] for b in B) for i in range(3)]; hi = [max(b[2][i] for b in B) for i in range(3)]
    if lo[2] < -.05: n.append('"%s" goes %.2f m under the ground.' % (min(B, key=lambda b: b[1][2])[0], -lo[2]))
    if lo[2] > .05: n.append('Nothing touches the ground: the lowest point is at z=%.2f.' % lo[2])
    for i, a in enumerate(('wide (x)', 'long (y)', 'tall (z)')):
        v = hi[i] - lo[i]
        if size[i] > .3 and not (.6 if locked else .7) <= v / size[i] <= (1 + 2 / size[i] if locked else 1.45): n.append('It measures %.2f m %s and it should be about %.2f. %s' % (v, a, size[i], 'The piece that sticks out most is "%s", from %.2f to %.2f.' % (lambda b: (b[0], b[1][i], b[2][i]))(max(B, key=lambda b: max(b[2][i] - size[i] * (1 if i == 2 else .5), -size[i] * (0 if i == 2 else .5) - b[1][i]))) if v > size[i] else 'Make its main pieces bigger.'))
    return n[:most], lo, hi


GROUND = {'mud': ((.33, .24, .16), (.24, .18, .12)), 'grass': ((.24, .31, .13), (.34, .31, .17)), 'sand': ((.62, .52, .37), (.52, .43, .3)), 'asphalt': ((.17, .17, .17), (.24, .23, .22)), 'gravel': ((.45, .42, .38), (.33, .31, .28)), 'snow': ((.85, .87, .9), (.72, .75, .8))}
LAND = {'type': 'object', 'properties': {'ground': {'type': 'string', 'enum': list(GROUND)}, 'relief': {'type': 'string', 'enum': ['flat', 'hills', 'mountains']}, 'water': {'type': 'string', 'enum': ['none', 'river_behind', 'sea_behind']}, 'road': {'type': 'string', 'enum': ['none', 'toward_the_back', 'left_to_right']}, 'plants': {'type': 'string', 'enum': ['none', 'few_trees', 'jungle', 'palms']}, 'time': {'type': 'string', 'enum': ['dawn', 'day', 'overcast', 'sunset']}}, 'required': ['ground', 'relief', 'water', 'road', 'plants', 'time']}


WILD = {}


def around(kinds, L, boxes, water_y):
    """Places for everything the model wants around the main things: {name: [(x, y, 0, turn, height)]}. It chooses what and how; this only keeps things from standing on each other, on the road, in the water or in front of the camera."""
    R = random.Random(4); X0, Y0, X1, Y1 = (fn(q[i] for q in boxes) for i, fn in enumerate((min, min, max, max))); cx = (X0 + X1) / 2; road = L['road']; yr = Y0 - 4; wet = L['water'] != 'none'; end = water_y - 3 if wet else 110; out = {}; used = []
    def free(x, y, r):
        if any(q[0] - r < x < q[2] + r and q[1] - r < y < q[3] + r for q in boxes) or (y < Y1 and abs(x - cx) < (X1 - X0) / 2 + r + 1 + (Y1 - y) * .1) or (wet and y > water_y - 2 - r): return False
        if (road == 'toward_the_back' and abs(x) < 2.6 + r) or (road == 'left_to_right' and abs(y - yr) < 2.8 + r): return False
        return not any((x - u) ** 2 + (y - v) ** 2 < (r + s) ** 2 for u, v, s in used)
    def put(k, x, y, turn, r, h):
        if free(x, y, r): used.append((x, y, r)); out[k['name']].append((round(x, 2), round(y, 2), 0, turn % 360, round(h, 2)))
    for k in kinds: out[k['name']] = []
    rows = [k for k in kinds if k['how'] == 'city_blocks']; side = 6.2 if road == 'toward_the_back' else 0
    if rows:   # wall to wall on both sides of the street, or a front behind the scene when there is no street towards the back
        for row in range(3):
            for s in ((-1, 1) if side else (1,)):
                t = -14. if side else -70.
                while t < (end if side else 70):
                    k = R.choice(rows); w, l, h = k['size']; a = t + w / 2; d = row * (l + 7) + l / 2; h2 = h * R.uniform(.8, 1.25) * (1 + .25 * row); q = (s * (side + d), a, 90 if s > 0 else -90) if side else (a, Y1 + 6 + d, 180); used_before = len(used)
                    if free(q[0], q[1], .5): used.append((q[0], q[1], min(w, l) * .45)); out[k['name']].append((round(q[0], 2), round(q[1], 2), 0, q[2] % 360, round(h2, 2)))
                    t += w * h2 / h + R.uniform(.05, .6)
    for i, k in enumerate(sorted((k for k in kinds if k['how'] != 'city_blocks'), key=lambda k: k['how'] != 'along_road')):
        w, l, h = k['size']; r = max(w, l) * (.22 if k['kind'] == 'plant' else .5); many = {'few': 0, 'some': 1, 'many': 2}[k['many']]
        if k['how'] == 'along_road' and road != 'none':
            step = max((20, 11, 6)[many], max(w, l) * 1.2); t = (-12. if road == 'toward_the_back' else -60.) + step * (i * .4 % 1)   # each kind starts further on, or lamps and trees want the same spot
            while t < (min(end, 100) if road == 'toward_the_back' else 60):
                for s in (-1, 1):
                    if road == 'toward_the_back': put(k, s * (2.8 + r), t + R.uniform(-.1, .1) * step, 90 if s > 0 else -90, r, h)
                    elif s > 0: put(k, t, yr + 3 + r, 180, r, h)
                t += step
        elif k['how'] == 'far_behind':
            for i in range((5, 10, 18)[many]): put(k, R.uniform(-85, 85), R.uniform(55, 100), 180 + R.uniform(-25, 25), r, h * R.uniform(.8, 1.3))
        else:
            n = (12, 50, 170)[many]; deep = min(end, Y1 + 60)
            for _ in range(n * 12):
                if len(out[k['name']]) >= n: break
                near = R.random() ** 1.6; put(k, R.uniform(X0 - 12 - 38 * near, X1 + 12 + 38 * near), Y0 - 3 + (deep - Y0 + 3) * near, R.randrange(360), r, h * R.uniform(.7, 1.3))
    return out


def land(L, boxes, water_y):
    """The whole background from six choices. boxes: footprints (x0,y0,x1,y1) to keep free. Leaves in WILD where every tree and bush went."""
    WILD.clear()
    R = random.Random(4); a, b = GROUND[L['ground']]; g = lambda n, e, c, d, x='roughness=0.95,shader="noise",scale=0.6,dirt=0.3': '%s = %s | mat("%s", color=(%s), color2=(%s), %s)' % (n, e, n, fs(c), fs(d), x); T = []; wide = 260 if L['water'] == 'sea_behind' else 26; wet = L['water'] != 'none'
    if wet: T += [g('land_ground', 'box(500,%s,2,z0=-2) | move(0,%s,0)' % (f(water_y + 200), f((water_y - 200) / 2)), a, b), g('land_bed', 'box(500,%s,1,z0=-2.4) | move(0,%s,0)' % (f(wide + 4), f(water_y + wide / 2)), b, a), 'land_water = box(500,%s,1.3,z0=-1.7) | move(0,%s,0) | mat("land_water", color=(%s), roughness=0.07, metallic=0.1, shader="ripple", scale=2, bump=3)' % (f(wide + 1), f(water_y + wide / 2), '.33,.26,.17' if wide < 100 else '.12,.25,.3')]
    else: T.append(g('land_ground', 'box(500,500,2,z0=-2) | move(0,60,0)', a, b))
    far = water_y + wide if wet else 40
    if wet and wide < 100: T.append(g('land_far', 'box(500,220,2,z0=-2) | move(0,%s,0)' % f(far + 110), GROUND['grass'][0], GROUND['grass'][1]))
    if L['relief'] != 'flat' and wide < 100:
        h = 75 if L['relief'] == 'mountains' else 22
        for i, (x, y, s, q) in enumerate(((-120, far + 150, 1, 3), (110, far + 165, 1.15, 8), (0, far + 240, 1.6, 12))): T.append('land_hill%d = terrain(260,200,%s,res=96,seed=%d,octaves=6,falloff=0.35,ridged=%s) | move(%s,%s,-1) | mat("land_hill", color=(.13,.2,.09), color2=(.2,.24,.13), roughness=0.95, shader="noise", scale=0.1)' % (i, f(h * s), q, 'false', x, f(y)))
    if L['road'] == 'toward_the_back': y1 = water_y - 2 if wet else 120; T.append(g('land_road', 'box(4.6,%s,0.03,z0=-0.02) | move(0,%s,0)' % (f(y1 + 60), f((y1 - 60) / 2)), (.4, .3, .21), (.27, .2, .14)))
    if L['road'] == 'left_to_right': y0 = min(q[1] for q in boxes) - 4; T.append(g('land_road', 'box(300,5,0.03,z0=-0.02) | move(0,%s,0)' % f(y0), (.4, .3, .21), (.27, .2, .14)))
    n = {'none': 0, 'few_trees': 16, 'palms': 34, 'jungle': 150}[L['plants']]; X0, Y0, X1, Y1 = (fn(q[i] for q in boxes) for i, fn in enumerate((min, min, max, max))); cx = (X0 + X1) / 2; reach = max(X1 - X0, Y1 - Y0); at = []
    for _ in range(n * 30):
        if len(at) >= n: break
        x = R.uniform(X0 - 45, X1 + 45); y = R.uniform(Y0 - 4, (far + 40 if wide < 100 else water_y))
        if any(q[0] - 2.5 < x < q[2] + 2.5 and q[1] - 2.5 < y < q[3] + 2.5 for q in boxes) or (L['road'] == 'toward_the_back' and abs(x) < 4.5) or (L['road'] == 'left_to_right' and abs(y - Y0 + 4) < 4.5) or (wet and water_y - 1.5 < y < water_y + wide + 2) or (y < Y1 and abs(x - cx) < (X1 - X0) / 2 + 2 + (Y1 - y) * .1) or any((x - u) ** 2 + (y - v) ** 2 < 5 for u, v, *_ in at): continue
        at.append((x, y, R.uniform(5, 11), R.randrange(4)))
    WILD['tree'] = [(x, y, 0, int(x * 37) % 360, h) for x, y, h, _ in at]
    if at:
        palm = L['plants'] == 'palms'; top = 'fronds' if palm else 'crown'; T += ['_lt%d = trunk(1,%d)' % (i, i) for i in range(4)] + ['_lc%d = %s(1,%d)' % (i, top, i) for i in range(4)]; J = lambda k: 'join(%s, [%s])' % (J1(k, at[0]), ', '.join(J1(k, q) for q in at[1:])); J1 = lambda k, q: '_l%s%d|rot(0,0,%d)|scale(%s)|move(%s,%s,0)' % (k, q[3], int(q[0] * 37) % 360, f(q[2]), f(q[0]), f(q[1]))
        T += ['land_trunks = %s | mat("land_trunks", color=(.24,.18,.12), roughness=0.95, dirt=0.4)' % J('t'), 'land_leaves = %s | mat("land_leaves", color=(.11,.2,.06), color2=(.2,.29,.1), shader="noise", scale=0.8, roughness=0.75)' % J('c')]
        if L['plants'] == 'jungle': B = [(R.uniform(X0 - 30, X1 + 30), R.uniform(Y0 - 3, Y1 + 14), R.uniform(.5, 1.2)) for _ in range(170)]; B = [q for q in B if not any(v[0] - .9 < q[0] < v[2] + .9 and v[1] - .9 < q[1] < v[3] + .9 for v in boxes) and not (L['road'] != 'none' and abs(q[0]) < 3.4) and not (wet and q[1] > water_y - 1) and not (q[1] < Y1 and abs(q[0] - cx) < (X1 - X0) / 2 + .8)]; WILD['bush'] = [(x, y, 0, int(x * 53) % 360, h * 1.3) for x, y, h in B]; T.append('land_bushes = join(rock(0.1)|move(0,0,-1), [_lc%d|move(0,0,-0.72)|scale(%s)|move(%s,%s,0) for z in (0,)]%s) | mat("land_bushes", color=(.13,.23,.07), color2=(.24,.33,.12), shader="noise", scale=1.5, roughness=0.8)' % (0, f(2.2), f(X0 - 4), f(Y1), '+[%s]' % ', '.join('_lc%d|move(0,0,-0.72)|scale(%s)|move(%s,%s,0)' % (i % 4, f(q[2] * 2.4), f(q[0]), f(q[1])) for i, q in enumerate(B)) if B else ''))
    T.append({'dawn': 'world(physical=5, sun=(-0.8,-0.35,0.28), fog=0.0035, fog_height=25)', 'day': 'world(physical=2.5, sun=(-0.5,-0.6,0.8))', 'overcast': 'world(top=(.62,.67,.72), horizon=(.82,.84,.85), bottom=(.4,.4,.38), strength=1.1, sun=(-0.4,-0.6,0.8), sun_strength=0.7, sun_size=25, fog=0.004, fog_height=30)', 'sunset': 'world(physical=4, sun=(0.85,-0.3,0.2), fog=0.002, fog_height=25)'}[L['time']]); return T
