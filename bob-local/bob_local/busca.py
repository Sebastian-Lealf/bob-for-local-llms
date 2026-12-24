"""Real measures from Wikipedia, so that the model does not guess them. Free, official, no key.
py busca.py "GAZ-51" "Willys M38"
Only numbers and the title go back to the model, never the text of the page: a web page cannot give it orders."""
import json, re, sys, time, urllib.error, urllib.parse, urllib.request as u
UNIT = {'mm': .001, 'cm': .01, 'm': 1, 'metre': 1, 'metres': 1, 'in': .0254, 'ft': .3048}
KEYS = {'length': 'length', 'overall length': 'length', 'width': 'width', 'wingspan': 'width', 'span m': 'width', 'beam': 'width', 'height': 'height', 'wheelbase': 'wheelbase', 'barrel length': 'barrel', 'part_length': 'barrel'}


def api(**q):
    q = {'format': 'json', 'formatversion': 2, **q}; r = u.Request('https://en.wikipedia.org/w/api.php?' + urllib.parse.urlencode(q), headers={'User-Agent': 'BobLocal/0.1 (local modelling tool)'})
    for i in range(3):
        try:
            with u.urlopen(r, timeout=12) as f: return json.loads(f.read(4_000_000))
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == 2: raise
            time.sleep(min(20, int(e.headers.get('Retry-After') or 0) or 4 * (i + 1)))   # Wikipedia asks to slow down


def metres(v):
    """'{{convert|5715|mm|in}}', '5,715 mm (225 in)', '18 ft 2 in' -> metres, or None"""
    v = re.sub(r'<ref[^>]*/>|<ref.*?</ref>', '', v, flags=re.S).replace('&nbsp;', ' '); n = r'(\d[\d,]*(?:\.\d+)?)'
    m = re.search(r'\{\{\s*(?:convert|cvt)\s*\|\s*%s\s*\|\s*ft\s*\|\s*%s\s*\|\s*in' % (n, n), v, re.I) or re.search(n + r'\s*ft\s*' + n + r'\s*in\b', v)
    if m: a, b = (float(x.replace(',', '')) for x in m.groups()); return round(a * .3048 + b * .0254, 3)
    m = re.search(r'\{\{\s*(?:convert|cvt)\s*\|\s*%s(?:\s*(?:[-–|]|to)+\s*[\d,.]+)?\s*\|\s*(mm|cm|m|in|ft)\s*[|}]' % n, v, re.I) or re.search(n + r'(?:\s*[-–]\s*[\d,.]+)?\s*(mm|cm|metres?|m|in|ft)\b', v)
    return round(float(m.group(1).replace(',', '')) * UNIT[m.group(2).lower()], 3) if m else None


def measures(text):
    r = {}
    for k, v in re.findall(r'^[ \t]*\|\s*([\w ]+?)\s*=[ \t]*(.*(?:\n(?![ \t]*(?:\|\s*[\w ]+?\s*=|\}\}\s*$)).*){0,12})', text, re.M):
        k = KEYS.get(k.lower().replace('_', ' '), KEYS.get(k.lower())); x = metres(v) if k and k not in r else None
        if x and .005 < x < 500: r[k] = x
    return r


def find(name):
    """{'title', 'url', 'length', 'width', 'height', ...} of the best page that has measures, or None"""
    T = [s['title'] for s in api(action='query', list='search', srsearch=name[:120], srlimit=4)['query']['search']]
    if not T: return None
    P = {p['title']: p for p in api(action='query', prop='revisions', rvprop='content', rvslots='main', redirects=1, titles='|'.join(T))['query']['pages'] if p.get('revisions')}; B = []
    for i, t in enumerate(T):
        m = measures(P[t]['revisions'][0]['slots']['main']['content']) if t in P else {}
        if len(m) > 1: B.append((-sum(k in m for k in ('length', 'width', 'height')), i, t, m))
    if not B: return None
    w = set(re.findall(r'\w+', name.lower())); _, _, t, m = min(B, key=lambda b: (-len(w & set(re.findall(r'\w+', b[2].lower()))), *b[:2]));   # the page whose name is closest, then the one with more measures
    return {'title': t, 'url': 'https://en.wikipedia.org/wiki/' + urllib.parse.quote(t.replace(' ', '_')), **m}


if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        assert metres('{{convert|5715|mm|in|1|abbr=on}}<ref name="x" />') == 5.715 and metres('{{cvt|2710-3490|mm|in}}') == 2.71 and metres('18 ft 2 in') == 5.537 and metres('5,715 mm (225 in)') == 5.715 and metres('{{convert|12|ft|3|in}}') == 3.734 and metres('about 3 people') is None
        assert measures('| length = 4 m\n| width = {{cvt|1700|mm}}\n| height =\n| note = 9 m') == {'length': 4.0, 'width': 1.7} and measures('| length = {{ubl\n | {{cvt|4275|mm}} (short)\n | {{cvt|5000|mm}}\n}}\n| width = 2 m') == {'length': 4.275, 'width': 2.0}; print('busca ok')
    else:
        for n in sys.argv[1:]: print(json.dumps(find(n), ensure_ascii=False))
