"""The words of the window. The English text is the key, so anything without a translation simply shows in English.
Add a language: one more column in idiomas.tsv, and its name in NAMES."""
import locale, os
NAMES = {'en': 'English', 'es': 'Español', 'pt': 'Português', 'fr': 'Français', 'de': 'Deutsch', 'it': 'Italiano'}
ENGLISH = {'en': 'English', 'es': 'Spanish', 'pt': 'Portuguese', 'fr': 'French', 'de': 'German', 'it': 'Italian'}


def system():
    try:
        if os.name == 'nt':
            import ctypes
            c = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), 'en')
        else: c = os.environ.get('LC_ALL') or os.environ.get('LANG') or 'en'
    except (AttributeError, OSError): c = 'en'
    return c[:2].lower() if c[:2].lower() in NAMES else 'en'


def words(lang):
    """tr('English text') -> the text in that language"""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'idiomas.tsv'), encoding='utf-8') as f: L = [l.rstrip('\n').split('\t') for l in f if l.strip()]
    lang = system() if lang in (None, 'auto') else lang
    if lang == 'en' or lang not in L[0]: return lambda t: t
    i = L[0].index(lang); D = {r[0].replace('\\n', '\n'): r[i].replace('\\n', '\n') for r in L[1:]}; return lambda t: D.get(t, t)


if __name__ == '__main__':   # every row complete and with the same %-marks as the English
    import re
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'idiomas.tsv'), encoding='utf-8') as f: L = [l.rstrip('\n').split('\t') for l in f if l.strip()]
    assert L[0] == list(NAMES); marks = lambda t: re.findall(r'%[-.\d]*[sdf]', t)
    for r in L[1:]: assert len(r) == len(NAMES) and all(r) and all(marks(x) == marks(r[0]) for x in r), r
    print('idiomas ok:', len(L) - 1, 'textos,', len(NAMES), 'idiomas; este PC:', system())
