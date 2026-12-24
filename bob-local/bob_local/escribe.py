"""A local model writes Bob itself: guide + example -> script -> Bob builds it -> it gets the errors, the measures and pictures of its own work, and corrects.
py escribe.py <ollama model> <folder> "<what>" [<width> <length> <height>] [--turns 4] [--eyes 1] [--web 0]
Writes object.pipe, object.glb, turnN_*.png and report.json. While it works, live.txt has what the model is typing and live.json what is happening: en_vivo.py shows both."""
RAIZ = __import__('os').path.abspath(__file__).replace('\\', '/').rsplit('/', 3)[0]
import base64, json, os, re, sys, time, urllib.error, urllib.request as u
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, (RAIZ + '/app')]; import plano, idiomas; from forja3d import engine
rd = lambda n: open(os.path.join(H, n), encoding='utf-8').read().strip(); KIT = rd('kit.pipe')
GUIDE = rd('guia_bob.md').replace('{spec}', rd('spec_bob.txt').split('\nExample:')[0]).replace('{ejemplo}', rd('ejemplo_jeep.pipe'))

LOOK = '''You inspect a 3D model. You get pictures of it (from the front right, from the back left, from the right side) and a list of where each part is.
Compare it with the real thing. Ask yourself: how is the length of the real one divided from front to back, and does each piece have that length here? Is something missing, hidden, too flat, too thin, or in the wrong place? Is anything open that should be closed?
Answer with at most five lines, the most important first, and no code. Each line: what is wrong -> the part and its new x, y and z range in metres. Ranges must agree with each other: if one part needs room, say which other part gets shorter.
Example for a chair: "the backrest is only 0.03 tall -> backrest: z 0.45 to 0.95, y -0.22 to -0.18; seat ends at y -0.18".
If it already looks like the real thing, answer only LOOKS RIGHT.'''

PLAN = '''Before anyone draws it, plan: %s
%s
List its main bodies (2 to 6 of them), one per line, nothing else:
name: x <left> to <right>, y <front> to <back>, z <bottom> to <top>
A body is a different real piece that anyone would point at and name. Never cut one piece into slices. Think of a photograph of the real one: what stands on top of something begins at the z where the other ends; what stands behind something begins at the y where the other ends; what is separate leaves a gap. Together they fill the whole size. Everything the request names is there, with its supports. Wheels, glass and small parts do not go here.
After them, one last line with the 6 to 12 parts anyone would miss if they were not there, the biggest first, including what closes it on top and what you see through:
MUST SEE: part, part, part'''
FIX = {'type': 'object', 'properties': {'changes': {'type': 'array', 'minItems': 1, 'maxItems': 10, 'items': {'type': 'object', 'properties': {'a_problem': {'type': 'string'}, 'b_line': {'type': 'string'}}, 'required': ['a_problem', 'b_line']}}}, 'required': ['changes']}   # asked for free text, the model copies its whole script and changes nothing
HINTS = ((r"unknown function '(enumerate|map|sorted|list|dict|append)'", 'Bob does not have it: use range or write the numbers yourself, like [box(1, 1, 1) | move(0, 0, 0.3 * i) for i in range(4)].'), (r"to a name and a number", 'x, y and z are names of axes, never numbers. For copies use another letter inside brackets: [part | move(s * 0.5, 0, 0) for s in (-1, 1)].'), (r"unknown name", 'That name was never defined: write its own line first, or take it out of this one.'))
SAME = '\nAfter those lines write a line with only === and then the same lines again in %s, for the person who is watching.'


def put(D, name, x):
    with open(os.path.join(D, name + '.tmp'), 'w', encoding='utf-8', newline='\n') as f: f.write(x)
    try: os.replace(os.path.join(D, name + '.tmp'), os.path.join(D, name))
    except PermissionError: pass   # the window is reading it: the next one will do


