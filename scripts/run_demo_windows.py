"""Launch the demo nodes on Windows: python scripts/run_demo_windows.py [seconds:=30] [out_path:=frame.png]"""
import os
import sys

JAZZY = os.environ.get(
    "ISAAC_JAZZY",
    "c:/isaaclab/.venv/lib/site-packages/isaacsim/exts/isaacsim.ros2.core/jazzy",
)
os.add_dll_directory(JAZZY + "/lib")
sys.path.append(JAZZY + "/rclpy")

import launch
from launch.launch_description_sources import PythonLaunchDescriptionSource

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
source = PythonLaunchDescriptionSource(os.path.join(ROOT, "launch", "demo_windows.launch.py"))

args = [tuple(a.split(":=", 1)) for a in sys.argv[1:] if ":=" in a]
service = launch.LaunchService()
service.include_launch_description(
    launch.LaunchDescription([launch.actions.IncludeLaunchDescription(source, launch_arguments=args)])
)
sys.exit(service.run())
