#let sup(n,heading)=[
  #text(font:"DejaVu Sans",size:8pt,weight:"bold",fill:rgb("#165b3b"),tracking:.55pt)[SUPPLEMENTARY MATERIAL #h(5pt) / #h(5pt) #n]
  #v(2pt)
  #text(size:17pt,weight:"bold",heading)
  #v(7pt)
]
#let item(label,body)=[#block(above:10pt,below:4pt)[#text(size:11.6pt,weight:"bold",label)] #body]
#let note(body)=[#block(above:5pt,below:9pt)[#text(size:9.2pt,body)]]
#let half(body)=block(width:100%)[#set text(size:9.9pt)
#body]
#sup("A","What the live operator could do")
A fresh coding-agent context received a task in natural language, the sensor client and a brief. It could inspect images, estimate metric geometry using Python, test a movement and revise the next command. No examples of successful manipulation were provided. A server held the simulator and wrote observations to a session directory. A separate directory stored full state and scoring data. This division relied on cooperative instructions. We did not instrument every filesystem read or enforce a security boundary.

#item("A.1   One request can contain many control steps")[
The server operates one or two Panda arms in MuJoCo @mujoco. A request is a list of rows. Each row begins with a duration, then gives one target per arm. A null entry retains the earlier target. Grip is −1 for opening or +1 for closing. Optional tilt and roll follow grip. The abbreviated interface example below moves both hands away from the center, leaving the second hand at its new target during the second row. It is an illustration of the protocol.
]
#block(width:100%,inset:9pt,fill:rgb("#f1f5f0"))[
#set text(size:9pt)
```python
r.move([[22, [0, -0.18, 1.08, 0, -1], [0, 0.18, 1.08, 0, -1]],
        [10, [0, -0.19, 1.08, 0, -1], None]], "Clear the top view")
rgb, points = r.rgb("top"), r.xyz("top")
gap = r.arms[0]["gap"]
```
]
#item("A.2   The nine initial episodes")[
Each row is one continuous attempt. We count accepted motion requests, simulation steps and all positive predicate ticks. Positive ticks need not be consecutive. The outcome requires the final ten ticks to pass. In the handover, the initial object lies on the table. Both arms face the work area from opposite sides.
]
#include "tables/live.typ"
#note[*Table A1.* Nominal development episodes, one per program. The simulation clock stops while the operator works. A request to finish consumes a request slot but adds no simulated time.]
#item("A.3   Audit units")[
Across all 57 live episodes, the server accepted 407 motion batches comprising 18,162 ticks. The 465 requests include 56 finish messages and two rejected grip formats on Goal 0 and paired Door. A time-limited trial can end without a finish message. The actions in the release are controller inputs at 20 Hz. We logged observations after each request, including final acknowledgments. The resulting 522 bundles contain 3,654 files, including RGB and depth from each of three cameras and a JSON state record. Requests are neither model inference counts nor token counts.
]
#pagebreak()
#sup("B","What the frozen programs measured")
All tasks used the same Cartesian servo, but the nine policies used different visual tests. Their source is part of the experimental record. A program can use feedback without a language model at execution time. Its responses are limited to branches written before the test.
#item("B.1   Rigid objects and placement")[
*Cube lifting.* The program uses the red surface and the surrounding support height to place a grasp relative to the table. Side views can update the estimate when the hand hides the top. The instruction asks for a 10 cm lift. The simulator checks that the cube center is more than 4 cm above the table. Throughout the paper, success denotes the simulator criterion with the additional hold requirement.

*Stacking.* Color and height masks isolate the cubes. Rectangles fitted to their top surfaces guide the grasp and relative yaw. The controller can retry after an unexpected finger separation. The predicate requires a lifted red cube touching the green cube after release. It does not check that their square faces align exactly.

*Bin placement.* The can and bread policies estimate different object shapes. The target bin has four subdivisions, each associated with an object. The simulator checks the center inside the designated region and the separation of the gripper. The moving object may disappear behind the arm during descent. A late correction depends on whether the program asks for another view.
]
#item("B.2   Insertion and contact")[
*Square nut.* The policy estimates the position and angle of the nut, grasps its tab and transports the part toward the matching peg. The release test combines peg proximity with low object height and wrist clearance. For both nuts the benchmark uses a 30 mm tolerance on each horizontal axis and a center height below 50 mm above the table. This proxy does not measure seating depth or insertion force.

