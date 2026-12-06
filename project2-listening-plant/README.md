# Project 2 + 3 – The Listening Plant

Creative Technologies MSc · deadline 8 December 2026 · Winnie

This folder keeps **every version** of my Project 2 + 3, from the first idea to the final work, so the whole design process can be seen. Each numbered folder is one stage. The dates come from the files' own save dates.

## Process timeline

| Stage | Dates | What I tried | Why it changed |
|---|---|---|---|
| **00 – The Listening Flower (evening primrose)** | 17–24 Nov | A paper / 3D-printed evening primrose. Projection with TouchDesigner. Noise (claps, talking) makes the flower close and the light fade; quiet makes it open again, with bird and bee sounds. Mood boards and a concept deck. | I felt the idea was too ordinary. |
| **01 – Practice: XIAO + microphone** | 17–26 Nov | Class practice with the Seeed XIAO, PlatformIO and Python serial bridge. | Learning the hardware. |
| **02 – Mutant Bloom Show (water pollution)** | 26 Nov – 1 Dec | New concept: water pollution deforms plants, and some people enjoy the deformed plants like a freak show. A polluted-water bottle and the XIAO trigger the work. I modelled a mutant plant in Blender and made a first 10 cm test print (Prusa XL, 1 h 29 min). AI video test of "toxic liquid" projection. | The school printer can only print 10 × 10 × 10 cm parts, and the still model looked too simple. |
| **03 – Kinetic gear flower (servo)** | 27 Nov – 1 Dec | A twisting flower: planetary gears, a hidden servo, 10 mirrored petals, wild leaves, Cthulhu-style eyeballs on the stem. 54 printed parts. XIAO code v3–v5: bottle → flower twists → audience claps → flower stops → projection starts. TouchDesigner "red cell" liquid effect that grows with claps. | Too many parts to assemble in time, and twisting and projecting together was hard. |
| **04 – Static flower + pot, no servo** | 1–3 Dec | Servo removed. The model became 3 printed parts + a pot (30 cm tall). A soil moisture sensor detects polluted water poured on the soil and starts the projection (XIAO code v6). | Teacher feedback (see stage 05). |
| **05 – The Listening Plant (final)** | 3 Dec – | After talking with my teacher: a soil sensor cannot detect *pollution*, the idea needs more depth, and thin 3D parts are hard to project on. The teacher preferred my **first idea** (a plant that listens) with a machine-learning sound classifier. Final work: a Python program with Google MediaPipe / YAMNet hears the room and sorts sounds into 4 moods (calm, happy, stress, sad), sends them to TouchDesigner by OSC, and the projection on big paper leaves (Caladium + Rafflesia) changes. The soil sensor now shows when the plant is **thirsty**. | — |

So the project went in a circle: it started as a listening plant, moved to water pollution and mechanics, and came back to a stronger listening plant about **noise pollution** and **how plants tell us what they need**.

## Folder guide

- `00_concept_evening_primrose/` – mood boards, concept slides (PPTX + HTML decks), evening primrose Blender files, renders, Blender Python scripts.
- `01_practice_xiao_microphone/` – PlatformIO project (`main.cpp`), Python serial bridge, photos.
- `02_mutant_bloom_water_pollution/` – freak-show concept page, mutant plant models (v1–v3), renders, scripts, first test-print files (STL zipped, 3MF, G-code), AI video test.
- `03_kinetic_gear_flower_servo/` – all gear-flower and kit versions (STL folders zipped), Blender files, renders, generator scripts, XIAO code v3, v4, v5, TouchDesigner preview assets.
- `04_static_3parts_and_pot_no_servo/` – final 3 print parts + pot (STL), Blender file (split zip: keep `.zip` and `.z01` together and open the `.zip`), projection reference images, XIAO code v6.
- `05_listening_plant_after_teacher_feedback/` – teacher feedback, sound classifier (`listening_plant.py`), TouchDesigner project with its version history, soil sensor code, paper leaf templates, research notes and references.

## How the final work runs

1. `python3 listening_plant.py` – listens to the microphone, sends `/plant/state` (0 calm, 1 happy, 2 stress, 3 sad) and mood scores to TouchDesigner on OSC port 7000.
2. TouchDesigner (`flower mapping.toe`): OSC In CHOP → Switch TOP chooses the projection for each mood.
3. XIAO + capacitive soil sensor (`listening_plant_soil.ino`): sends moisture % and `thirsty` / `ok` over serial.

## Not included

- Reference videos and images downloaded from Pinterest, Xiaohongshu and stock sites (other people's work, some with watermarks). They are listed as inspiration in my report, not shared here.
- Python virtual environments, Blender auto-backup files (`.blend1`), and the 18 cm / 22 cm copies of the first mutant print (only scaled versions of the 10 cm file).
- The YAMNet model file: `listening_plant.py` downloads it automatically.

All files were uploaded together on 6 December 2026, one commit per stage, to record the full process in this repository.
