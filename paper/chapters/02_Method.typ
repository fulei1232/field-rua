= Method

== From instructions to feedback control

In each development episode, GPT-6.3 Astra receives a language instruction and operates one or two simulated Panda arms through a Python client. For example, the handover instruction asks arm 0 to pick up a hammer and pass it in the air to arm 1, which must finish holding the handle alone. The operator inspects images, writes and runs code to measure the scene, commands a motion and uses its observed effects to plan the next move. Simulation pauses between requests.

The client exposes overhead, oblique and frontal color and depth (RGB-D) views at $576 times 448$ pixels. It reports optical depth to the nearest millimeter and supplies a three-dimensional point in world coordinates for each pixel. Proprioception includes joint positions, fingertip gap, gripper position and the directions of finger extension and closure. The server reports elapsed steps but withholds object poses, reward and success signals. A cooperative access rule restricts the operator to the client, the assigned sensor files and its own code.

A motion request specifies a sequence of absolute targets and their durations in control steps. For two arms, each row applies simultaneously and can retain either previous target. A target sets the midpoint between the finger pads, the yaw of the closing axis and an open or close command. The fingers point downward by default. Optional tilt and roll permit angled approaches. The server chooses between equivalent jaw orientations by keeping the closing axis within a right angle of its current direction.

At 20 Hz the server measures each gripper pose and recomputes the error to the active target. It limits the translation error vector to 42 mm in length and divides it by 50 mm for the controller input. It converts the relative rotation from current to desired orientation into a rotation vector, divides by 0.5 rad and clips each component to $[-1,1]$. The operator receives fresh images and proprioception after the entire request. Pose feedback continues between visual updates.

After the episode the operator writes a task-specific Python function that can call the same sensing and motion methods on new scenes. The frozen function runs without further model calls. For example, the Stack function fits rectangles to the top faces of the red and green cubes using color and height thresholds across views. It uses the fitted centers and edge directions to plan the grasp and placement. If the measured finger gap after the lift is at most 70% or at least 125% of the estimated side length, the function can reopen the jaws, withdraw and scan again.

== A common correction for three cameras

Let $E_j$ map camera coordinates in view $j$ to the world frame at the nominal mounting. Let $T$ be the rigid displacement of the entire rig, so the new camera pose is $T E_j$. With centered pixel coordinates $(u,v)$ ($v$ upward), focal length $f_j$ in pixels and optical depth $d$, the nominal reconstruction is
$ q = d (u/f_j, v/f_j, -1)^top, quad x = E_j q. $
Here rigid transforms act on points by rotation and translation. The corrected point is $T x$. We estimate this single transform before the first motion, using a reference triplet recorded at the nominal mounting with the arms in their home pose. Tasks with the same robot layout share a reference. Registration uses neither object masks nor robot meshes.

We use the scale-invariant feature transform (SIFT) @lowe with a target of 900 keypoints per grayscale view and a contrast threshold of 0.018. For each new descriptor we search the corresponding reference view and retain a match if the nearest distance is below 0.78 times the second nearest. We sample the point clouds at the rounded pixel locations. A pair of new and reference points $(x_i,y_i)$ enters the pooled set if the reference height lies between 0.6 and 1.7 m and the initial separation is below 0.27 m.

Movable objects can yield descriptor matches that disagree with the rig displacement. We use random sample consensus @ransac with 180 draws of three distinct pairs. For each draw we fit a proper rotation $R$ and translation $t$ by minimizing
$ sum_i norm(R x_i + t - y_i)^2, quad det R = 1. $
We use singular value decomposition of the centered cross-covariance @kabsch and align the centroids by translation. We refit on the largest consensus set within 12 mm, retaining the first in a tie. The sparse estimate defaults to the identity if fewer than four pairs agree.

== Surface refinement and deployment

To favor the stationary arms over objects on the table, we refine the sparse estimate on elevated surfaces with point-to-plane registration @icp. We sample every third reference pixel along each axis above 0.985 m and every fifth new pixel above 0.94 m. Both sets exclude heights above 1.72 m and points beyond 0.78 m along either horizontal axis. We take the cross product of the horizontal and vertical differences between opposite neighbors, retaining magnitudes between $10^(-8)$ and $1.2 times 10^(-4)$ square meters, and normalize it to obtain a surface normal.

At each iteration we map each new point to $p_i$ and find its nearest reference point $y_i$ within radius $r$. With reference normal $n_i$ and center $c=(0,0,1)^top$ in meters, the signed residual and the six coefficients of the linearization are
$ e_i = n_i^top (y_i - p_i), quad
  a_i = ((p_i - c) times n_i, n_i). $
We stack the transposed six-vectors $a_i$ as rows of $A$. To reduce the influence of large residuals, we solve for a rotation vector and translation $delta=(omega,b)$ with diagonal weight matrix $W$ as follows.
$ W_(i i) = (1 + (e_i / (0.22 r))^2)^(-1), $
$ (A^top W A + 10^(-6) I) delta = A^top W e. $
We compose the current estimate on the left with $p mapsto c + R(omega)(p-c) + b$, where $R(omega)$ denotes the incremental rotation. We allow four iterations each at 35 and 16 mm and five at 9 mm. Refinement stops below 80 correspondences or when $norm(delta) < 10^(-5)$ at the finest radius.

The client applies the resulting transform to every nominal point cloud for the rest of the episode. Color, optical depth and the command frame remain unchanged. The estimate relies on overlap with stationary surfaces at reset. Independent camera motions violate the shared transform assumption, and even exact registration cannot restore a surface hidden from the new viewpoint.
