"""Start the wave node and the image saver (Linux / after `colcon build`).

    ros2 launch franka_ros2_demo demo.launch.py seconds:=30 out_path:=/tmp/frame.png
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    wave = Node(
        package="franka_ros2_demo", executable="wave", name="franka_wave", output="screen",
        parameters=[{"seconds": ParameterValue(LaunchConfiguration("seconds"), value_type=float)}],
    )
    return LaunchDescription([
        DeclareLaunchArgument("seconds", default_value="0", description="stop the wave node after N s (0 = never)"),
        DeclareLaunchArgument("out_path", default_value="camera_frame.png", description="where to save one camera frame"),
        wave,
        # when the wave node finishes (seconds > 0), stop everything
        RegisterEventHandler(OnProcessExit(target_action=wave, on_exit=[EmitEvent(event=Shutdown())])),
        Node(
            package="franka_ros2_demo", executable="image_saver", name="image_saver", output="screen",
            parameters=[{"out_path": LaunchConfiguration("out_path")}],
        ),
    ])
