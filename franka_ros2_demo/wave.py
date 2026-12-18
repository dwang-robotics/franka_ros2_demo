"""Drive the simulated Franka: publish a slow wave to /joint_command, log how /joint_states follows.

Parameters:
    seconds (float, default 0): stop after this many seconds; 0 runs until Ctrl+C.
"""
import math
import time

import rclpy
from rcl_interfaces.msg import ParameterDescriptor
from rclpy.node import Node
from sensor_msgs.msg import JointState

HOME = {  # a normal ready pose [rad]
    "panda_joint1": 0.0, "panda_joint2": -0.4, "panda_joint3": 0.0, "panda_joint4": -2.2,
    "panda_joint5": 0.0, "panda_joint6": 1.8, "panda_joint7": 0.8,
    "panda_finger_joint1": 0.04, "panda_finger_joint2": 0.04,
}


class Wave(Node):
    def __init__(self):
        super().__init__("franka_wave")
        # dynamic typing so `-p seconds:=20` (an integer) works as well as 20.0
        self.seconds = float(self.declare_parameter(
            "seconds", 0.0, ParameterDescriptor(dynamic_typing=True)).value)
        self.pub = self.create_publisher(JointState, "joint_command", 10)
        self.create_subscription(JointState, "joint_states", self.on_state, 10)
        self.t0 = time.time()
        self.target = dict(HOME)
        self.state = {}
        self.states_seen = 0
        self.create_timer(0.02, self.send)  # 50 Hz commands
        self.create_timer(1.0, self.report)

    def send(self):
        t = time.time() - self.t0
        ramp = min(t / 3.0, 1.0)  # ease in over 3 s
        self.target["panda_joint1"] = HOME["panda_joint1"] + ramp * 0.6 * math.sin(2 * math.pi * t / 6)
        self.target["panda_joint4"] = HOME["panda_joint4"] + ramp * 0.4 * math.sin(2 * math.pi * t / 4)
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = list(self.target)
        msg.position = list(self.target.values())
        self.pub.publish(msg)

    def on_state(self, msg):
        self.state = dict(zip(msg.name, msg.position))
        self.states_seen += 1

    def report(self):
        t = time.time() - self.t0
        if not self.state:
            self.get_logger().info(f"t={t:4.1f}s  no /joint_states yet")
        else:
            parts = [f"{j[-6:]}: cmd {self.target[j]:+.3f} meas {self.state.get(j, float('nan')):+.3f}"
                     for j in ("panda_joint1", "panda_joint4")]
            self.get_logger().info(f"t={t:4.1f}s  states/s~{self.states_seen:3d}  " + "  |  ".join(parts))
        self.states_seen = 0
        if self.seconds and t > self.seconds:
            raise SystemExit


def main(args=None):
    rclpy.init(args=args)
    node = Wave()
    try:
        rclpy.spin(node)
    except (SystemExit, KeyboardInterrupt):
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
