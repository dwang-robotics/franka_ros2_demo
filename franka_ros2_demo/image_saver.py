"""Subscribe to /camera/image_raw, log the frame rate, and save one frame as a PNG (standard library only).

Parameters:
    out_path (str, default "camera_frame.png"): where to write the PNG.
    save_after (int, default 30): save the Nth frame received.
"""
import struct
import time
import zlib

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image


def write_png(path, width, height, rgb):
    raw = b"".join(b"\x00" + rgb[y * width * 3:(y + 1) * width * 3] for y in range(height))

    def chunk(tag, data):
        body = struct.pack(">I", len(data)) + tag + data
        return body + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


class ImageSaver(Node):
    def __init__(self):
        super().__init__("image_saver")
        self.out_path = self.declare_parameter("out_path", "camera_frame.png").value
        self.save_after = self.declare_parameter("save_after", 30).value
        self.count = 0
        self.window_count = 0
        self.saved = False
        self.create_subscription(Image, "camera/image_raw", self.on_image, qos_profile_sensor_data)
        self.create_timer(2.0, self.report)
        self.t_last = time.time()

    def on_image(self, msg):
        self.count += 1
        self.window_count += 1
        if self.count == 1:
            self.get_logger().info(f"first frame: {msg.width}x{msg.height} {msg.encoding}")
        if self.count == self.save_after and not self.saved and msg.encoding == "rgb8":
            write_png(self.out_path, msg.width, msg.height, bytes(msg.data))
            self.saved = True
            self.get_logger().info(f"saved frame {self.count} to {self.out_path}")
        elif self.count == self.save_after and msg.encoding != "rgb8":
            self.get_logger().warn(f"not saving: encoding is {msg.encoding}, only rgb8 is supported")

    def report(self):
        now = time.time()
        fps = self.window_count / (now - self.t_last)
        self.t_last, self.window_count = now, 0
        if self.count == 0:
            self.get_logger().info("no /camera/image_raw yet")
        else:
            self.get_logger().info(f"camera ~{fps:.0f} frames/s ({self.count} total)")


def main(args=None):
    rclpy.init(args=args)
    node = ImageSaver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
