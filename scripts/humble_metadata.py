#!/usr/bin/env python3
"""Adapt an empty-QoS sqlite3 rosbags v9 metadata file for Humble."""
import argparse
from pathlib import Path
import shutil

import yaml


def convert(document):
    info = document["rosbag2_bagfile_information"]
    if info.get("version") != 9 or info.get("storage_identifier") != "sqlite3":
        raise ValueError("Expected version 9 sqlite3 metadata")
    for entry in info["topics_with_message_count"]:
        qos = entry["topic_metadata"].get("offered_qos_profiles")
        if qos not in ([], ""):
            raise ValueError("Nonempty QoS profiles need manual conversion")
    for entry in info["topics_with_message_count"]:
        topic = entry["topic_metadata"]
        topic["offered_qos_profiles"] = ""
        topic.pop("type_description_hash", None)
    info["version"] = 5
    return document


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    document = convert(yaml.safe_load(args.metadata.read_text(encoding="utf-8")))
    if not args.apply:
        print("Conversion validated. Pass --apply to write a backup and update metadata.")
        return
    backup = args.metadata.with_name(args.metadata.name + ".bak")
    with backup.open("xb") as stream:
        stream.write(args.metadata.read_bytes())
    temporary = args.metadata.with_name(args.metadata.name + ".tmp")
    stream = temporary.open("x", encoding="utf-8")
    try:
        with stream:
            yaml.safe_dump(document, stream, sort_keys=False)
        temporary.replace(args.metadata)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    print(f"Updated {args.metadata}; original saved to {backup}")


if __name__ == "__main__":
    main()