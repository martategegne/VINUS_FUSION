import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from humble_metadata import convert


def fixture():
    return {"rosbag2_bagfile_information": {
        "version": 9, "storage_identifier": "sqlite3",
        "topics_with_message_count": [{"topic_metadata": {
            "name": "/imu0", "offered_qos_profiles": [],
            "type_description_hash": "RIHS01_example"}}]}}


class MetadataTests(unittest.TestCase):
    def test_conversion(self):
        info = convert(fixture())["rosbag2_bagfile_information"]
        self.assertEqual(info["version"], 5)
        topic = info["topics_with_message_count"][0]["topic_metadata"]
        self.assertEqual(topic["offered_qos_profiles"], "")
        self.assertNotIn("type_description_hash", topic)

    def test_nonempty_qos_rejected_before_mutation(self):
        doc = fixture()
        doc["rosbag2_bagfile_information"]["topics_with_message_count"][0]["topic_metadata"]["offered_qos_profiles"] = ["profile"]
        original = copy.deepcopy(doc)
        with self.assertRaises(ValueError):
            convert(doc)
        self.assertEqual(doc, original)

    def test_unknown_version_rejected(self):
        doc = fixture()
        doc["rosbag2_bagfile_information"]["version"] = 8
        with self.assertRaises(ValueError):
            convert(doc)