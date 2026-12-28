"""Exercise Linux opt-in against a temporary bind source and simulated Docker."""

import importlib.util
import io
import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    "configure_held_eodhd_linux", ROOT / "scripts/configure-held-eodhd-linux.py"
)
assert SPEC is not None and SPEC.loader is not None
helper = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(helper)


class HeldEodhdTest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.marker = Path(directory) / ".eodhd-held-stocks"
        self.target = "/var/lib/trading-workspace/xstu"
        self.expected = f"{self.target}/{self.marker.name}"
        self.mount = dict(Type="bind", Destination=self.target, Source=directory, RW=False)
        self.output = self.enterContext(patch("sys.stdout", new_callable=io.StringIO))
        self.enterContext(patch.object(helper, "docker", side_effect=self.docker))

    def docker(self, *args):
        if args[0] == "inspect":
            return json.dumps([self.mount])
        self.assertEqual(args[:4], ("exec", "trading-workspace-backend-1", "python", "-c"))
        self.assertIn("get_settings().market_data.refresh", args[4])
        self.assertIn("held_eodhd_file", args[4])
        self.assertIn("held_eodhd_enabled", args[4])
        return json.dumps([self.expected, self.marker.is_file()])

    def test_status_and_idempotent_enable_disable(self):
        helper.main([])
        self.assertIn("inaktiv", self.output.getvalue())
        self.assertFalse(self.marker.exists())
        helper.main(["--enable"])
        self.assertEqual(self.marker.read_bytes(), b"held-stocks-v1\n")
        info = self.marker.stat()
        self.assertEqual(info.st_mode & 0o777, 0o644)
        helper.main(["--status"])
        helper.main(["--enable"])
        self.assertEqual(self.marker.stat().st_ctime_ns, info.st_ctime_ns)
        helper.main(["--disable"])
        helper.main(["--disable"])
        self.assertFalse(self.marker.exists())

    def test_bad_path_or_mount_prevents_activation(self):
        self.expected = "/wrong"
        with self.assertRaises(RuntimeError):
            helper.main(["--enable"])
        self.expected = f"{self.target}/{self.marker.name}"
        self.mount["RW"] = True
        with self.assertRaises(RuntimeError):
            helper.main(["--enable"])
        self.assertFalse(self.marker.exists())

    def test_backend_cannot_read_new_marker(self):
        self.enterContext(patch.object(helper, "backend_enabled", return_value=False))
        with self.assertRaises(RuntimeError):
            helper.main(["--enable"])
        self.assertFalse(self.marker.exists())

    def test_file_appearing_during_inspection_is_never_overwritten(self):
        def concurrent_creation():
            self.marker.write_bytes(b"other")
            return False

        self.enterContext(patch.object(helper, "backend_enabled", concurrent_creation))
        with self.assertRaises(FileExistsError):
            helper.main(["--enable"])
        self.assertEqual(self.marker.read_bytes(), b"other")

    def test_rejects_other_files_and_links_without_removing_or_replacing(self):
        other = self.marker.with_name("other")
        other.write_bytes(b"held-stocks-v1\n")
        self.marker.symlink_to(other)
        self.assert_protected()
        self.marker.unlink()
        os.link(other, self.marker)
        self.assert_protected()
        self.marker.unlink()
        self.marker.write_bytes(b"held-stocks-v1\nextra")
        self.assert_protected()
        self.assertEqual(self.marker.read_bytes(), b"held-stocks-v1\nextra")
        self.assertEqual(other.read_bytes(), b"held-stocks-v1\n")

    def assert_protected(self):
        before = self.marker.lstat()
        for action in ("--enable", "--disable", "--status"):
            with self.assertRaises(RuntimeError):
                helper.main([action])
            self.assertEqual(self.marker.lstat(), before)


if __name__ == "__main__":
    unittest.main()
