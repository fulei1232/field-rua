= Evaluation

== Tasks and development

We selected nine tasks from seven robosuite families @suite. Single-arm tasks comprised cube lifting, stacking, door opening, bin placement of a can or bread and peg assembly with a square or round nut. Two-arm tasks required lifting a pot or passing a hammer after grasping it from the table.

We assigned each task to a separate GPT-6.3 Astra context for one live development episode at seed 17. A context retained the operator’s conversation and code across requests. Each live episode allowed one attempt and 24 requests including finish. Frozen programs could issue 24 motion batches. Both allowed up to 600 control steps (30 s).

Development checks on seeds 41–48 covered only Stack, TwoArmLift and TwoArmHandover under nominal and refined calibration. We recorded each program's SHA-256 digest before testing and withheld test feedback from its author. Reference images came from seed 17 of Lift, PickPlaceCan, TwoArmLift and TwoArmHandover, one set per robot layout.

== Paired camera conditions

We ran all nine tasks on seeds 1000–1099 under six conditions, yielding 5,400 simulator rollouts without model calls. We checked initial joint coordinates across conditions. Door randomizes the body pose while leaving joint coordinates unchanged. We verified that pose and the front RGB-D image on repeated resets.

Each seed specified one rig displacement shared across tasks. With the pivot at $(0,0,0.88)$ m, we rotated the rig about the fixed $x$, $y$ and $z$ axes in order (±3°, ±3°, ±12°). We then translated it horizontally by 15–60 mm at an azimuth of 0–360° and vertically by −25 to 25 mm. All six draws were independent and uniform.

At the nominal mounting, *tape* replayed the development targets with pose feedback and *clean* ran the frozen program. Four conditions ran the program with the displaced rig. *Stale* retained the nominal calibration, *sparse* used the feature fit, *refined* added surface refinement and *oracle* supplied the exact displacement. Oracle versus clean tested viewpoint changes under correct calibration. The refined versus sparse comparison tested refinement.

== Outcomes and uncertainty

We required the simulator's task predicate to hold on all ten final control steps (0.5 s). Runs shorter than ten ticks failed. No evaluation run raised a program exception. We separately tracked success at any step and at the final step. Calibration error was the root mean square distance between estimated and true positions on a centered $3 times 3$ grid spanning 0.50 by 0.70 m at heights of 0.80 and 0.95 m.

Our primary estimate averaged paired differences in binary success (refined minus stale) over the 900 task–seed pairs. To preserve the shared displacement, we resampled 100 seed indices with replacement, keeping all tasks and conditions together at each index. We took the 2.5th and 97.5th percentiles of 20,000 bootstrap estimates as the 95% interval for this fixed task panel. Secondary comparisons were descriptive. We also weighted the seven families equally after averaging variants within each family.

== Exploratory tests

After inspecting partial results, we tested sensitivity to horizontal error on seeds 1000–1024. We added 1, 3, 10 or 30 mm to the oracle translation along one uniformly sampled azimuth per seed shared across tasks and magnitudes. We reran the programs from the same displaced views and reused oracle as the zero-error condition.

We selected Door and round-nut assembly post hoc to separate the components of the sparse estimate's residual relative to oracle. For each of the 100 seeds we applied either its rotation about the rig pivot or its translation at that pivot after the exact transform. We tracked whether the round-nut program stopped after two 26-step searches without attempting a grasp. These 400 rollouts and the 900 horizontal perturbations reused the original scenes.

== Additional live episodes

Across development and both extensions, 18 GPT-6.3 Astra contexts controlled 57 live episodes. Three new contexts each attempted ten instructions in benchmark order from one LIBERO suite (Object, Spatial or Goal) @libero. We used the first released state per instruction, nominal cameras adjusted for scene height and no demonstrations or resets within an episode. Operators could reuse code within a suite. The 30 episodes used our controller, views and persistence criterion on a LIBERO fork. The resulting scores are specific to this protocol and cannot be compared directly with the LIBERO-PRO results in CaP-X @capx.

After seeing preliminary results, we assigned three pairs of fresh contexts to disjoint sequences of three tasks. Each task had one matched pair of episodes (seeds 1911–1919). Both operators saw identical initial RGB-D images for each task. One operator received stale calibration and the other received the refined estimate. They switched conditions after each task. The prompt disclosed the remounting and allowed compensation but withheld the assignment. Operators shared no code across contexts. The nominal top-camera coordinates could reveal the assignment to an operator familiar with the rig. Carryover within each sequence limits these 18 episodes to a descriptive check.

After inspecting the live outcomes, we also ran each previously frozen program on the same two inputs for its task. We used the saved camera matrices and seeds. These 18 exploratory program runs are separate from the 6,700 simulations on the main panel. An online operator can choose new observations and develop new code, whereas the stored program cannot. The comparison therefore changes more than one aspect of the controller.
