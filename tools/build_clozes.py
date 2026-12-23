"""Turn Tatoeba downloads into Arabic cloze items (clozes.json).

Usage (choose the one that matches what you downloaded):
  A) Full export:      python build_clozes.py sentences.csv links.csv
  B) Per-language:     python build_clozes.py ara_sentences.tsv eng_sentences.tsv links.csv
  C) Pair export TSV:  python build_clozes.py pairs.tsv      (columns: ara_id, ara_text, eng_id, eng_text)
"""
import csv, json, random, re, sys
from collections import Counter

csv.field_size_limit(10**9)
DIACRITICS = re.compile(r'[\u064B-\u0652\u0670\u0640]')
ARABIC_WORD = re.compile(r'[\u0621-\u064A\u064B-\u0652\u0670\u0640]+')

def normalize(w):
    w = DIACRITICS.sub('', w)
    w = re.sub('[إأآٱ]', 'ا', w)
    return w.replace('ى', 'ي').replace('ة', 'ه')

def rows(path):
    with open(path, encoding='utf-8') as f:
        yield from csv.reader(f, delimiter='\t', quoting=csv.QUOTE_NONE)

def load_pairs(files):
    if len(files) == 1:  # C) pair export
        return [(r[0], r[1], r[3]) for r in rows(files[0]) if len(r) >= 4]
    ara, eng = {}, {}
    for path in files[:-1]:  # A) or B): sentence files, then links
        for r in rows(path):
            if len(r) >= 3:
                if r[1] == 'ara': ara[r[0]] = r[2]
                elif r[1] == 'eng': eng[r[0]] = r[2]
    pairs, seen = [], set()
    for r in rows(files[-1]):
        if len(r) >= 2 and r[0] in ara and r[1] in eng and r[0] not in seen:
            seen.add(r[0])
            pairs.append((r[0], ara[r[0]], eng[r[1]]))
    return pairs

# Tatoeba's Arabic sentences use the made-up name Ziri (زيري) a lot; Akmil uses أحمد / Ahmed instead.
# Ziri's typos (زيير, زيرر) too; not ثيزيري (a different name) or the Zirid dynasty.
NAME_AR = re.compile(r'(?<![\u0621-\u064A])(ل|ب|يا ?)?(?:زيري|زيير|زيرر)(?![\u0621-\u064A])')
NAME_EN = re.compile(r"\bZiri\b")

def rename_ar(s):
    return NAME_AR.sub(lambda m: ('يا ' if (m.group(1) or '').startswith('يا') else (m.group(1) or '')) + 'أحمد', s)

def rename_en(s):
    return NAME_EN.sub('Ahmed', s)

# Leave out swearing and crude language: hand-picked ids, plus any new sentence whose
# English uses these words ("hell" and "bloody" are only in the id list, as they are often literal)
REMOVED = set(l.split()[0] for l in open(__file__.rsplit('/', 1)[0] + '/removed_sentences.txt' if '/' in __file__ else 'removed_sentences.txt', encoding='utf-8') if l.strip() and not l.startswith('#'))
SWEARING = re.compile(r"\b(fuck\w*|shit\w*|bitch\w*|bastard\w*|asshole\w*|cunt\w*|pussy|whore\w*|slut\w*|piss\w*|crap\w*|damn\w*|goddamn\w*|motherf\w*|douche\w*|boobs?)\b", re.I)

def build(pairs):
    pairs = [(sid, rename_ar(ar), rename_en(en)) for sid, ar, en in pairs
             if sid not in REMOVED and not SWEARING.search(en)]
    freq = Counter(normalize(w) for _, ar, _ in pairs for w in ARABIC_WORD.findall(ar))
    spellings = Counter(DIACRITICS.sub('', w) for _, ar, _ in pairs for w in ARABIC_WORD.findall(ar))
    display = {}  # normalized form -> most common real spelling
    for w, _ in spellings.most_common():
        display.setdefault(normalize(w), w)
    ranked = [w for w, _ in freq.most_common()]
    rank = {w: i for i, w in enumerate(ranked)}
    items = []
    for sid, ar, en in pairs:
        words = ARABIC_WORD.findall(ar)
        if not 3 <= len(words) <= 15:
            continue
        if re.search('[A-Za-z]', ar):  # skip sentences with English text (emails, acronyms)
            continue
        # blank the rarest word that appears at least twice (skip typos/names seen once)
        candidates = [w for w in words if freq[normalize(w)] >= 2 and len(DIACRITICS.sub('', w)) >= 2]
        if not candidates:
            continue
        target = max(candidates, key=lambda w: rank[normalize(w)])
        r = rank[normalize(target)]
        pool = [w for w in ranked[max(0, r - 150): r + 150]
                if w != normalize(target) and len(w) > 1]
        if len(pool) < 3:
            continue
        choices = [display[w] for w in random.sample(pool, 3)] + [DIACRITICS.sub('', target)]
        random.shuffle(choices)
        start = ar.index(target)
        items.append({
            'id': sid, 'before': ar[:start], 'after': ar[start + len(target):],
            'answer': target, 'answer_norm': normalize(target),
            'translation': en, 'choices': choices,
            'rank': r,
        })
    items.sort(key=lambda x: x['rank'])
    for i, it in enumerate(items):  # 10 equal-sized levels, easiest first
        it['level'] = i * 10 // len(items) + 1
        del it['rank']
    return items

if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    pairs = load_pairs(sys.argv[1:])
    print(f'{len(pairs)} Arabic-English pairs found')
    items = build(pairs)
    with open('clozes.json', 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, separators=(',', ':'))
    # compact copy for the web app: one record per line, short keys
    with open('app_clozes.json', 'w', encoding='utf-8') as f:
        f.write('[\n' + ',\n'.join(json.dumps(
            {'i': it['id'], 'b': it['before'], 'a': it['answer'], 'x': it['after'],
             't': it['translation'], 'c': it['choices'], 'l': it['level']},
            ensure_ascii=False, separators=(',', ':')) for it in items) + '\n]\n')
    print(f'{len(items)} cloze items written to clozes.json')
    for it in items[:3]:
        print(it['before'] + '____' + it['after'], '|', it['translation'], '|', it['choices'])
