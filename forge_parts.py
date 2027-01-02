#!/usr/bin/env python3
# THE FORGE  |  Copyright (c) 2026 Yannie D. Forest. All rights reserved.
# NO LICENCE IS GRANTED. See LICENCE.txt.
"""The Forge 678, with 679's Clavis · the page and the apps it carries, kept in each repository in files that GitHub keeps.

GitHub keeps no file over 100 MiB. From 678 the apps The Forge carries (Ingenium, Carpe Diem, Inkwell and its own lean page)
are together larger than that, so each of its repositories keeps The Forge in the form its Mac project has kept since 644:

  the_forge.html                 the quick page: each carried app's block empty in its place, naming its part
                                 (data-defer="the_forge_parts/<id>.txt"), so the page opens without reading them
  the_forge_parts/<id>.txt       each part: the block's text exactly. A part longer than LIMIT is kept in pieces,
                                 <id>.1.txt, <id>.2.txt and on, each no longer than LIMIT
  the_forge_parts/parts.json     the length and SHA-256 of the quick page, of each part and each of its pieces, and of the
                                 full page they make together

Each device's build makes what it needs from them, every piece checked by its length and SHA-256 before it is used:

  python3 forge_parts.py split THE_FORGE.html OUT_DIR        the repository's form, from the full page (the pass writes it)
  python3 forge_parts.py whole PARTS_DIR                     each part made whole from its pieces in that folder, the pieces
                                                             taken away (the Mac, the iPhone and iPad, and the Fire builds: the
                                                             app serves its folder, and the page fetches a part the first time
                                                             it is wanted)
  python3 forge_parts.py join QUICK.html PARTS_DIR OUT.html  the full page again, byte for byte (the Windows build, which then
                                                             makes its own parts from it, quick_split.py)
  python3 forge_parts.py check QUICK.html PARTS_DIR          every part or its pieces there, and as parts.json says

It reads nothing but the files it is given, and writes nothing if a check fails."""
import hashlib
import json
import os
import re
import sys

LIMIT = 90 * 1000 * 1000
IDS = ("forge-bi-ingenium", "forge-bi-cd", "forge-bi-self", "forge-bi-inkwell", "forge-bi-clavis")  # 679: Clavis
DIR = "the_forge_parts"
LIST = "parts.json"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def place(ident):
    return b' data-defer="' + DIR.encode() + b"/" + ident.encode() + b'.txt"></script>'


def put_back(page, parts):
    """the full page from the quick page and {id: text}"""
    for ident in IDS:
        a = place(ident)
        if page.count(a) != 1:
            sys.exit("%s: its place was not found once in the quick page" % ident)
        page = page.replace(a, b">" + parts[ident] + b"</script>", 1)
    return page


def take_out(full):
    """(quick page, {id: text}) from the full page: the quick page forge_quick_split.py (644) makes, byte for byte"""
    if b'id="forge-bi-meta"' not in full:
        sys.exit("give the full page (it carries its apps)")
    page, parts = full, {}
    for ident in IDS:
        ms = list(re.finditer(rb'(<script\b[^>]*\bid="' + ident.encode() + rb'"[^>]*)>([^<]*)</script>', page))
        if len(ms) != 1:
            sys.exit("%s: found %d times in the page, not once" % (ident, len(ms)))
        m = ms[0]
        if b"data-defer=" in m.group(1):
            sys.exit(ident + " is already kept beside the page: give the full page")
        if not re.fullmatch(rb"[A-Za-z0-9+/=]+", m.group(2)):
            sys.exit(ident + ": not the text of a carried app")
        parts[ident] = m.group(2)
        page = page[:m.start()] + m.group(1) + place(ident)[:-len(b"></script>")] + b"></script>" + page[m.end():]
    if put_back(page, parts) != full:
        sys.exit("the parts put back do not give the full page again")
    return page, parts


def pieces_of(ident, body):
    if len(body) <= LIMIT:
        return [(ident + ".txt", body)]
    return [("%s.%d.txt" % (ident, k + 1), body[i:i + LIMIT]) for k, i in enumerate(range(0, len(body), LIMIT))]


def read_list(parts_dir):
    p = os.path.join(parts_dir, LIST)
    try:
        lst = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit("%s cannot be read (%s)" % (p, e))
    if lst.get("format") != "forge-parts" or sorted(x["id"] for x in lst.get("parts", [])) != sorted(IDS):
        sys.exit(p + " is not The Forge's list of its parts")
    return lst