def ask(model, M, D, most=4500, heat=.3, seed=7, form=None):
    b = {'model': model, 'messages': M, 'stream': True, 'keep_alive': '10m', 'think': False, 'options': {'num_ctx': 12288, 'num_predict': most, 'temperature': heat, 'seed': seed}, **({'format': form} if form else {})}
    while True:
        try:
            t = ''; last = 0; mute = 0
            for l in u.urlopen(u.Request('http://127.0.0.1:11434/api/chat', json.dumps(b).encode(), {'Content-Type': 'application/json'}), timeout=900):
                d = json.loads(l); t += d.get('message', {}).get('content', ''); mute += bool(d.get('message', {}).get('thinking'))
                if d.get('error'): raise SystemExit('Ollama: ' + d['error'][:300])
                if d.get('done') or time.time() - last > .25: put(D, 'live.txt', t); last = time.time()
                if d.get('done') and mute and most > 100 and not t.strip(): raise SystemExit('%s spent its whole answer thinking and wrote nothing: choose a model that answers directly' % model)
                if d.get('done'): d['message'] = {'content': t}; return d
            raise SystemExit('Ollama closed in the middle of the answer: usually not enough memory')
        except urllib.error.HTTPError as e:
            m = e.read().decode('utf-8', 'replace')
            if 'think' in b and 'think' in m: b.pop('think'); continue
            raise SystemExit('Ollama: ' + m[:300])


def fence(t):
    t = re.sub(r'<think>.*?</think>', '', t, flags=re.S); m = re.findall(r'```\w*\s*\n(.*?)(?:```|\Z)', t, re.S); return '\n'.join(map(apart, (max(m, key=len) if m else t).strip().split('\n')))


def apart(l):
    """`a, b = 1, f(2, 3)` in two lines. Models write it because Python has it; Bob does not, and they waste whole rounds on it."""
    m = re.match(r'(\w+(?:\s*,\s*\w+)+)\s*=(?!=)\s*([^#]+)', l)
    if not m: return l
    V = ['']; deep = 0
    for x in m.group(2).strip():
        deep += (x in '([{') - (x in ')]}')
        if x == ',' and not deep: V.append('')
        else: V[-1] += x
    N = re.split(r'\s*,\s*', m.group(1)); return '\n'.join('%s = %s' % (n, v.strip()) for n, v in zip(N, V)) if len(N) == len(V) else l


def changes(t):
    """The lines of an answer in FIX form; if it was cut short, the complete ones."""
    try: L = [c['b_line'] for c in json.loads(t)['changes']]
    except (ValueError, KeyError, TypeError): L = [json.loads('"%s"' % x) for x in re.findall(r'"b_line"\s*:\s*"((?:[^"\\]|\\.)*)"', t)]
    return '\n'.join(x for x in map(fence, L) if re.match(r'\w+\s*=(?!=)', x))


def code(t):
    P = dict(re.findall(r'^(\w+)\s*=\s*(mat\(.*\))\s*(?:#.*)?$', t, re.M))   # models keep paints in variables; Bob only takes mat() after a |
    t = re.sub(r'^(\w+)\s*=\s*mat\(.*\n?', '', t, flags=re.M)
    for k, v in P.items(): t = re.sub(r'\|\s*(?:mat\(\s*%s\s*\)|%s\b(?!\s*\())' % (k, k), lambda m, v=v: '| ' + v, t)
    return '\n'.join(l for l in t.strip().split('\n') if not re.match(r'\s*(world|camera|render|light|photo)\(', l))   # the program adds those


def merge(old, new):
    """Puts the changed lines into the script: a known name is replaced where it was, a new one goes before its first use or at the end, and `name = none` removes it."""
    cut = lambda t: [(m.group(1) if (m := re.match(r'(\w+)\s*=(?!=)', x)) else '', x.strip('\n')) for x in re.split(r'(?m)^(?=\w+\s*=(?!=))', t) if x.strip()]; L = cut(old); at = lambda n: next((i for i, (k, _) in enumerate(L) if k == n), None)
    for n, x in cut(new):
        i = at(n) if n else None
        if not n: continue
        if re.fullmatch(r'\w+\s*=\s*(none|None|null|removed?)\s*(#.*)?', x.strip()): i is not None and L.pop(i); continue
        if i is not None: L[i] = (n, x)
        else: L.insert(next((k for k, (_, y) in enumerate(L) if re.search(r'\b%s\b' % n, y)), len(L)), (n, x))
    return '\n'.join(x for _, x in L)