*Round nut.* The program estimates the table plane height, locates the neutral-colored peg cap within 2 mm of the expected height and searches for a hole with a diameter near 66 mm. It uses points outside the annulus to find the tab. A second 26-step observation motion ends the search if no valid configuration is found. The approach and insertion sequence cannot repair a failure at this stage.

*Door opening.* A fitted panel normal defines a local frame for the lever. The controller makes successive pulls, changes wrist tilt and checks progress. A hinge angle above 0.3 radians passes. The operator requested an opening of at least 18 degrees. A hand can remain on the handle during scoring.
]
#item("B.3   Coupled arms")[
*Pot lift.* The two colored handles share a nearly horizontal top surface. The program fits one rectangle to their upper points, estimates both outer bars and uses equal increments to lift. The supplied predicate tests pot clearance above 10 cm. Orientation and grasping are separate physical diagnostics.

*Handover.* The program estimates the shaft from visible surfaces, picks the hammer from the table with the first gripper and brings the other gripper over the free portion. The terminal predicate requires the second hand to grasp the handle while the first has released it. It also requires an angle-adjusted height above 10 cm. This terminal check alone cannot establish a direct transfer.
]
#item("B.4   Contact audit on the core panel")[
We replayed the 739 successful two-arm runs. For the pot we required both grippers to grasp a handle and the pot to stay within 30 degrees of upright over the final ten steps. This held in 413 of 414 successes. For the hammer we required an earlier interval of at least one tick with both grasp predicates true and a positive adjusted height, followed by the receiver holding alone for the final ten ticks. This held in 324 of 325 successes. The discrepancies were one tape pot lift and one stale handover. Every refined and exact-calibration success met the additional criteria. These are retrospective checks on the same runs.
]
#pagebreak()
#sup("C","Matched comparisons and resource use")
#item("C.1   Which scenes changed outcome?")[
Each row compares two conditions on 900 shared task–seed combinations. A gain means only the first condition passed. Both and neither count agreement. The same camera displacement for a given index enters all nine tasks. Marginal binomial intervals would discard this pairing and the shared perturbation.
]
#include "tables/switch.typ"
#note[*Table C1.* Effects and percentile intervals in percentage points (pp). Only refined minus stale was the primary contrast. The interval for refined minus oracle comes from a single discordant scene. The data do not establish superiority over exact calibration.]
#item("C.2   Predicate duration and control effort")[
We checked the predicate at every control step. A trajectory can cross the threshold briefly and lose the object or let a door close. Final and held scores coincide for the main panel. Any-step scoring raises the stale score by ten successes. The family-weighted rate gives equal weight to bin placement and nut assembly as families, regardless of their two variants.
]
#include "tables/cost.typ"
#note[*Table C2.* Any, final and held are counts out of 900. Ticks are medians over all runs, including early returns. Views count distinct pairs of control step and camera name requested by a program, averaged over runs, cached until the next move. The initial registration triplet is excluded. A shorter execution can reflect early failure.]
#item("C.3   What was held fixed")[
Reference captures use seed 17. Lift supplies the reference for all cube, door and nut tasks. Can supplies the reference for bread. Each two-arm layout has its own reference. The registration code does not segment the robot. It uses a height filter that can retain elevated scene objects along with the arms. Matching to another operator’s starting posture or to an independently displaced camera would change this setup.

We verified a separate initial pose representation for Door. The simulator writes the sampled door translation and rotation into the model body, so all 100 joint-state hashes are identical. Reconstructing every reset twice gave 100 distinct body transforms. For each seed, the transforms and front RGB-D hashes agreed on both reconstructions. The other eight tasks each had 100 distinct initial joint-state hashes.

