# franka_ros2_demo

A Franka Panda in NVIDIA Isaac Sim, driven from ROS 2 (Jazzy): a Python node sends joint commands, the sim returns joint states and a camera image.

```
                 /joint_command (sensor_msgs/JointState)
  wave node  ---------------------------------------------->  Isaac Sim
  (rclpy)    <----------------------------------------------  (Franka + camera,
  image_saver   /joint_states, /clock, /camera/image_raw        OmniGraph ROS 2 bridge)
```

![The simulated Franka waving, recorded from the sim camera over ROS 2](docs/wave.gif)

Recorded from `/camera/image_raw` while the `wave` node drives the arm. Full 20 s clip: [docs/wave.mp4](docs/wave.mp4). To record your own, with the sim and `wave` running: `python scripts\record_demo.py out.mp4 20` (needs `ffmpeg` on PATH).

## What it does
- `sim/franka_camera_bridge.py` loads the Franka Panda, builds OmniGraph ROS 2 bridge graphs, and publishes `/joint_states`, `/clock` and `/camera/image_raw` (640x480 rgb8). It subscribes to `/joint_command` and drives the arm with an articulation controller.
- `wave` node: publishes a slow sine wave on joints 1 and 4 to `/joint_command` at 50 Hz and logs commanded vs. measured angle once a second.
- `image_saver` node: logs the camera frame rate and saves one frame as a PNG.
- `launch/demo.launch.py` (Linux, after `colcon build`) and `launch/demo_windows.launch.py` start both nodes.

## Measured on my machine (headless, Isaac Sim 5.1.4, Windows 11)
One 20 s run with `wave` and `image_saver` running together against the same sim:
- `/joint_states`: roughly 40-55 messages/s as seen by the node (the sim also renders the camera, which slows it; a camera-free run reached about 75/s).
- `/camera/image_raw`: roughly 37-50 frames/s at 640x480; a saved frame shows the arm.
- Measured joint angles follow the commanded ones with a lag of a fraction of a second, and they track the sine shape (joint 1 swings about +/-0.58 rad, joint 4 between about -2.6 and -1.8 rad). The log samples once a second, so the cmd/meas columns differ by that lag, not by a steady error.
- Nobody watched the arm move (headless); this is from the logged numbers.

## Run it (Windows, Isaac Sim's bundled ROS 2 Jazzy)
Everything here ran on Windows with the rclpy that ships inside Isaac Sim. I did not get Windows <-> WSL DDS discovery to work (raw UDP passed, Fast DDS discovery never connected), so there is no Linux-side live demo.

1. Start the sim (loads in under a minute here; give it longer on a cold start):
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\run_sim.ps1 -Seconds 300
   ```
2. In another terminal, from the repo root (make sure `C:\temp` exists):
   ```powershell
   $env:ROS_DISTRO = "jazzy"
   C:\IsaacLab\.venv\Scripts\python.exe scripts\run_demo_windows.py seconds:=30 out_path:=C:\temp\frame.png
   ```
   The launch stops when the wave node finishes.

Paths assume Isaac Sim installed with pip in `C:\IsaacLab\.venv`; set `ISAAC_JAZZY` to another `.../isaacsim.ros2.core/jazzy` folder to change that.

Known quirks on Windows:
- Under `launch` only the first log line of each node shows up in the console. To see every line, run the nodes directly, one terminal each: `python scripts\win_run.py franka_ros2_demo.wave --ros-args -p seconds:=20` and `python scripts\win_run.py franka_ros2_demo.image_saver --ros-args -p out_path:=C:\temp\frame.png`. (The numbers above came from this direct run.)
- `launch` cannot send SIGINT on Windows, so `image_saver` is killed at shutdown and is reported as `process has died ... exit code 1`. The frame is already saved by then.
- A harmless "cannot create a symlink to latest log directory" warning appears.

## Build as a ROS 2 package (Linux)
```bash
mkdir -p ~/ws/src && cp -r franka_ros2_demo ~/ws/src/ && cd ~/ws
source /opt/ros/jazzy/setup.bash
colcon build
source install/setup.bash
ros2 launch franka_ros2_demo demo.launch.py seconds:=30 out_path:=/tmp/frame.png
```
Tested on Linux (Ubuntu 24.04 in WSL, ROS 2 Jazzy): the package builds with colcon, both executables register, and the launch file starts both nodes and stops on `seconds:=`. NOT tested on Linux: receiving data from the sim, or any message flowing into a node. The sim runs on Windows, and Windows <-> WSL DDS discovery did not work for me, so the Linux nodes only ever logged "no /joint_states yet".

## Notes
- The joint names and command topic match the Franka asset from Isaac Sim's assets folder (`panda_joint1..7`, `panda_finger_joint1/2`).
- Only joints 1 and 4 move; this is a connectivity demo, not a controller.
