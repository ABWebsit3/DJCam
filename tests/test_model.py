import subprocess
import unittest

from djcam.model import FPS_LINE, PRESETS, TITLE, Battery, Settings, battery, cameras, devices, elapsed
from djcam.process import Tools


class Contracts(unittest.TestCase):
    def test_presets(self):
        self.assertEqual(
            list(PRESETS.values()),
            [("1280x720", 30, 4), ("1920x1080", 30, 8), ("1920x1080", 60, 16), ("3840x2160", 30, 24)],
        )
        self.assertEqual(Settings(), Settings(*PRESETS["Live DJ"]))
        for profile in PRESETS.values():
            size, fps, mbps = profile
            args = Settings(*profile).arguments("USB123")
            self.assertTrue(
                {
                    "--video-source=camera",
                    "--video-codec=h264",
                    "--video-buffer=0",
                    "--no-control",
                    "--no-audio",
                    "--window-borderless",
                    f"--window-title={TITLE}",
                    "--serial=USB123",
                    f"--camera-size={size}",
                    f"--camera-fps={fps}",
                    f"--video-bit-rate={mbps}M",
                    "--print-fps",
                }.issubset(args)
            )
            self.assertFalse(any("--time-limit" in a or "--tcpip" in a for a in args))

    def test_lens_and_rotation(self):
        args = Settings(camera="2", rotation=270, zoom=0.6).arguments("abc")
        self.assertIn("--camera-id=2", args)
        self.assertIn("--camera-zoom=0.6", args)
        self.assertIn("--orientation=270", args)
        self.assertFalse(any(a.startswith("--camera-facing") for a in args))
        self.assertIn("--camera-facing=front", Settings(camera="front").arguments("abc"))

    def test_adb(self):
        result = devices("""* daemon started successfully
List of devices attached
a1 device product:any model:Appareil_test transport_id:1
b2 unauthorized usb:4-1
c3 offline
emulator-5554 device
192.0.2.1:5555 device
adb-123-m._adb-tls-connect._tcp device
""")
        self.assertEqual([d.state for d in result], ["device", "unauthorized", "offline"])
        self.assertEqual(result[0].model, "Appareil test")
        for invalid in ("192.0.2.1:5555", "emulator-5554", "adb-x-adb-tls-connect", ""):
            with self.assertRaises(ValueError):
                Settings().arguments(invalid)

    def test_lens_list(self):
        result = cameras("""[server] INFO: List of cameras:
    --camera-id=0    (back, 4096x3072, fps={15, 30, 60}, zoom-range=[0,5, 6])
        - 1920x1080
        - 1280x720
      High speed capture (--camera-high-speed):
        - 640x480 (fps={120, 240})
    --camera-id=1    (front, 2000x1500)
        - 1280x720
""")
        self.assertEqual(result[0].sizes, ["1920x1080", "1280x720"])
        self.assertEqual(result[0].fps, {15, 30, 60})
        self.assertEqual(result[0].zoom, (0.5, 6))
        self.assertEqual(result[1].facing, "front")
        self.assertEqual(result[1].sizes, ["1280x720"])
        self.assertIsNone(result[1].zoom)
        self.assertEqual(cameras("access denied"), [])

    def test_telemetry(self):
        b = battery("  level: 40\r\n  scale: 200\r\n  status: 2\r\n  temperature: 422\r\n")
        self.assertEqual(b, Battery(20, 42.2, "En charge"))
        self.assertEqual(len(b.alerts), 2)
        self.assertEqual(battery("  status: 5\nlevel: 100").charge, "Pleine")
        self.assertEqual(battery("Permission denied"), Battery())
        self.assertIsNone(battery("scale: 0\nlevel: 0").level)
        self.assertEqual(elapsed(5 * 3600 + 2), "05:00:02")
        self.assertEqual(elapsed(90000), "25:00:00")

    def test_rendered_fps_only(self):
        self.assertIsNone(FPS_LINE.fullmatch("[server] INFO: Camera configured for 30 fps"))
        self.assertEqual(FPS_LINE.fullmatch("INFO: 28 fps (+2 frames skipped)")[1], "28")

    @unittest.skipIf(Tools.locate().missing(), "Distribution native absente")
    def test_official_cli(self):
        tools = Tools.locate()

        def run(exe, *args):
            return subprocess.check_output(
                [exe, *args], text=True, encoding="utf-8", errors="replace", timeout=10
            )

        self.assertIn("scrcpy 5.1", run(tools.scrcpy, "--version"))
        self.assertIn("37.0.4", run(tools.adb, "version"))
        help_text = run(tools.scrcpy, "--help")
        required = (
            ["--list-camera-sizes"]
            + Settings().arguments("usb")
            + Settings(camera="0", zoom=1.5).arguments("usb")
        )
        for arg in required:
            self.assertIn(arg.split("=")[0], help_text)