The evaluation code computed the calibration variants together before executing the conditions. The median time for the three-view capture and registration was 0.38 s on the shared workstation. This measurement includes rendering, varies with machine load and excludes operator inference. No real-time claim follows from it.
]
#pagebreak()
#sup("D","How small coordinate errors enter a program")
#item("D.1   Holding the displaced view fixed")[
The horizontal sweep reuses the oracle pose and adds a fixed offset to the reconstructed points for a whole episode. Each seed has one azimuth shared across tasks and magnitudes. The 0 mm measurement comes from the corresponding oracle run. Each nonzero value is a new execution. Later images can differ once the two robots take different actions.
]
#align(center,image("figures/dose.pdf",width:94%))
#note[*Figure D1.* Each task cell contains 25 observations, so one success changes its value by four points. The five tested values have equal display spacing. The two-arm mean combines only the pot and hammer tasks. The arm count and task family change together.]
#item("D.2   Splitting the sparse residual")[
Write $S$ for the sparse estimate and $T$ for the exact transform. Then $B = S T^(-1)$ maps correctly reconstructed coordinates to the sparse result. Let $c = (0,0,0.88)^top$ m and $R$ be the rotation of $B$. We separated the residual into $B_r (p) = c + R(p-c)$ and $B_t (p) = p + B(c)-c$. Composing $B_t B_r T$ recovers $S$. We evaluated each component separately after $T$.
]
#include "tables/split.typ"
#note[*Table D1.* Counts out of 100 per selected task. Search exits are round-nut runs ending after the second localization motion at tick 52. Correcting a rotation can improve a height-based test even when the grasp code stays unchanged.]
The component and horizontal experiments were motivated by inspection of the panel. Door and round-nut assembly were selected because their gains differed in sign. An independent set of programs and a new sample of tasks would be needed to test a general rule for allocating calibration effort.
#pagebreak()
#sup("E","Live control on the remounted rig")
Six fresh contexts operated the nine additional scenes. We warned both members of a pair that the cameras had moved and that calibration might be wrong. Neither member was told the condition. The top-camera position, exactly $(0,0,1.83)$ m in the stale condition, could disclose it. The initial color and depth files matched byte for byte within each pair. The robot poses and goals matched as well.
#v(5pt)
#include "tables/blind.typ"
#note[*Table E1.* S and R denote stale and refined calibration. IDs identify operator contexts. Each context handled three tasks in sequence, alternating calibration conditions. The sole failed live attempt ended at the 600-tick limit. The frozen programs on these same inputs failed every stale trial and passed every refined trial.]
#align(center,image("figures/paired.pdf",width:94%))
#note[*Figure E1.* Three stale-calibration pairs viewed at 40% of the longer trajectory and at its end. The shorter trajectory holds its final pose in the playback. Each frozen program received the same initial mapping as its online counterpart. Videos of all 18 comparisons are available on the project page.]
#item("E.1   What changed between live and frozen control")[
On the can task, the online operator used fingertip depth to correct lateral position before closing. A stored policy can perform its own checks but cannot invent a new geometric reference at runtime. Live operators could change their code, inspect more views and remember an earlier task. These differences, the explicit warning and the small sample prevent a causal estimate of the value of language-model inference.
]
#pagebreak()
#sup("F","Language trials with object and spatial instructions")
#item("F.1   LIBERO Object")[
All ten instructions were attempted by one operator in order. The table uses zero-based IDs. The top row of images shows IDs 0–4 from left to right and the second row shows IDs 5–9. The images show the actual final states with the simulator's sustained score.
]
#align(center,image("figures/sheet-object.pdf",width:74%))
#include "tables/object.typ"
#note[*Table F1.* The operator placed the wrong product in episode 0. A successful approach and transport did not satisfy the object-specific instruction.]
#item("F.2   LIBERO Spatial")[
One new operator handled the ten spatial instructions. The intended target was identified by its relation to neighboring objects, including similar containers.
]
#align(center,image("figures/sheet-spatial.pdf",width:74%))
#include "tables/spatial.typ"
#note[*Table F2.* In episode 1 the operator initially lifted two objects together, set them down and moved the grip to the bowl rim. Both tables count accepted motion requests and simulated control ticks.]
#pagebreak()
#sup("G","Changing the goal and interpreting failures")
#item("G.1   LIBERO Goal")[
The third operator encountered a sequence of goals involving containers, articulated fixtures, a stove and a rack. The controller ran the same way as in the two other language suites. Only the task description and the simulated scene changed.
]
#align(center,image("figures/sheet-goal.pdf",width:96%))
#include "tables/goal.typ"
#note[*Table G1.* Each ID corresponds to one of the released tasks and uses the first available initial state. The displayed move counts exclude a rejected grip format in episode 0. Any records one or more successful ticks. Held records the primary outcome.]
#item("G.2   Where apparent completion can mislead")[
*Threshold.* The middle drawer appeared open in the final views. The recorded joint displacement was 135.44 mm. The implementation requires strictly more than 140 mm of travel. The other two drawers stayed closed.

