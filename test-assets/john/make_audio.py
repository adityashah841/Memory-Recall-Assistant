"""Synthesize the John test conversation with Kokoro (Apache-2.0) TTS.

Usage:
    pip install kokoro-onnx soundfile
    # model files from https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0
    #   kokoro-v1.0.int8.onnx -> <workdir>/kokoro.onnx,  voices-v1.0.bin -> <workdir>/voices.bin
    python make_audio.py <workdir>      # writes the .wav files + cue sheet into <workdir>
"""
import sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

work = sys.argv[1]
k = Kokoro(f"{work}/kokoro.onnx", f"{work}/voices.bin")
VOICES = {"John": ("am_onyx", 0.95), "You": ("am_michael", 1.0)}  # (voice, speed)

LINES = [
    ("You",  "Hey John! Good to see you. How have you been?"),
    ("John", "Pretty good! I just got back from Philadelphia."),
    ("You",  "Oh nice. What took you there?"),
    ("John", "My grandson Leo graduated from college on Saturday."),
    ("You",  "That's wonderful. What did he study?"),
    ("John", "Mechanical engineering. He starts a job in Denver next month."),
    ("You",  "You must be proud. How's your knee holding up?"),
    ("John", "Much better since the surgery. I'm walking two miles every morning now."),
    ("You",  "Good for you. Are we still on for chess on Thursday?"),
    ("John", "Absolutely. Four o'clock at the library, and this time I'm bringing coffee."),
]
GAP = 1.4  # seconds of silence after each line, so the phone's speech recognizer finalizes it
LEAD = 1.0

clips, sr = [], None
for who, text in LINES:
    voice, speed = VOICES[who]
    audio, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
    clips.append((who, text, np.asarray(audio, dtype=np.float32)))

def silence(sec): return np.zeros(int(sec * sr), dtype=np.float32)

full, john_only, cues = [silence(LEAD)], [silence(LEAD)], []
t = LEAD
for who, text, a in clips:
    full += [a, silence(GAP)]
    # John-only track: your lines become silence of the same length (+ a little slack) to speak live.
    john_only += [a if who == "John" else silence(len(a) / sr + 0.8), silence(GAP)]
    cues.append((t, who, text))
    t += (len(a) / sr if who == "John" else len(a) / sr + 0.8) + GAP

sf.write(f"{work}/john_conversation_full.wav", np.concatenate(full), sr)
sf.write(f"{work}/john_lines_only.wav", np.concatenate(john_only), sr)
with open(f"{work}/john_cue_sheet.txt", "w") as f:
    f.write("Cue sheet for john_lines_only - say the 'You' lines yourself in the gaps.\n\n")
    for t0, who, text in cues:
        f.write(f"{int(t0//60)}:{t0%60:04.1f}  {who:>4}: {text}\n")
print("full", round(sum(len(x) for x in full)/sr,1), "s; john-only", round(sum(len(x) for x in john_only)/sr,1), "s; sr", sr)