def read_part(parts_dir, part):
    """a part's text, from its whole file if there and right, else from its pieces, each checked"""
    whole = os.path.join(parts_dir, part["id"] + ".txt")
    if os.path.isfile(whole) and os.path.getsize(whole) == part["size"]:
        b = open(whole, "rb").read()
        if sha(b) == part["sha256"]:
            return b
    got = []
    for pc in part["pieces"]:
        p = os.path.join(parts_dir, pc["name"])
        if not os.path.isfile(p):
            sys.exit("%s is missing" % p)
        b = open(p, "rb").read()
        if len(b) != pc["size"] or sha(b) != pc["sha256"]:
            sys.exit("%s is not the piece parts.json names (length or fingerprint)" % p)
        got.append(b)
    b = b"".join(got)
    if len(b) != part["size"] or sha(b) != part["sha256"]:
        sys.exit("%s: its pieces together are not the part parts.json names" % part["id"])
    return b


def cmd_split(src, out_dir):
    full = open(src, "rb").read()
    page, parts = take_out(full)
    lst = {"format": "forge-parts", "limit": LIMIT,
           "page": {"size": len(full), "sha256": sha(full)},
           "quick": {"size": len(page), "sha256": sha(page)}, "parts": []}
    files = []
    for ident in IDS:
        ps = pieces_of(ident, parts[ident])
        lst["parts"].append({"id": ident, "size": len(parts[ident]), "sha256": sha(parts[ident]),
                             "pieces": [{"name": n, "size": len(b), "sha256": sha(b)} for n, b in ps]})
        files += ps
    pd = os.path.join(out_dir, DIR)
    os.makedirs(pd, exist_ok=True)
    named = set(n for n, _ in files) | {LIST}
    for n in os.listdir(pd):   # a part or piece of an earlier build that is no longer named
        if n not in named and re.fullmatch(r"forge-bi-[a-z]+(\.\d+)?\.(txt|js)", n):
            os.remove(os.path.join(pd, n))
    for n, b in files:
        open(os.path.join(pd, n), "wb").write(b)
    open(os.path.join(pd, LIST), "w", encoding="utf-8", newline="\n").write(json.dumps(lst, indent=1) + "\n")
    open(os.path.join(out_dir, "the_forge.html"), "wb").write(page)
    print("quick page %.1f MB (full page %.1f MB, sha256 %s); %s" % (len(page) / 1e6, len(full) / 1e6, sha(full)[:16], "; ".join(
        "%s %.1f MB%s" % (p["id"], p["size"] / 1e6, " in %d pieces" % len(p["pieces"]) if len(p["pieces"]) > 1 else "")
        for p in lst["parts"])))


def cmd_whole(parts_dir):
    lst = read_list(parts_dir)
    texts = {p["id"]: read_part(parts_dir, p) for p in lst["parts"]}   # every part checked before anything is written
    for p in lst["parts"]:
        whole = os.path.join(parts_dir, p["id"] + ".txt")
        if not (os.path.isfile(whole) and os.path.getsize(whole) == p["size"] and sha(open(whole, "rb").read()) == p["sha256"]):
            open(whole, "wb").write(texts[p["id"]])
        for pc in p["pieces"]:
            q = os.path.join(parts_dir, pc["name"])
            if pc["name"] != p["id"] + ".txt" and os.path.isfile(q):
                os.remove(q)
    print("%d parts whole in %s: %s" % (len(texts), parts_dir, ", ".join("%s %.1f MB" % (k, len(v) / 1e6) for k, v in texts.items())))


def cmd_join(quick, parts_dir, out):
    lst = read_list(parts_dir)
    page = open(quick, "rb").read()
    if len(page) != lst["quick"]["size"] or sha(page) != lst["quick"]["sha256"]:
        sys.exit("%s is not the quick page parts.json names" % quick)
    full = put_back(page, {p["id"]: read_part(parts_dir, p) for p in lst["parts"]})
    if len(full) != lst["page"]["size"] or sha(full) != lst["page"]["sha256"]:
        sys.exit("the page made from the parts is not the full page parts.json names")
    open(out, "wb").write(full)
    print("the full page made again: %.1f MB, sha256 %s" % (len(full) / 1e6, sha(full)[:16]))


def cmd_check(quick, parts_dir):
    lst = read_list(parts_dir)
    page = open(quick, "rb").read()
    if len(page) != lst["quick"]["size"] or sha(page) != lst["quick"]["sha256"]:
        sys.exit("%s is not the quick page parts.json names" % quick)
    for p in lst["parts"]:
        read_part(parts_dir, p)
        if page.count(place(p["id"])) != 1:
            sys.exit("%s: its place was not found once in the quick page" % p["id"])
    print("the quick page and its %d parts are as parts.json names them" % len(lst["parts"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["split"] and len(a) == 3:
        cmd_split(a[1], a[2])
    elif a[:1] == ["whole"] and len(a) == 2:
        cmd_whole(a[1])
    elif a[:1] == ["join"] and len(a) == 4:
        cmd_join(a[1], a[2], a[3])
    elif a[:1] == ["check"] and len(a) == 3:
        cmd_check(a[1], a[2])
    else:
        sys.exit(__doc__)
