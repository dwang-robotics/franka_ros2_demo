"""Run a package module with Isaac Sim's bundled ROS 2 Jazzy rclpy (Windows).
Usage: python win_run.py franka_ros2_demo.wave [--ros-args ...]
"""
import os
import runpy
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _jazzy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_jazzy.setup()
os.environ["PATH"] = _jazzy.JAZZY + "/lib" + os.pathsep + os.environ.get("PATH", "")
os.environ.setdefault("RMW_IMPLEMENTATION", "rmw_fastrtps_cpp")
sys.path.insert(0, ROOT)

module = sys.argv[1]
sys.argv = [module] + sys.argv[2:]
runpy.run_module(module, run_name="__main__")
