"""A language model on your own computer makes 3D models by writing Bob, a small modelling language.
py bobllm.py make "An old petrol pump" [--model bonsai-2:27b] [--out pump] [--size 0.8 0.5 1.8]
py bobllm.py compare "An old petrol pump" model1 model2 ...    the same request for several models, side by side
py bobllm.py prompt                                             the text that teaches Bob, to paste in any chat
py bobllm.py test                                               needs Bob, but no AI"""
import argparse, json, os, re, sys, tempfile, time, urllib.request as u
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, 'bob-local', 'bob_local'), os.path.join(HERE, 'app')]
import escribe


def api(path, body=None): return json.load(u.urlopen(u.Request('http://127.0.0.1:11434/api/' + path, body and json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=60))


def sees(model):
    """Can this model look at pictures? Then it corrects what it sees; if not, only what Bob measures."""
    try: return 'vision' in api('show', {'model': model}).get('capabilities', [])
    except u.HTTPError: sys.exit('Ollama does not have %s. Get it with: ollama pull %s' % (model, model))
    except OSError: sys.exit('Ollama is not open. Get it at https://ollama.com and open it')


def compare(what, models, out):
    from PIL import Image, ImageDraw
    rows = []
    for m in models:
        D = os.path.join(out, re.sub(r'\W+', '_', m)); f = os.path.join(D, 'report.json')
        if not os.path.exists(f): escribe.make(m, D, what, eyes=int(sees(m)))   # what is finished is not repeated
        r = json.load(open(f, encoding='utf-8')); P = sorted((x for x in os.listdir(D) if re.fullmatch(r'turn\d+_0\.png', x)), key=lambda x: int(re.findall(r'\d+', x)[0])); rows.append((m, r, os.path.join(D, 'turn%d_0.png' % (r['used_turn'] - 1)) if r['ok'] and P else None))
    W, H = 640, 400; c = Image.new('RGB', (W * len(rows), H + 40), 'white'); d = ImageDraw.Draw(c)
    for i, (m, r, p) in enumerate(rows):
        if p and os.path.exists(p): c.paste(Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS), (i * W, 0))
        d.text((i * W + 12, H + 12), '%s   %s, %d s, %d tokens' % (m, 'built' if r['ok'] else 'did not build', r['seconds'], r['tokens']), fill='black'); print('%-40s %-14s %5d s %6d tokens' % (m, 'built' if r['ok'] else 'did not build', r['seconds'], r['tokens']))
    c.save(os.path.join(out, 'compare.png')); print(os.path.join(out, 'compare.png'))


def test():
    """A pretend model answers with a script that fails and then with its correction: the loop has to end with a model built."""
    calls = []
    def ask(model, M, D, most=0, heat=0, seed=0, form=None):
        calls.append(M[-1]['content']); n = len(calls); t = 'body: x -0.5 to 0.5, y -0.5 to 0.5, z 0 to 1\nMUST SEE: lid' if n == 1 else '```bob\nw = 1\nbody = box(w, 1, 1) | move(0, 0, 0.5) | mat("steel", color=(0.5, 0.5, 0.5), roughness=0.4)\nlid = box(w, 1, 0.1) | moove(0, 0, 1.04) | mat("red", color=(0.6, 0.1, 0.1), roughness=0.5)\n```' if n == 2 else json.dumps({'changes': [{'a_problem': 'moove', 'b_line': 'lid = box(w, 1, 0.1) | move(0, 0, 1.04) | mat("red", color=(0.6, 0.1, 0.1), roughness=0.5)'}]})
        return {'message': {'content': t}, 'eval_count': 1}
    escribe.ask = ask
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t: escribe.make('pretend', t, 'a box with a lid', eyes=0); r = json.load(open(os.path.join(t, 'report.json'), encoding='utf-8')); assert r['ok'] and not r['turns'][0]['ok'] and os.path.exists(os.path.join(t, 'object.glb')), r
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t: k, n = escribe.build(t, 'w = 1', [0, 0, 0]); assert not k['ok'] and n, k   # a script without a single part
    assert escribe.fence('```bob\na, b = -0.3, max(1, 2)  # two\nc = 1\n```') == 'a = -0.3\nb = max(1, 2)\nc = 1' and escribe.fence('a, b = pair') == 'a, b = pair'   # Bob has no double assignment
    assert 'Bob' in escribe.GUIDE and '{spec}' not in escribe.GUIDE; print('bobllm ok')


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in ('make', 'compare', 'prompt', 'test'): sys.exit(__doc__)
    if sys.argv[1] == 'prompt': print(escribe.GUIDE); raise SystemExit
    if sys.argv[1] == 'test': test(); raise SystemExit
    p = argparse.ArgumentParser(); p.add_argument('que'); p.add_argument('what'); p.add_argument('models', nargs='*'); p.add_argument('--model', default='bonsai-2:27b'); p.add_argument('--out'); p.add_argument('--size', nargs=3, type=float, metavar=('WIDTH', 'LENGTH', 'HEIGHT')); p.add_argument('--turns', type=int, default=4); a = p.parse_args(); out = os.path.abspath(a.out or os.path.join('works', re.sub(r'\W+', '_', a.what.lower())[:40]))
    if a.que == 'compare': compare(a.what, a.models or [a.model], out)
    else: escribe.make(a.model, out, a.what, a.size, a.turns, int(sees(a.model))); print(os.path.join(out, 'object.glb'))
