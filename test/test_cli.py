import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class CliTests(unittest.TestCase):
    def run_script(self, script, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                              capture_output=True, text=True,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})

    def test_conversion_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.csv"
            dest = Path(directory) / "poses.tum"
            source.write_text("1,0,0,0,1,0,0,0\n")
            dest.write_text("existing")
            result = self.run_script("euroc_to_tum.py", source, dest)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(dest.read_text(), "existing")

    def test_invalid_conversion_removes_partial_output(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.csv"
            dest = Path(directory) / "poses.tum"
            source.write_text("1,0,0,0,1,0,0,0\ninvalid\n")
            result = self.run_script("euroc_to_tum.py", source, dest)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(dest.exists())

    def test_metadata_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            metadata = Path(directory) / "metadata.yaml"
            original = ("rosbag2_bagfile_information:\n"
                        "  version: 9\n  storage_identifier: sqlite3\n"
                        "  topics_with_message_count:\n"
                        "  - topic_metadata:\n      offered_qos_profiles: []\n")
            metadata.write_text(original)
            self.assertEqual(self.run_script("humble_metadata.py", metadata).returncode, 0)
            self.assertEqual(metadata.read_text(), original)
            result = self.run_script("humble_metadata.py", metadata, "--apply")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(metadata.with_name("metadata.yaml.bak").read_text(), original)
            self.assertIn("version: 5", metadata.read_text())


if __name__ == "__main__":
    unittest.main()