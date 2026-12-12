# FieldRUA · When the Camera Moves

[Project and recordings](https://fulei1232.github.io/field-rua/) · [Paper](https://fulei1232.github.io/field-rua/FieldRUA.pdf) · [中文调研](SURVEY.zh.md) · [Reproduction](REPRODUCE.md) · [Sensor archives](https://github.com/fulei1232/field-rua/releases/tag/v1.0)

A coding agent can work around a moved camera. Can the program it leaves behind do the same? We gave GPT-6.3 Astra three RGB-D cameras, robot state and a Cartesian servo in MuJoCo. The agent wrote its own perception and manipulation code. The operator interface exposes no object poses, rewards or success flags. This is a simulation research preprint with cooperative access restrictions.

![A sample of live robot operations](paper/figures/teaser.png)

## What happened

* **Live operation** covered 39 task instructions in two simulator forks. Nine development episodes passed. In LIBERO, 25 of 30 instructions passed, with one released start each and code reuse within a suite. Three further pairs of operator contexts completed 17 of 18 paired trials. We release all 57 runs, including failures.
* **Program reuse** was tested with six conditions on 100 paired resets for each of nine tasks. On the displaced camera rig, stale calibration passed 63/900. RGB-D feature registration passed 816/900, surface refinement 821/900 and exact calibration 820/900. The refined-minus-stale difference was 84.2 percentage points (95% seed-block bootstrap interval 81.4–86.9).
* **Precision had different effects across tasks.** Refinement recovered 18 round-nut placements but lost 16 door openings on net. The suite-wide gain over sparse registration was 0.56 points (95% interval −0.89 to 2.00). Two exploratory interventions added 900 horizontal-bias runs and 400 component runs on the same scenes.
* **Same-reset follow-up** used the exact assignments from the 18 paired live trials. With stale calibration, live operators passed 9/9 and the stored programs 0/9. With refined calibration, live operators passed 8/9 and programs 9/9. Operators had warning of a possible shift. Camera coordinates could reveal the unlabeled condition. This new panel has only one pair per task and was inspected before running the stored programs.

The 6,718 program executions are separate from the 57 live episodes. Physics pauses between requests. The calibrated reference requires a repeatable home pose and a rigid multi-camera mount. Results do not show hardware reliability, unrestricted task generalization or a comparison against published benchmark scores.

## Where to start

* [One actual exchange sequence](logs/TwoArmHandover/trace.json) and its [low-level control and state record](logs/TwoArmHandover/rollout.npz)
* [Live manual](operators/brief.md), [robot client](robot.py), [server](server.py) and [operator-written programs](policies)
* [Registration](register.py), [test protocol](experiments/PROTOCOL.md), [main paired data](experiments/episodes.csv), [live records](experiments/live.csv), [paired live results](experiments/blind.csv) and [matching program controls](experiments/matched.csv)
* [Exploratory bias sweep](experiments/sensitivity.csv) and [residual decomposition](experiments/components.csv)
* [Paper source](paper/main.typ), [figure code](plots.py), [independent replay checks](experiments/checks)

Run `python validate.py` and `python analyze.py` with NumPy to check the compact results. The [reproduction guide](REPRODUCE.md) documents simulator revisions, the command interface, all seed ranges and the video renderer. The project does not package the hosted model or third-party robot assets.
