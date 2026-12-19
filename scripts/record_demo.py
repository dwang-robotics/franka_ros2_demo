"""Record /camera/image_raw to an mp4 with ffmpeg (Windows, Isaac Sim's bundled Jazzy).

Usage: python scripts/record_demo.py out.mp4 [seconds] [fps]
Start the sim and the wave node first. Frames are throttled to `fps` (default 25), so the
video plays at the rate it was recorded.
"""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _jazzy

_jazzy.setup()
os.environ["PATH"] = _jazzy.JAZZY + "/lib" + os.pathsep + os.environ.get("PATH", "")
os.environ.setdefault("RMW_IMPLEMENTATION", "rmw_fastrtps_cpp")

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image


class Recorder(Node):
    def __init__(self, out, seconds, fps):
        super().__init__("recorder")
        self.out, self.seconds, self.fps = out, seconds, fps
        self.ff = None
        self.t0 = None
        self.next_t = 0.0
        self.frames = 0
        self.create_subscription(Image, "camera/image_raw", self.on_image, qos_profile_sensor_data)

    def on_image(self, msg):
        if msg.encoding != "rgb8":
            return
        now = time.time()
        if self.ff is None:
            self.t0 = now
            self.ff = subprocess.Popen(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                 "-s", f"{msg.width}x{msg.height}", "-framerate", str(self.fps), "-i", "-",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", self.out],
                stdin=subprocess.PIPE)
        t = now - self.t0
        if t < self.next_t:
            return
        self.next_t += 1.0 / self.fps
        self.ff.stdin.write(bytes(msg.data))
        self.frames += 1
        if t > self.seconds:
            raise SystemExit


def main():
    out = sys.argv[1]
    seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 20.0
    fps = int(sys.argv[3]) if len(sys.argv) > 3 else 25
    rclpy.init()
    node = Recorder(out, seconds, fps)
    try:
        rclpy.spin(node)
    except (SystemExit, KeyboardInterrupt):
        pass
    if node.ff:
        node.ff.stdin.close()
        node.ff.wait()
    print(f"recorded {node.frames} frames to {out}", flush=True)
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
