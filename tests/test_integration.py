import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from djcam.controller import Controller
from djcam.process import Process, Tools
from djcam.window import Window

APP = QApplication.instance() or QApplication([])
APP.setQuitOnLastWindowClosed(False)
APP.setStyle("Fusion")
FIXTURE = str(Path(__file__).with_name("tool_fixture.py"))


def wait_for(predicate, seconds=6):
    deadline = time.monotonic() + seconds
    loop = QEventLoop()
    while not predicate():
        if time.monotonic() > deadline:
            raise AssertionError("État attendu non atteint dans le délai imparti")
        QTimer.singleShot(15, loop.quit)
        loop.exec()


class SessionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.now = 100
        self.c = Controller(Tools(sys.executable, sys.executable), self.folder, lambda: self.now)
        self.window = Window(self.c, self.folder)
        self.window.show()
        self.usb("A1")
        original = Process.start
        folder = str(self.folder)

        def run(job, program, args, timeout=8000):
            return original(job, program, [FIXTURE, folder, *args], timeout)

        self.enterContext(patch.object(Process, "start", run))
        self.addCleanup(self.close_window)

    def close_window(self):
        if not self.window.done:
            self.window.close()
            wait_for(lambda: self.window.done)
        self.assertFalse(any(job.busy for job in self.c.jobs))

    def usb(self, serial, state="device", confirmation=None):
        data = f"{serial} {state} model:USB_test" if serial else ""
        (self.folder / "devices").write_text(data)
        (self.folder / "serial").write_text(confirmation or serial)

    def poll(self):
        self.now += 4
        self.c.tick()
        wait_for(lambda: not self.c.probe.busy)

    def start_stream(self):
        self.poll()
        self.c.tick()
        wait_for(lambda: self.c.ready and self.c.health.level is not None)
        win = self.window
        self.assertTrue(win.action.isEnabled())
        self.assertTrue(win.profiles["Live DJ"].isChecked())
        win.profiles["Performance"].click()
        win.rotation.setCurrentIndex(1)
        win.camera.setCurrentIndex(win.camera.findData("2"))
        win.zoom.setValue(0.6)
        self.assertEqual(self.c.health.temperature, 31.5)
        win.action.click()
        wait_for(lambda: self.c.streaming)
        self.assertEqual(self.c.fps, 30)
        self.assertEqual(self.c.settings.fps, 60)
        self.assertFalse(win.rate.isEnabled())

    def test_disconnect_and_resume(self):
        self.start_stream()
        self.usb("")
        self.poll()
        self.assertIsNone(self.c.device)
        self.assertIsNone(self.c.health.level)
        self.assertTrue(self.c.streaming)
        (self.folder / "crash").touch()
        wait_for(lambda: not self.c.video.busy)
        (self.folder / "crash").unlink()
        self.assertEqual(self.c.reconnects, 0)
        self.usb("B2")
        self.poll()
        self.assertIsNone(self.c.device)
        self.assertFalse(self.c.video.busy)
        self.usb("A1")
        self.poll()
        self.c.tick()
        wait_for(lambda: self.c.streaming)
        self.assertEqual(self.c.reconnects, 1)
        self.assertGreater(self.c.duration, 0)
        first, second = (self.folder / "launches").read_text().splitlines()
        self.assertEqual(first, second)
        for option in ("--camera-fps=60", "--camera-id=2", "--camera-zoom=0.6", "--orientation=90"):
            self.assertIn(option, second)
        self.window.action.click()
        wait_for(lambda: not self.c.video.busy)
        self.poll()
        self.assertFalse(self.c.video.busy)
        self.assertIsNone(self.c.settings)

    def test_watchdog_and_close(self):
        self.start_stream()
        self.now += 11
        self.c.tick()
        wait_for(lambda: not self.c.video.busy)
        self.assertIn("interrompu", self.c.reason)
        self.assertFalse(self.c.streaming)
        self.c.tick()
        self.assertFalse(self.c.video.busy)
        self.now += 3
        self.c.tick()
        wait_for(lambda: self.c.streaming)
        self.assertEqual(self.c.reconnects, 1)
        self.close_window()

    def test_denied_and_unconfirmed(self):
        self.usb("A1", "unauthorized")
        self.poll()
        self.assertIn("Autorisez", self.c.status)
        self.assertFalse(self.window.action.isEnabled())
        self.usb("A1", confirmation="other")
        self.poll()
        self.assertIsNone(self.c.device)
        self.assertFalse(self.c.ready)
        self.assertFalse(self.c.scan.busy)

    def test_adb_failure(self):
        (self.folder / "devices").unlink()
        with self.assertLogs("djcam", level="WARNING"):
            self.poll()
        self.assertIn("indisponible", self.c.status)
        self.usb("A1")
        self.poll()
        self.assertIsNotNone(self.c.device)

    def test_timeout_and_start_failure(self):
        instance = Process(self.c, self.c.probe.child.processEnvironment())
        results = []
        instance.done.connect(lambda code, data: results.append((code, data)))
        instance.start(sys.executable, ["--video"], timeout=100)
        wait_for(lambda: bool(results))
        self.assertEqual(results.pop(), (-1, "Délai dépassé"))
        instance.start(str(self.folder / "absent"), [])
        wait_for(lambda: bool(results))
        self.assertEqual(results[0][0], -1)
