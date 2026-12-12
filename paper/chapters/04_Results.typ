= Results

== Calibration after remounting

On the 900 matched task–seed pairs, the frozen programs succeeded 63 times (7.0%) with stale calibration and 821 times (91.2%) with refined calibration. The gain was 84.22 percentage points (95% block bootstrap confidence interval, 81.44 to 86.89). Only the refined condition succeeded in 764 pairs and only the stale condition in six. Both succeeded in 57 and both failed in 73. The gain ranged from 47 points on Door to 100 on round-nut assembly. Weighting the seven families equally gave an 80.93-point gain.

At the nominal mounting, running the programs yielded 838 successes compared with 88 for replaying the development targets. The programs gained 752 successes and lost two relative to replay, a difference of 83.33 points (95% interval, 81.22 to 85.22). Under exact calibration, remounting led to 22 losses and four gains, a net change of −2.00 points (95% interval, −3.11 to −1.00). Eleven of the losses occurred on can placement. On the remounted rig, refined and oracle outcomes agreed in 899 pairs. The remaining pair was a can placement that succeeded only with refined calibration.

== Task sensitivity to residual error

Sparse registration accounted for most of the recovery, with 816 successes and a reduction in median calibration error from 60.00 to 1.65 mm. Refinement reduced the median further to 0.11 mm. It gained 26 successes and lost 21 relative to sparse registration, a difference of 0.56 points (95% interval, −0.89 to 2.00). With equal family weights the difference was −0.57 points.

Two tasks accounted for 40 of the 47 changes. Refinement recovered 18 round-nut assemblies without losing any. On Door it gained three successes and lost 19. Although initial joint coordinates were identical across Door resets, the door body occupied 100 distinct poses. The front camera also returned 100 distinct RGB-D images.

We selected these two tasks for an exploratory analysis of the sparse residual. Adding only the residual rotation from the sparse estimate to the oracle transform reduced round-nut successes from 100 to 81. Translation alone reduced them to 99. In 18 of the 19 failures with rotation alone and 17 of the 18 with the full sparse residual, the program stopped at tick 52. After two unsuccessful localization scans, the program exited without attempting a grasp. On Door, translation alone added 13 successes to the oracle count of 64 without losing any. Rotation alone gained ten and lost four. Thus a residual could improve the outcome of the fixed door-opening program.

Success varied nonmonotonically with horizontal error. Across 225 matched scenes, the programs succeeded 207, 209, 213 and 208 times at 0, 1, 3 and 10 mm, respectively. Door accounted for seven additional successes at 3 mm while bread placement lost one. At 30 mm the total fell to 45. The two-arm pot lift still succeeded in 21 of 25 scenes, whereas can placement and square-nut assembly failed on every attempt.

== Online control and recovery

All nine live development episodes met the hold criterion. In the handover, both arms grasped the hammer for 15 ticks before the receiving arm alone held the handle for the final 71 ticks. On Door, the success predicate became false as the gripper released the handle. The operator grasped the handle again and pulled, restoring success for the final 46 ticks.

On the nine new paired scenes, live operators succeeded nine times with stale calibration and eight times with refined calibration. The refined Door attempt exhausted all 600 ticks without meeting the predicate. With stale calibration on Stack, the operator used the table edges to align the gripper. On can placement, the operator checked fingertip depth and shifted the open gripper target by 43 mm along $x$ and −54 mm along $y$ before closing.

After observing preliminary live outcomes, we ran the frozen programs on the same scenes. They failed in all nine stale conditions and succeeded in all nine refined conditions. These 18 runs brought the frozen total to 6,718. The other 6,700 comprised 5,400 main runs, 900 horizontal perturbations and 400 component tests on the original 900 task–seed pairs. Each task contributed one pair. Operators knew drift was possible and could carry experience across three tasks within a context. These observations cannot isolate the effect of online adaptation.

== Language instructions

The 30 LIBERO episodes brought the separate live total to 57. Operators completed 25 instructions, including 10/10 in Spatial, 9/10 in Object and 6/10 in Goal. In one Spatial episode the gripper lifted the ramekin with the bowl. The operator set both down, grasped the rim farther from the ramekin and placed the bowl alone on the plate.

When asked for alphabet soup, the operator put tomato sauce in the basket. The middle drawer ended 135.44 mm open. Success required more than 140 mm. The plate push and stove activation never met their predicates. The wine bottle satisfied the rack predicate for 22 ticks in total, but the predicate was false at the end. With one starting state per instruction and context shared within suites, these counts describe the tested sequences and do not support a direct benchmark ranking.
