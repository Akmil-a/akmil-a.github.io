"""Add vowel marks (tashkeel) to each sentence for the voice to read.

The Piper "Kareem" voice was trained on fully vowelled Arabic, so it mispronounces
plain text. This writes the vowelled text to a separate file used only for audio;
the sentences shown in the app stay unchanged.

Usage:  python vowel_for_audio.py clozes.json audio_text.json
Needs:  pip install camel-tools && camel_data -i disambig-bert-unfactored-msa
"""
import json, re, sys, time
from camel_tools.tokenizers.word import simple_word_tokenize
from camel_tools.disambig.bert import BERTUnfactoredDisambiguator

DIAC = re.compile(r'[\u064B-\u0652\u0670\u0640]')
ARABIC = re.compile(r'^[\u0621-\u064A\u064B-\u0652\u0670\u0640]+$')

def norm(w):
    w = DIAC.sub('', w)
    w = re.sub('[إأآٱ]', 'ا', w)
    return w.replace('ى', 'ي').replace('ة', 'ه')

# Frequent words the diacritizer vowels wrongly most of the time (checked by hand):
# plain spelling -> vowelled form to read. Pausal forms (no case ending) where the ending varies.
FIX = {
    'ليس': 'لَيْسَ', 'بعد': 'بَعْد', 'بعض': 'بَعْض', 'قبل': 'قَبْل', 'مع': 'مَعَ',
    'سامي': 'سامِي', 'ماري': 'مارِي',
    'لست': 'لَسْت', 'ليست': 'لَيْسَت', 'أليس': 'أَلَيْسَ', 'عندما': 'عِنْدَما', 'الأمر': 'الأَمْر',
    'يمكنني': 'يُمْكِنُنِي', 'يمكنك': 'يُمْكِنُك', 'معي': 'مَعِي', 'معه': 'مَعَهُ', 'معك': 'مَعَك',
    'معها': 'مَعَها', 'معنا': 'مَعَنا', 'معهم': 'مَعَهُم', 'لديك': 'لَدَيْك', 'منذ': 'مُنْذُ', 'أصبح': 'أَصْبَحَ',
    'يسكن': 'يَسْكُن', 'تسكن': 'تَسْكُن', 'أسكن': 'أَسْكُن', 'نسكن': 'نَسْكُن',
}

def marks(word):
    """Letters of a word, each with the set of vowel marks written on it."""
    out = []
    for ch in word:
        if DIAC.match(ch):
            if out: out[-1][1].add(ch)
        else:
            out.append((ch, set()))
    return out

SHADDA = '\u0651'

def merge(author, full):
    """Combine the author's partial vowels with the diacritizer's full ones.
    Where they conflict (a different vowel on the same letter), the author's word is used as written."""
    if not full: return author
    a, f = marks(author), marks(full)
    if len(a) != len(f) or [x[0] for x in a] != [y[0] for y in f]:
        return author
    out = []
    for (ch, am), (_, fm) in zip(a, f):
        av, fv = am - {SHADDA}, fm - {SHADDA}
        if av and fv and av != fv:
            return author
        m = (av or fv) | ((am | fm) & {SHADDA})
        out.append(ch + (SHADDA if SHADDA in m else '') + ''.join(sorted(m - {SHADDA})))
    return ''.join(out)

def fix_words(tokens, diacs, pos):
    """Apply hand-checked corrections on top of the diacritizer's output."""
    out = []
    for k, (tok, d) in enumerate(zip(tokens, diacs)):
        base = DIAC.sub('', tok)
        nxt = pos[k + 1] if k + 1 < len(pos) else ''
        nxt_base = DIAC.sub('', tokens[k + 1]) if k + 1 < len(tokens) else ''
        if base in FIX:
            d = FIX[base]
        elif base == 'أن':
            # "an" before a verb or "la" (I want to go / so as not to), "anna" before a noun or pronoun
            d = 'أَنْ' if nxt.startswith('verb') or nxt_base == 'لا' else d  # otherwise keep the diacritizer's anna
        if DIAC.search(tok):
            d = merge(tok, d)  # keep the author's own marks, fill in the rest
        out.append(d)
    return out

def rebuild(sentence, tokens, diacs):
    """Swap each word for its vowelled form, keeping the original spacing and punctuation."""
    out, i = [], 0
    for tok, d in zip(tokens, diacs):
        j = sentence.find(tok, i)
        if j < 0:
            return sentence
        out.append(sentence[i:j])
        # only accept the vowelled word if it is the same word (names and typos stay as written)
        out.append(d if d and ARABIC.match(tok) and norm(d) == norm(tok) else tok)
        i = j + len(tok)
    out.append(sentence[i:])
    return ''.join(out)

def main(src, dst):
    items = json.load(open(src, encoding='utf-8'))
    bert = BERTUnfactoredDisambiguator.pretrained('msa')
    groups = {}
    for it in items:
        s = it['b'] + it['a'] + it['x']
        tk = simple_word_tokenize(s)
        groups.setdefault(len(tk), []).append((it['i'], s, tk))
    out, t0 = {}, time.time()
    for n, group in sorted(groups.items()):
        # CAMeL crashes when one call spans several internal batches: at most 32 sentences per call
        for k in range(0, len(group), 32):
            batch = group[k:k + 32]
            for (sid, s, tk), res in zip(batch, bert.disambiguate_sentences([tk for _, _, tk in batch])):
                diacs = [w.analyses[0].analysis.get('diac') if w.analyses else None for w in res]
                pos = [w.analyses[0].analysis.get('pos', '') if w.analyses else '' for w in res]
                out[sid] = rebuild(s, tk, fix_words(tk, diacs, pos))
            print(f'\r{len(out)}/{len(items)} sentences, {time.time() - t0:.0f}s', end='', flush=True)
    print()
    json.dump(out, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
