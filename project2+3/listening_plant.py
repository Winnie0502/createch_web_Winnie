"""
The Listening Plant - sound classifier
Listens to the Mac microphone, uses Google MediaPipe Audio Classifier (YAMNet, 521 sounds),
groups the sounds into 4 plant moods and sends them to TouchDesigner over OSC.

  0 = CALM   quiet, birds, water, wind, rain, gentle music
  1 = HAPPY  laughter, applause, cheering, singing (normal talking counts a little)
  2 = STRESS traffic, engines, sirens, horns, construction, shouting
  3 = SAD    crying, sobbing, sighing, groaning

OSC messages (to 127.0.0.1:7000):
  /plant/state   int   0-3 (the current mood)
  /plant/calm    float 0-1   (score of each mood, use them for smooth fades)
  /plant/happy   float 0-1
  /plant/stress  float 0-1
  /plant/sad     float 0-1
  /plant/level   float 0-1   (how loud the room is)

Run:  python3 listening_plant.py
Stop: Ctrl + C
"""
import os, sys, time, urllib.request
import numpy as np
import sounddevice as sd
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import audio
from mediapipe.tasks.python.components.containers import audio_data as mp_audio
from pythonosc.udp_client import SimpleUDPClient

# ------------- settings you can change -------------
TD_IP, TD_PORT = "127.0.0.1", 7000   # TouchDesigner OSC In port
QUIET_LEVEL = 0.002     # below this loudness the room counts as quiet -> CALM
SWITCH_SCORE = 0.25     # a mood needs at least this score to take over
HOLD_WINDOWS = 2        # ...and must win this many times in a row (1 window ~ 1 s)
SMOOTH = 0.3            # 0 = no smoothing, 0.9 = very slow changes
# ---------------------------------------------------

SR = 16000
WIN = 15600             # YAMNet window (~0.975 s)
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "yamnet.tflite")
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/1/yamnet.tflite"

MOODS = ["calm", "happy", "stress", "sad"]
# words looked for inside the YAMNet sound names (lower case), with a weight
GROUPS = {
    "calm":   {"bird": 1, "chirp": 1, "water": 1, "stream": 1, "rain": 1, "wind": 0.8, "rustl": 1,
               "ocean": 1, "waves": 1, "silence": 1, "insect": 0.8, "cricket": 0.8, "lullaby": 1,
               "ambient music": 1, "new-age music": 1, "piano": 0.6},
    "happy":  {"laugh": 1, "giggle": 1, "chuckle": 1, "snicker": 1, "applause": 1, "clapping": 1,
               "cheering": 1, "singing": 0.8, "whistling": 0.6, "speech": 0.25, "conversation": 0.3},
    "stress": {"vehicle": 1, "car": 1, "traffic": 1, "truck": 1, "bus": 1, "motorcycle": 1, "engine": 1,
               "siren": 1, "horn": 1, "honk": 1, "alarm": 1, "jackhammer": 1, "drill": 1, "power tool": 1,
               "sawing": 1, "hammer": 0.8, "construction": 1, "aircraft": 1, "train": 1, "rail": 1, "shout": 1,
               "yell": 1, "scream": 1, "explosion": 1, "noise": 0.6, "smash": 1, "crash": 1},
    "sad":    {"crying": 1.5, "sobbing": 1.5, "whimper": 1.5, "wail": 1.5, "moan": 1.5, "sigh": 1.5,
               "groan": 1.5, "baby cry": 1.5},
}


def get_model():
    if not os.path.exists(MODEL):
        print("Downloading YAMNet model (about 4 MB)...")
        urllib.request.urlretrieve(MODEL_URL, MODEL)
    return MODEL


def group_scores(categories):
    s = {m: 0.0 for m in MOODS}
    for c in categories:
        name = (c.category_name or "").lower()
        for mood, words in GROUPS.items():
            w = max((wt for word, wt in words.items() if word in name), default=0)
            s[mood] += c.score * w
    return {m: min(v, 1.0) for m, v in s.items()}


def main():
    opts = audio.AudioClassifierOptions(
        base_options=mp_python.BaseOptions(model_asset_path=get_model()),
        running_mode=audio.RunningMode.AUDIO_CLIPS,
        max_results=10)
    classifier = audio.AudioClassifier.create_from_options(opts)
    osc = SimpleUDPClient(TD_IP, TD_PORT)

    smooth = {m: 0.0 for m in MOODS}
    smooth["calm"] = 1.0
    state, candidate, streak = 0, 0, 0
    print("Listening... (Ctrl + C to stop)")
    while True:
        clip = sd.rec(WIN, samplerate=SR, channels=1, dtype="float32")
        sd.wait()
        clip = clip[:, 0]
        level = float(np.sqrt(np.mean(clip ** 2)))

        data = mp_audio.AudioData.create_from_array(clip.astype(np.float32), SR)
        results = classifier.classify(data)
        cats = results[0].classifications[0].categories if results else []
        raw = group_scores(cats)
        if raw["sad"] >= 0.3:                          # crying wins over laughter-like sounds
            raw["happy"] *= 0.4
        if level < QUIET_LEVEL:                       # a quiet room is calm
            raw["calm"] = max(raw["calm"], 1.0)

        for m in MOODS:
            smooth[m] = SMOOTH * smooth[m] + (1 - SMOOTH) * raw[m]

        best = max(range(4), key=lambda i: smooth[MOODS[i]])
        if best != state and smooth[MOODS[best]] >= SWITCH_SCORE:
            streak = streak + 1 if best == candidate else 1
            candidate = best
            if streak >= HOLD_WINDOWS:
                state, streak = best, 0
        else:
            streak = 0

        osc.send_message("/plant/state", state)
        for m in MOODS:
            osc.send_message("/plant/" + m, round(smooth[m], 3))
        osc.send_message("/plant/level", round(min(level * 10, 1.0), 3))

        top = ", ".join(f"{c.category_name} {c.score:.2f}" for c in cats[:3])
        print(f"[{MOODS[state].upper():6}] vol {level:.4f} calm {smooth['calm']:.2f} happy {smooth['happy']:.2f} "
              f"stress {smooth['stress']:.2f} sad {smooth['sad']:.2f} | heard: {top}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
        sys.exit(0)