def build(D, text, size):
    """Bob's verdict: (report, notes). Floating parts and wrong measures come from the box of each part."""
    with open(os.path.join(D, 'object.pipe'), 'w', encoding='utf-8', newline='\n') as f: f.write(KIT + '\n' + text + '\n')
    k = engine.run(D, 'eval', '--json', '--scene', '--out', 'object.glb', 'object.pipe')
    if not k.get('ok'):
        e = k.get('error') or 'Bob failed'; m = re.search(r'line (\d+)', e); n = int(m.group(1)) - KIT.count('\n') - 2 if m else -1; L = text.split('\n'); return k, ['Bob stopped: %s%s' % (re.sub(r'line \d+ ?', '', e, count=1), '\nin your line: ' + L[n] if 0 <= n < len(L) else '')]
    q = [{'name': a, 'shape': 'box', 'copies': 'one', 'center': [(x + y) / 2 for x, y in zip(b['bbox_min'], b['bbox_max'])], 'size': [y - x for x, y in zip(b['bbox_min'], b['bbox_max'])]} for a, b in k['parts'].items() if b.get('bbox_min')]
    if not q: return {**k, 'ok': False}, ['Bob built nothing solid. Every part needs its own line, name = shape | move(...) | mat(...), outside of any function.']
    return k, buried(k['parts']) + plano.notes(q, size)[0]


def table(P):
    """Where every part ended up. Without it the model sees that the hood is missing, but not that its own hood is 0.07 long."""
    return '\n'.join('%s: ' % n + ', '.join('%s %.2f to %.2f' % (a, b['bbox_min'][i], b['bbox_max'][i]) for i, a in enumerate('xyz')) for n, b in P.items() if b.get('bbox_min'))


def buried(P):
    """Parts completely inside another solid one: nobody can see them."""
    B = {n: b for n, b in P.items() if b.get('bbox_min')}; r = []
    for n, b in B.items():
        for m, q in B.items():
            v = 1
            for i in range(3): v *= q['bbox_max'][i] - q['bbox_min'][i]
            if m != n and v and (q.get('volume') or 0) / v > .8 and all(q['bbox_min'][i] - .001 <= b['bbox_min'][i] and b['bbox_max'][i] <= q['bbox_max'][i] + .001 for i in range(3)): r.append('%s is buried inside %s: nothing of it can be seen' % (n, m)); break
    return r


def look(D, size, i):
    r = []; L = max(size[1], size[0], size[2] * 1.3) * 1.15; t = open(os.path.join(D, 'object.pipe'), encoding='utf-8').read()
    for j, (a, b, c) in enumerate(((.8, 1.05, .5), (-.95, -.9, .5), (1.4, 0, .2))):
        f = 'turn%d_%d' % (i, j)
        with open(os.path.join(D, f + '.pipe'), 'w', encoding='utf-8', newline='\n') as g: g.write(t + 'camera((%g,%g,%g),(0,0,%g),fov=36)\nrender(size=(1024,640))\n' % (L * a, L * b, L * c + size[2] * .3, size[2] * .42))
        if engine.run(D, 'eval', '--json', '--preview', '--render', f + '.png', f + '.pipe').get('ok'): r.append(base64.b64encode(open(os.path.join(D, f + '.png'), 'rb').read()).decode())
        os.remove(os.path.join(D, f + '.pipe'))
    return r


def whole(k):
    P = [b for b in k['parts'].values() if b.get('bbox_min')]; return [max(b['bbox_max'][i] for b in P) - min(b['bbox_min'][i] for b in P) for i in range(3)]


