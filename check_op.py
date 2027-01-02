#!/usr/bin/env python3
# THE FORGE  |  Copyright (c) 2026 Yannie D. Forest. All rights reserved.
# NO LICENCE IS GRANTED. See LICENCE.txt.
"""The Forge 679 · The Offline Project The Forge carries, checked before it goes into an app.

Her word (2 January 2027): "Carry it whole". Every device's build runs this on the folder the_offline_project beside The Forge's page:
every file op_files.json names is there with its length and SHA-256, and the hall carries the Author Studio with its Author key and
both editing rules (her words of 1 January 2027, of the studio: "please make sure that this does not happen again"). If anything
fails, the build stops, so no release carries the Offline Project broken or without its studio.

usage: check_op.py THE_OFFLINE_PROJECT_DIR"""
import hashlib
import json
import os
import sys

if len(sys.argv) != 2:
    sys.exit(__doc__)
d = sys.argv[1]
try:
    lst = json.load(open(os.path.join(d, "op_files.json"), encoding="utf-8"))
except Exception as e:
    sys.exit("check_op: op_files.json could not be read: %s" % e)
if lst.get("format") != "forge-offline-project" or not lst.get("files"):
    sys.exit("check_op: op_files.json is not The Forge's list of The Offline Project")
bad = []
for f in lst["files"]:
    p = os.path.join(d, *f["path"].split("/"))
    if not os.path.isfile(p):
        bad.append(f["path"] + " is missing")
        continue
    if os.path.getsize(p) != f["size"]:
        bad.append(f["path"] + " has the wrong length")
        continue
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    if h.hexdigest() != f["sha256"]:
        bad.append(f["path"] + " has the wrong fingerprint")
hall = open(os.path.join(d, "index.html"), encoding="utf-8").read() if os.path.isfile(os.path.join(d, "index.html")) else ""
for mark, what in (('"author": true', "the author's switch, on"), ('id="ops-js"', "the Author Studio"), ('akey.id = "authorKey"', "the Author key"),
                   ("function fixedMode()", "the editing rules, Strict and Flexible"), ("forge-back-js", "the key back to The Forge"), ("forge-look-js", "The Forge's look, Day or Night, taken by the hall")):
    if mark not in hall:
        bad.append("the hall lacks " + what)
if bad:
    print("check_op: " + "; ".join(bad[:12]) + ("; and %d more" % (len(bad) - 12) if len(bad) > 12 else ""))
    sys.exit(1)
print("check_op: The Offline Project %s, whole (%d files, %.1f MB), with its Author Studio, its Author key and both editing rules" % (lst["build"], len(lst["files"]), lst["bytes"] / 1e6))
