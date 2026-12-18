"""Windows version of demo.launch.py, for Isaac Sim's bundled ROS 2 Jazzy (no colcon install there).

Starts the same two nodes as plain processes through scripts/win_run.py, which sets up the bundled rclpy.
    .venv\\Scripts\\python.exe scripts\\run_demo_windows.py seconds:=30 out_path:=C:\\temp\\frame.png
"""
import os
import sys

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, ExecuteProcess, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIN_RUN = os.path.join(ROOT, "scripts", "win_run.py")


def generate_launch_description():
    wave = ExecuteProcess(
        cmd=[sys.executable, WIN_RUN, "franka_ros2_demo.wave", "--ros-args", "-p", ["seconds:=", LaunchConfiguration("seconds")]],
        name="wave", output="screen",
    )
    return LaunchDescription([
        DeclareLaunchArgument("seconds", default_value="0.0", description="stop the wave node after N s (0 = never)"),
        DeclareLaunchArgument("out_path", default_value="camera_frame.png", description="where to save one camera frame"),
        wave,
        # when the wave node finishes (seconds > 0), stop everything
        RegisterEventHandler(OnProcessExit(target_action=wave, on_exit=[EmitEvent(event=Shutdown())])),
        ExecuteProcess(
            cmd=[sys.executable, WIN_RUN, "franka_ros2_demo.image_saver", "--ros-args", "-p", ["out_path:=", LaunchConfiguration("out_path")]],
            name="image_saver", output="screen",
        ),
    ])