def real(model, what, D):
    """With the internet allowed: the model names real things like this one, Wikipedia gives their measures. (size or None, line for the model, what was found)"""
    import busca
    a = ask(model, [{'role': 'user', 'content': 'Someone wants a 3D model of: %s\nName the three best known real products or things most like it, as titled in the English Wikipedia: maker and model, one per line, nothing else.' % what}], D, 200)['message']['content']; a = re.sub(r'<think>.*?</think>', '', a, flags=re.S)
    best = {}
    for n in [re.sub(r'^[\s\d.*-]+|[*"]', '', l).strip() for l in a.split('\n') if l.strip()][:3]:
        try: f = busca.find(n)
        except (OSError, ValueError, KeyError): f = None   # no connection or a strange answer: it goes on without the measures
        if len(f or {}) > len(best): best = f
        if all(k in best for k in ('length', 'width', 'height')): break
    if not best: return None, '', None
    f = best; return [f['width'], f['length'], f['height']] if all(k in f for k in ('length', 'width', 'height')) else None, '\nReal measures to follow, from the %s: %s.' % (re.sub(r'[^\w ().-]', '', f['title'])[:60], ', '.join('%s %.2f m' % (k, v) for k, v in f.items() if k not in ('title', 'url'))), f


def make(model, D, what, size=None, turns=4, eyes=1, web=0, lang='en'):
    D = os.path.abspath(D); import ahora; ahora.di('llm', model, D); os.makedirs(D, exist_ok=True); t0 = time.time(); R = {'model': model, 'eyes': eyes, 'tokens': 0, 'turns': []}; good = []; old = ''; same = 0; tell = lambda now, **k: put(D, 'live.json', json.dumps({'now': now, 'what': what, 'model': model, 'eyes': eyes, 'turns': turns, 't': round(time.time() - t0, 1), **k}, ensure_ascii=False))
    for f in os.listdir(D):
        if re.fullmatch(r'turn\d+_\d\.png|object\.\w+|report\.json|live\.\w+', f): os.remove(os.path.join(D, f))
    asked = what
    if lang != 'en':   # small models follow English much better: the request is translated once, by the same model
        tell('reading', turn=0); a = ask(model, [{'role': 'user', 'content': 'Translate this request for a 3D modeller into clear English. Keep every detail, add nothing. If it is already in English, copy it. Answer only with the translation.\n\n%s' % what}], D, 300)['message']['content']; a = re.sub(r'<think>.*?</think>', '', a, flags=re.S).strip().strip('"'); what = a or what; R.update(asked=asked, english=what); print('ENGLISH', what, flush=True)
    fact = ''
    if web and not size: tell('searching', turn=0); size, fact, R['web'] = real(model, what, D); print('WEB', R['web'], flush=True)
    M = [{'role': 'system', 'content': GUIDE}, {'role': 'user', 'content': 'Object: %s%s Write its own script; do not copy the example.' % (what + fact, '\nIt is %.2f wide (x), %.2f long (y), %.2f tall (z).' % tuple(size) if size else ' Give it its real size in metres.')}]
    # first how the length is shared out: a model that starts with the cabin at the very front and the bed along the whole car cannot patch its way out
    tell('planning', turn=0); z = size or [0, 0, 0]; q = ask(model, [{'role': 'user', 'content': PLAN % (what + fact, 'It is %.2f wide, %.2f long and %.2f tall: the front end is at y %.2f and the back end at y %.2f.' % (*z, z[1] / 2, -z[1] / 2) if size else 'Use its real size in metres, centred on y 0.')}], D, 400); R['tokens'] += q.get('eval_count', 0); R['plan'] = re.sub(r'<think>.*?</think>', '', q['message']['content'], flags=re.S).strip()[:1500]; print('PLAN\n' + R['plan'], flush=True)
    M[1]['content'] += '\n\nThe plan of its main bodies. Give each one a variable for its start and its end, and build them exactly there:\n' + R['plan']
    raw = ''; T = None; said = R['plan']; must = re.search(r'MUST SEE:(.+)', R['plan']); must = 'First check these parts one by one in the pictures:%s. Any that you cannot see goes first in your answer, with the place where it has to be.' % must.group(1).rstrip('. ') if must else ''
    for i in range(turns + 2):   # up to two rounds that do not even build are free
        tell('writing', turn=i + 1, said=said); d = ask(model, M if not i else M + [{'role': 'user', 'content': 'This is the script so far:\n```bob\n%s\n```\n%s' % (raw, T)}], D, 4500 if not i else 2500, .3 + .3 * same, 7 + i, FIX if i else None); R['tokens'] += d.get('eval_count', 0); part = fence(d['message']['content']) if not i else changes(d['message']['content']); raw = part if not i else merge(raw, part)
        text = code(raw); same = same + 1 if text == old else 0; old = text; tell('building', turn=i + 1, said=said); k, n = build(D, text, size or [0, 0, 0]); ok = bool(k.get('ok')); see = look(D, size or whole(k), i) if ok else []
        R['turns'].append({'ok': ok, 'parts': len(k.get('parts', {})), 'notes': n, 'asked': said, 'changed': part[:3000] if i else '', 'tokens': d.get('eval_count'), 'seconds': round(d.get('total_duration', 0) / 1e9, 1)}); print(json.dumps(R['turns'][-1], ensure_ascii=False)[:900], flush=True)
        if ok: good.append((i, text, len(n), see[:1]))
        if len(good) == turns or i == turns + 1: break
        if not ok: T = n[0] + ''.join('\n' + h for e, h in HINTS if re.search(e, n[0])); tell('fixing', turn=i + 1, said=said, notes=n)
        else:
            tab = 'Where each part ended up, in metres (x is the width, y the length with the front at the high end, z the height):\n%s\n' % table(k['parts']) + ('Measured problems:\n- ' + '\n- '.join(n[:12]) + '\n' if n else '')
            if eyes:   # looking and writing are two separate questions: asked together, the model skips the looking and copies its script
                tell('looking', turn=i + 1, notes=n, parts=len(k['parts'])); q = ask(model, [{'role': 'system', 'content': LOOK + (SAME % idiomas.ENGLISH[lang] if lang != 'en' else '')}, {'role': 'user', 'content': 'It should be: %s\n%s%s\nWhat has to change?' % (what, tab, must), 'images': see}], D, 500 if lang == 'en' else 900); R['tokens'] += q.get('eval_count', 0); said = re.sub(r'<think>.*?</think>', '', q['message']['content'], flags=re.S).strip()[:3000]; seen, _, mine = said.partition('==='); seen = seen.strip()[:1500]; said = mine.strip()[:1500] or seen   # the person reads it in their language, the next step gets the English
                if 'LOOKS RIGHT' in seen and not n: break
            elif not n: break
            T = tab + ('An inspector looked at pictures of it and says:\n%s\n' % seen if eyes else '') + ('Your last answer changed nothing. Change the numbers now.\n' if same else '')
        T += '\nAnswer with the changes, at most ten. b_line is one complete line of Bob (name = ...): it replaces the line with that name in the script, or is added if the name is new. To remove a part: name = none. A line must be different from the one in the script. Do not repeat the lines that stay.'
    best = min(good, key=lambda g: (g[2], -g[0])) if good else None   # blind: the fewest measured problems
    if eyes and len(good) > 1 and all(g[3] for g in good):   # with eyes: it looks at all its rounds together, because the last one is not always the best
        a = ask(model, [{'role': 'user', 'content': 'These %d pictures are attempts, in order from 1 to %d, at: %s\nWhich one looks most like the real thing, with every main part in its place? Answer only with its number.' % (len(good), len(good), what), 'images': [g[3][0] for g in good]}], D, 30)['message']['content']; m = re.search(r'\d+', re.sub(r'<think>.*?</think>', '', a, flags=re.S)); k = int(m.group()) - 1 if m else -1
        if 0 <= k < len(good): best = good[k]
    if best: build(D, best[1], size or [0, 0, 0])
    R.update(ok=bool(best), used_turn=best[0] + 1 if best else None, seconds=round(time.time() - t0, 1)); json.dump(R, open(os.path.join(D, 'report.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False); tell('done' if best else 'failed', turn=len(R['turns']), used=R['used_turn'], said=said, notes=R['turns'][-1]['notes'], parts=R['turns'][-1]['parts']); print(json.dumps({k: v for k, v in R.items() if k != 'turns'})); return R


if __name__ == '__main__':
    A = sys.argv[1:]; z = [float(x) for x in A[3:6]] if len(A) > 5 and not A[3].startswith('--') else None; make(A[0], A[1], A[2], z, **{A[i][2:]: int(A[i + 1]) if A[i + 1].isdigit() else A[i + 1] for i in range(len(A)) if A[i].startswith('--')})
