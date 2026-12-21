# Akmil (أكمِل)

*Learn Arabic one sentence at a time.* "Akmil" means "complete it!"

Learn Arabic vocabulary in context. Each card shows a real Arabic sentence with one word
missing and its English translation; you pick or type the missing word. Spaced repetition
brings words back after 1, 10, 30 and 180 days.

- 40,645 sentences in 10 levels (level 1 = most common words)
- Multiple choice or typing, with an on-screen Arabic keyboard
- Answers are accepted without harakat and with أ/إ/آ → ا, ى → ي, ة → ه treated alike
- Audio through the device's Arabic text-to-speech voice
- Installable on phones and computers, and works offline
- Progress is stored on the device; Back up / Restore moves it between devices

## Files

| File | What it is |
|---|---|
| `index.html` | The whole app |
| `clozes.json` | The exercises, one per line |
| `sw.js` | Service worker: offline support |
| `manifest.webmanifest`, `icons/` | Lets phones install it as an app |
| `fonts/` | Noto Naskh Arabic, Inter and Reem Kufi (SIL Open Font License), served locally so they work offline |
| `tools/build_clozes.py` | Builds the exercises from Tatoeba downloads |

## Running it locally

```
python3 -m http.server 8000
```
then open http://localhost:8000. (Opening `index.html` directly from disk doesn't work,
because the browser won't load `clozes.json` from a file path.)

## Publishing changes

After changing any file, open `sw.js` and bump `VERSION` (for example `'v1'` → `'v2'`),
otherwise installed copies keep showing the old version.

## Rebuilding the exercises

1. Download from https://tatoeba.org/downloads: `ara_sentences.tsv`, `eng_sentences.tsv`
   and the Arabic–English links `ara-eng_links.tsv`.
2. Run `python3 tools/build_clozes.py ara_sentences.tsv eng_sentences.tsv ara-eng_links.tsv`
3. Copy the generated `app_clozes.json` over `clozes.json`, then bump `VERSION` in `sw.js`.

## Credits

Sentences and translations: [Tatoeba](https://tatoeba.org), licensed
[CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/).
Fonts: Google Fonts, SIL Open Font License 1.1.
