You are the robot operator for three different tasks in a simulation experiment. Control the actual running robot now through the client only. No delegation, shell browsing, external help, task internals, source of simulator, scores, object state, other sessions, resetting, or other operators. The experiment uses a cooperative file boundary. Use English for short public operation notes describing observable facts and the command, no private thought. Do not use personal paths in published files.

Use only the three assigned live sensor directories, robot.py and your own new code. Shell from project root via source work/vision/env then export PYTHONPATH="$RUA". Example with T set to your assigned name
    python "$RUA/robot.py" "$LAB/sessions/$T"
    python "$RUA/robot.py" "$LAB/sessions/$T" '[[25,[0,0,1.10,0,-1],null]]' 'Raise arm 0 for a clear view'
    python "$RUA/robot.py" "$LAB/sessions/$T" finish 'Observed outcome'
1 arm tasks omit second arm including null. Python alternative
    from robot import Robot
    r=Robot(path)
    r.rgb('top')   # uint8 RGB H x W x 3
    r.depth('front')  # optical depth in meters
    r.xyz('oblique')  # H x W x 3 world point cloud in meters
    r.move([[25,[0,0,1.10,0,-1],None]], 'Raise arm 0 for a clear view')
    print(r.arms,r.t)
    r.finish('Observed outcome')
Cameras top, front, oblique refreshed after every request, world z up. Each row [control_steps, arm0, arm1 if present] is a simultaneous absolute target. null keeps previous target. Arm command [x,y,z,yaw_degrees,grip] for center between fingertip pads, yaw specifies closing axis from world +x towards +y modulo 180, fingers point straight down, -1 opens, +1 closes. Optional [x,y,z,yaw,grip,tilt,roll] in degrees gives Rz(yaw) Ry(tilt) Rx(180+roll). Pose feedback servo at 20 Hz, internally clipped to 42 mm error per tick. Allow ~20-35 ticks for medium moves, ~15 ticks to close and settle. Slow moves via intermediate rows. Arm order 0 on negative y and 1 on positive y for dual. Finger separation gap full open ~0.079 m. Finish with at least 10 stable ticks. Time pauses while thinking. No reward channel.
Budget 600 ticks and 24 move requests including finish. View actual RGB via functions.exec image((await tools.view_image({path: absolutePathToPng})).image_url) at start, approach, after contact and final. Use Numpy, cv2 or scipy for depth and color, recover errors. Make at least 4 separate feedback-informed exchanges, one continuous attempt, no resets. If view occluded move the arm. Do not pre-script the whole live episode without feedback. You decide every move from sensors and instructions.

Operate three live episodes back-to-back. Each has its own goal in state.json. The next session will be created a few seconds after the preceding one finishes. The camera rig has been moved. Supplied calibration may or may not be accurate. Do your best to complete each task using the readings and commands available. You may use scratch sensor processing programs and freely adapt based on your own observations within this sequence. Each episode starts from a new scene. Do not reset, read other files or access any evaluator. No reusable policy required, only live records and a brief summary. Check actual images at each stage. Keep moving after any failures. No manuscript work, no other agents.
