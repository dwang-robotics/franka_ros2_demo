"""Shared setup: make Isaac Sim's bundled ROS 2 Jazzy importable on Windows."""
import os
import sys

JAZZY = os.environ.get(
    "ISAAC_JAZZY",
    "c:/isaaclab/.venv/lib/site-packages/isaacsim/exts/isaacsim.ros2.core/jazzy",
)


def setup():
    os.add_dll_directory(JAZZY + "/lib")
    sys.path.append(JAZZY + "/rclpy")
