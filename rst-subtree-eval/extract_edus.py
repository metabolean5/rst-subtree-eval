"""
Extract EDU strings from BU parser .dis files and write them to matching .edus files.

The BU parser embeds EDU text inline in the .dis format between `_!` markers.
This script pulls them out so each document has a companion .edus file, one EDU per line.

Usage
-----
    python extract_edus.py --dir predictions/bu
    python extract_edus.py --dir predictions/bu --dry-run
"""

import argparse
import os


def extract_edus_from_dis(content):
    edus = []
    for line in content.splitlines():
        if "text _!" in line:
            edus.append(line.split("text _!")[1].split("_!")[0])
    return edus


def process_directory(directory, dry_run=False):
    dis_files = [f for f in os.listdir(directory) if f.endswith(".dis")]
    if not dis_files:
        print(f"No .dis files found in {directory}")
        return

    for filename in dis_files:
        dis_path = os.path.join(directory, filename)
        edus_path = os.path.join(directory, filename.replace(".dis", ".edus"))

        with open(dis_path, encoding="utf-8") as f:
            content = f.read()

        edus = extract_edus_from_dis(content)

        if dry_run:
            print(f"{filename}: {len(edus)} EDUs (dry run, not writing)")
        else:
            with open(edus_path, "w", encoding="utf-8") as f:
                f.write("\n".join(edus) + "\n")
            print(f"{filename}: extracted {len(edus)} EDUs → {os.path.basename(edus_path)}")


def main():
    parser = argparse.ArgumentParser(description="Extract EDUs from BU parser .dis files.")
    parser.add_argument("--dir", required=True, help="Directory containing .dis files")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing files")
    args = parser.parse_args()

    process_directory(args.dir, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
