"""Generate an MP3 for every sentence with the Piper 'Kareem' voice.
Usage: python gen_audio.py clozes.json OUT_DIR [worker_index worker_count] [limit]
If tools/audio_text.json exists (vowelled text from vowel_for_audio.py), the voice reads that instead
of the plain sentence: Kareem was trained on vowelled Arabic and guesses vowels badly without them.
Files go to OUT_DIR/<last two digits of id>/<id>.mp3; existing files are skipped, so it can resume.
"""
import json, os, sys, time
import numpy as np, lameenc
from piper import PiperVoice, SynthesisConfig

src, out = sys.argv[1], sys.argv[2]
wi, wn = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 1)
limit = int(sys.argv[5]) if len(sys.argv) > 5 else None
items = json.load(open(src, encoding='utf-8'))[:limit]
items = items[wi::wn]
here = os.path.dirname(os.path.abspath(__file__))
vowelled = os.path.join(here, 'audio_text.json')
spoken = json.load(open(vowelled, encoding='utf-8')) if os.path.exists(vowelled) else {}
voice = PiperVoice.load(os.path.join(here, 'piper/ar_JO-kareem-medium.onnx'))
cfg = SynthesisConfig(noise_scale=0.5, noise_w_scale=0.333)  # the model card's recommended settings
sr = voice.config.sample_rate
t0, done = time.time(), 0
for it in items:
    path = os.path.join(out, it['i'][-2:].zfill(2), it['i'] + '.mp3')
    if os.path.exists(path):
        continue
    text = spoken.get(it['i']) or (it['b'] + it['a'] + it['x'])
    audio = np.concatenate([c.audio_float_array for c in voice.synthesize(text, syn_config=cfg)])
    pad = np.zeros(int(sr * 0.15), dtype=np.float32)  # a little silence so phones don't clip the first word
    pcm = (np.clip(np.concatenate([pad, audio, pad]), -1, 1) * 32767).astype(np.int16)
    enc = lameenc.Encoder(); enc.set_bit_rate(32); enc.set_in_sample_rate(sr); enc.set_channels(1); enc.set_quality(2)
    mp3 = enc.encode(pcm.tobytes()) + enc.flush()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    open(tmp, 'wb').write(mp3); os.replace(tmp, path)
    done += 1
    if done % 200 == 0:
        print(f'worker {wi}: {done}/{len(items)} in {time.time() - t0:.0f}s', flush=True)
print(f'worker {wi}: finished {done} new files in {time.time() - t0:.0f}s', flush=True)
