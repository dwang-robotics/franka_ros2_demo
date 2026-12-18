"""Run on Windows with Isaac Sim's Jazzy: python -m unittest discover tests"""
import os
import struct
import sys
import tempfile
import unittest
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, ROOT)
import _jazzy

_jazzy.setup()
from franka_ros2_demo.image_saver import write_png


class WritePngTest(unittest.TestCase):
    def test_roundtrip(self):
        w, h = 3, 2
        rgb = bytes(range(w * h * 3))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.png")
            write_png(path, w, h, rgb)
            with open(path, "rb") as f:
                data = f.read()
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        pos, idat, ihdr = 8, b"", None
        while pos < len(data):
            n = struct.unpack(">I", data[pos:pos + 4])[0]
            tag, body = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + n]
            self.assertEqual(struct.unpack(">I", data[pos + 8 + n:pos + 12 + n])[0], zlib.crc32(tag + body) & 0xFFFFFFFF)
            if tag == b"IHDR":
                ihdr = struct.unpack(">IIBBBBB", body)
            elif tag == b"IDAT":
                idat += body
            pos += 12 + n
        self.assertEqual(ihdr, (w, h, 8, 2, 0, 0, 0))
        raw = zlib.decompress(idat)
        rows = [raw[i * (w * 3 + 1) + 1:(i + 1) * (w * 3 + 1)] for i in range(h)]
        self.assertEqual(b"".join(rows), rgb)


if __name__ == "__main__":
    unittest.main()
