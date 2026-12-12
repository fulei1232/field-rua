# Reproducing FieldRUA

The compact repository contains the submitted commands, per-tick actions, qpos, scores, initial sensor hashes, aggregate tables and movies. The [sensor archives](https://github.com/fulei1232/field-rua/releases/tag/v1.0) add the actual RGB-D inputs and observation JSON at **every** recorded interaction. Unpack the eight archives at the repository root to populate `logs/<episode>/fNN/`. Check SHA256SUMS first. The hashes of individual files can also be verified against the per-episode trace. Timestamps include time waiting for an operator and machine sharing. They are unsuitable as measures of model latency.

## 1. Inspect an episode or verify numbers

Python and NumPy suffice for this part. The root is the directory containing this document.

```bash
python validate.py
python analyze.py
python -c 'import numpy as np; a=np.load("logs/TwoArmHandover/rollout.npz");print(a.files,a["actions"].shape,a["success"][-10:])'
```

`validate.py` checks policy hashes, pairing, coverage, records of re-execution, held-out conditions and the unpacked files that are present. `analyze.py` regenerates the main summary from the two CSV files and the live table from the replay checks. `experiments/components.csv` contains the separate residual decomposition. The task-level XML state is internal to the simulator. It is never part of the operator protocol.

## 2. Simulation dependencies

The run used Linux, Python 3.10, headless EGL, MuJoCo 3.2.6 and two public source forks. In particular the compatibility wrappers in these revisions matter. The distribution on PyPI alone can behave differently. Fetch the exact source trees. No model weights, robot demonstrations, third-party meshes or credentials are distributed here.

```bash
python3.10 -m venv .local/env
source .local/env/bin/activate
python -m pip install -r requirements.txt
git clone https://github.com/yinchimaoliang/robosuite.git .local/robosuite
git -C .local/robosuite checkout e293cc32ff3c48957a4ebcad09952432b0dc9049
git clone https://github.com/yinchimaoliang/LIBERO.git .local/libero
git -C .local/libero checkout 058fda1ddebe92918af091cb6816759ca6d003f0
source configure.sh
```

The configuration script sets the two import roots and creates a local LIBERO config. The renderer requires a working OpenGL/EGL installation. Install ffmpeg with libx264 to regenerate the films. The experiment used an existing environment with those checkouts. This fresh-environment recipe has not been tested across platforms. Different GL drivers, physics versions and CPU floating point can affect pixels, contacts and discrete branches.

## 3. Replay, then test new scenes

```bash
python audit.py logs .local/checks TwoArmLift TwoArmHandover Stack goal3
python bench.py run Stack 1000 1001 .local/test tape,clean,stale,sparse,repair,oracle .local/rollouts
python film.py logs .local/films TwoArmHandover
```

Replay performs a fresh reset and reissues each waypoint request. It reports maximum absolute differences in qpos and low-level actions, and equality of the complete success vector. Movie generation draws the recorded states at 20 Hz from an independent camera. Although the simulator paused between calls, no physics steps are removed. Only replays with the same initial qpos are rendered.

For the complete evaluation run `bash experiments/reproduce.sh .local/reproduced`. The script runs serially and can take hours. Use separate non-overlapping integer seed ranges with `bench.py run` for parallelism. Never reuse an old results directory with a different configuration. The first endpoint is inclusive and the second exclusive. The simulator writes one JSON per task and reset, with a matrix for each calibration. Use a separate copy of the repository for regenerating the bundled tables with `python analyze.py .local/reproduced/main .local/reproduced/dose` and `python decompose.py .local/reproduced/components`. On an interrupted residual run remove only its stale .lock file after confirming the process is no longer running. Audited traces can be verified without another model call. Asking an agent to perform the task again is stochastic.

## 4. Operate a new robot

Start one server in a terminal. In another, or in a separate coding agent workspace, give the operator access to only the client, its brief and the session folder. Adapt the folder names in the brief. An isolated mount or separate operating-system identity is recommended when the operator is untrusted. Our experimental separation was enforced by instruction and interface, with no OS-level isolation.

```bash
python server.py TwoArmLift 6201 .local/session .local/evaluator
# In the operator terminal
python robot.py .local/session
python robot.py .local/session '[[20,[0,-0.19,1.10,0,-1],[0,0.19,1.10,0,-1]]]' 'Move to a clear view.'
# Inspect the RGB-D frames, send additional commands, then end the trial
python robot.py .local/session finish 'End of manual demo.'
```

The goal and remaining time are in the session's state file. One control tick lasts 50 ms. `r.rgb(view)`, `r.depth(view)` and `r.xyz(view)` provide the image, optical depth and calibrated points. Only the evaluator receives rewards and predicates. `r.move(rows,note)` takes a sequence of simultaneous absolute pad targets. The whole episode is capped at 600 ticks and 24 requests. See [the original instructions](operators/brief.md). Each live run used GPT-6.3 Astra at high reasoning effort via a hosted coding-agent session. The project contains no private inference runtime or API key. This CLI also works for human operation and other agents.

For the language extension run `python transfer.py spatial .local/live .local/private` or select object or goal. One operator context serves ten consecutive tasks. For each paired sequence use `python blind.py 0 .local/live .local/private` with an index from 0 to 5. Use the corresponding brief under operators. Keep the assignment file and evaluation output private during a run.

## 5. Rebuild the paper and site

The analysis and publication stack used Python 3.11 in a separate environment, NumPy, OpenCV, Matplotlib 3.11.2, PyMuPDF and the Python typst package 0.15.2. The PDF uses Libertinus Serif and DejaVu Sans. Run `python plots.py`, `python supplement_plots.py`, `python build_paper.py` and `python webdata.py` at the repository root. The site under docs is static and can be served locally with `python -m http.server --directory docs 8080`. Opening index.html directly also works.

The 18 same-reset frozen runs use the archived paired assignments. After the script finishes, run `python matched.py logs .local/reproduced/matched` on the copy to rebuild matched.csv. Use `python comparisons.py .local/movies wave0_2` to rebuild that paired movie. The online and frozen views are synchronized in simulated time. The shorter stream holds its last image. `python example.py` rebuilds the registration example, and `python forensics.py` independently inspects the selected final physical states.

The release includes `experiments/calibration.zip` with the 900 cell records, including fitted transforms. For a contact audit extract these JSON files to .local/main and run `python contact_replay.py .local/contacts 1000 1100 .local/main`, then `python contact_replay.py .local/contacts`. The audit checks outcome summaries and tick counts against the original successful bimanual runs and writes contacts.csv. The 48 development checks in development.csv can be rerun with `python bench.py run Stack 41 49 .local/dev clean,repair` and the analogous calls for TwoArmLift and TwoArmHandover. Neither development checks nor replay checks enter the 6,718 evaluation count.

The unmodified trial runner retains a partial score if an exception interrupts a program. Reject any output with a nonempty error field before aggregation. The validator enforces this for the released results. All evaluation runs finished without a recorded program exception. To summarize freshly replayed live episodes in a copy, replace the copy's experiments/checks with the generated checks and run analyze.py. Otherwise the analysis reads the packaged checks.
