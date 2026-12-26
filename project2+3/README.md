# The Listening Plant (Project 2+3)

**Jiawanning Li**

**Demo video:** [Watch the video](demo.mp4)

## What I made

The Listening Plant is an interactive installation. A microphone listens to the room. A Python program uses Google's YAMNet sound model to sort the sound into four moods. Then TouchDesigner projects a different light effect onto hand-made paper leaves.

| Mood   | Sound               | What you see                                  | What the plant says        |
|--------|---------------------|-----------------------------------------------|----------------------------|
| Calm   | birdsong, quiet     | green light that moves slowly, like breathing | "So quiet… I can breathe." |
| Happy  | laughter, clapping  | gold sparks rising up the leaves              | "Haha! I love your laugh." |
| Stress | traffic, loud noise | red cells that beat faster when it is louder  | "Too loud… it hurts."      |
| Sad    | crying              | blue rain falling down the leaves             | "I can feel your sadness…" |

A soil moisture sensor lets the plant "speak" back. When the soil is dry below 20%, the colours fade and the plant says "I'm thirsty…". When it is above 30%, it is OK again.

Keys 1–4 on the keyboard play birds sounds, laughter, a train noise and crying, so I can show each mood in a demo. Key 0 stops the sound.

## How my idea changed

This folder shows every step of the project, from the first idea to the final work:

| Folder                                      | Stage                                                                    |
|---------------------------------------------|--------------------------------------------------------------------------|
| `00_concept_evening_primrose`               | First idea: evening primrose can "hear" bees. Mood board and 3D model.   |
| `01_mutant_bloom_water_pollution`           | Mutant Bloom: a bent flower about water pollution. First 3D print.       |
| `02_kinetic_gear_flower_servo`              | A moving gear flower with a servo motor. Print-ready parts.              |
| `03_static_3parts_and_pot_no_servo`         | A simpler 3-part flower and pot, with no motor.                          |
| `04_listening_plant_after_teacher_feedback` | After feedback, back to sound: The Listening Plant in TouchDesigner.     |
| `05_moods_thirsty_keyboard_sounds`          | Final version: four moods, thirsty text, wither effect, keyboard sounds. |

## How it works

1.  The Python program listens to the microphone. About every second, it picks one of the four moods.
2.  It sends the mood and the volume to TouchDesigner.
3.  In TouchDesigner, a Switch picks the right visual. A louder sound makes it brighter.
4.  A leaf mask keeps the light only on the paper leaves.
5.  The XIAO board reads the soil sensor and sends a number from 0 to 100 by USB.

## How to run it

Need a laptop with a microphone, TouchDesigner, Python 3, a projector, a Seeed XIAO nRF52840 with a capacitive soil sensor, and the paper plant.

1.  Install the Python libraries
2.  Upload the soil sensor code to the XIAO with the Arduino IDE.
3.  Open `05_moods_thirsty_keyboard_sounds/flower mapping.18.toe` in TouchDesigner.
4.  In TouchDesigner, choose the XIAO's serial port. The port name can change each time you plug in the board, so check it before each demo.
5.  Run the sound classifier ,need downloads the YAMNet model.
6.  Send the TouchDesigner output to the projector and point it at the plant.
7.  Make some sound, or press keys 1–4 to play the test sounds.

## Files

| Folder or file | What is inside |
|---|---|
| 00_concept_evening_primrose                  | Mood board and 3D model                                   |
| 01_mutant_bloom_water_pollution              | 3D model and print files                                  |
| 02_kinetic_gear_flower_servo                 | 3D model, renders and print files                         |
| 03_static_3parts_and_pot_no_servo            | Print files and renders                                   |
| 04_listening_plant_after_teacher_feedback/TD | Earlier TouchDesigner file                                |
| 05_moods_thirsty_keyboard_sounds             | Final TouchDesigner file, mood screenshots and test video |
| demo.mp4                                     | 60-second demo video                                      |

## Required software

1.  Python 3 with `mediapipe`, `sounddevice`, `python-osc`, `numpy`
2.  Google YAMNet model
3.  TouchDesigner
4.  Arduino IDE with the Seeed nRF52 board package and `Adafruit_TinyUSB`
5.  Blender and PrusaSlicer

## How I used AI

I used Claude helped me write and debug the Python sound classifier and the Arduino soil sensor code. It also explained step by step how to build the TouchDesigner effects, the leaf mask and the serial connection.Helps me find relevant references, and I verify them. I chose the idea, the moods, the sounds, the colours and the words the plant says. I built the paper plant and the booth, and I tested everything myself.

## References

1.  Eisenstein, S. (1986) *Eisenstein on Disney*. Calcutta: Seagull Books.

2.  Gagliano, M. et al. (2017) 'Tuned in: plant roots use sound to locate water', *Oecologia*, 184(1), pp. 151–160.

3.  Google (no date) *MediaPipe Audio Classifier*. Available at: <https://ai.google.dev/edge/mediapipe/solutions/audio/audio_classifier> (Accessed: 26 December 2026).

4.  Google (no date) *YAMNet*. Available at: <https://github.com/tensorflow/models/tree/master/research/audioset/yamnet> (Accessed: 26 December 2026).

5.  Khait, I. et al. (2023) 'Sounds emitted by plants under stress are airborne and informative', *Cell*, 186(7), pp. 1328–1336.

6.  Veits, M. et al. (2019) 'Flowers respond to pollinator sound within minutes by increasing nectar sugar concentration', *Ecology Letters*, 22(9), pp. 1483–1492.
