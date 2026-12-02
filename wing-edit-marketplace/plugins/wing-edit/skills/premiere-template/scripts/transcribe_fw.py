#!/usr/bin/env python3
"""言い直し・お手本読みを取りこぼさない文字起こし（クラウド側で実行）。
使い方: python3 transcribe_fw.py <audio.wav(16k mono)> <out.json> [ヒント文]
初回: pip install faster-whisper --break-system-packages
"""
import sys, json, wave, numpy as np
from faster_whisper import WhisperModel
wav, out = sys.argv[1], sys.argv[2]
hint = sys.argv[3] if len(sys.argv) > 3 else None
w = wave.open(wav); a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
if w.getnchannels() > 1: a = a.reshape(-1, w.getnchannels()).mean(1)
m = WhisperModel("medium", device="cpu", compute_type="int8")
segs, _ = m.transcribe(a, language="ja", word_timestamps=True, condition_on_previous_text=False, initial_prompt=hint)
res = []
for s in segs:
    res.append({'start': s.start, 'end': s.end, 'text': s.text, 'words': [(x.word, round(x.start, 2), round(x.end, 2)) for x in s.words]})
    print(f"[{s.start:7.2f}-{s.end:7.2f}] {s.text}", flush=True)
json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