*Contact.* During the plate push, the hand struck the cabinet and disturbed nearby objects. On the stove task the operator tried turning the control in both directions. Neither trial satisfied its predicate in the recorded trajectory.

*Transient success.* The bottle satisfied the rack condition for 22 ticks in total. Its final position looked plausible to the operator, but the simulator no longer reported success. A report based on any positive tick would record seven Goal successes. Our sustained score records six.
]
#item("G.3   Reading the counts")[
These 30 trials test a sequence of instructions in one instance of each suite. Neither repeated language-model sampling nor multiple starting states per task are available. In particular, the mean over the 30 episodes cannot be interpreted as a standard LIBERO leaderboard score. The supplied controllers, external cameras, extended horizon and terminal rule differ from other evaluations.
]
#pagebreak()
#sup("H","A visual record of failure")
#align(center,image("figures/misses.pdf",width:91%))
#note[*Figure H1.* Four unsuccessful language trials. Rows show product substitution, partial drawer travel, a blocked plate push and stove manipulation. Columns show the start, an intermediate state at 57% of the recorded duration and the final state. A separate spectator camera was used throughout.]
#item("H.1   Independent endpoint check")[
For the product substitution, the final tomato-sauce center lay about 3 mm from the basket center in the horizontal plane. The requested alphabet soup was approximately 51 cm away. The operator had correctly moved a can of the wrong kind. We obtained these positions from a post-run reconstruction in the evaluator. The coordinates were absent from the operator interface.
]
#pagebreak()
#sup("I","Reproduction and provenance")
#item("I.1   Data partitions")[
The first partition contains one operator session per core task with robot-state records and source code for nine policies. We used seed 17 for development. The second partition evaluates those programs at 100 other resets per task, including six primary conditions and the two exploratory interventions. The 6,700 evaluation executions in this partition reuse 900 distinct task–seed combinations. We exclude pilot checks of three programs on eight additional scenes each. The clean and refined pilots both passed 8/8 on Stack and pot lift. Handover passed 5/8 and 6/8, respectively.

The third partition contains three ten-episode language sequences. The fourth contains 18 additional operator trials in counterbalanced groups and 18 program executions on their corresponding inputs. These nine new physical scenes do not overlap the first two partitions. Every run is included. The repeated simulations used to check scores and to render videos contribute no additional trials.
]
#item("I.2   Replaying a command trace")[
For each episode the archive contains observation hashes, accepted target sequences, rejected requests, measured robot states and the operator’s short action notes. The low-level arrays contain one vector of normalized inputs and one success bit per step, together with an initial and subsequent sequence of generalized coordinates. At reset, a new server reconstructs the same task and reissues the accepted targets. We compared the full control and joint position sequences and the predicate trace. All 57 replays agreed exactly on the evaluation machine.

The simulator forks were robosuite revision `e293cc32ff3c` and LIBERO revision `058fda1ddebe`. The simulator used Python 3.10, MuJoCo 3.2.6, NumPy 1.26.4, SciPy 1.15.3, OpenCV 4.11 and EGL. Small changes in rendering or contact solvers can alter discrete decisions. The release contains the exact source identifiers and configuration details. Operators used GPT-6.3 Astra in hosted sessions at high reasoning effort. Repeating the prompt need not reproduce the same program.
]
#item("I.3   Verification boundaries")[
Action replay checks the simulator and command record. It does not reproduce model sampling, recover private reasoning or prove compliance with the cooperative file restrictions. In LIBERO the simulator constructs internal object observations as required by the fork. The server discards these outputs and writes only the documented camera and robot fields. In the frozen tests, Python programs received a broker in the simulator process. The programs are available for inspection. No real-robot operation was attempted.
]
#item("I.4   Source materials")[
#link("https://github.com/fulei1232/field-rua")[Repository and reproducibility guide] #h(1fr) #link("https://github.com/fulei1232/field-rua/releases/tag/v1.0")[RGB-D archive] #h(1fr) #link("https://fulei1232.github.io/field-rua/")[Interactive recordings]

AI assistance was used to develop the software, operate the simulated robots, analyze results and prepare this manuscript. The article is a research preprint. Authorship and institutional affiliations are unspecified. No peer review or venue acceptance is claimed.
]
