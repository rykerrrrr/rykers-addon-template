#!/usr/bin/env python3
"""Checks a Rykers Mod data addon the same way the game's addon loader reads it.

    python tools/check_addon.py                 checks every addon folder in this repo
    python tools/check_addon.py <folder> ...    checks those folders (an addon folder, or a repo that holds some)

Exit code 0: no problems. 1: problems found (the game would refuse the addon, or skip a file, line or name).
2: nothing to check. Python 3.8 or newer, standard library only. It only reads files; it never changes anything.

It follows the first addon loader (addons.h, api 0, kinds "list" and "mixed"). What it can't know is which model names
the game's own menu has: a name that the normal menu doesn't offer is skipped in the game, with a line in ViceHook.log.
"""
import os
import stat
import sys

# ---- The loader's numbers (addons.h) -------------------------------------------------------------------------------
API = 0                       # the addon API the game has now
MOST_FILES = 64               # files in one addon folder
MOST_LIST_FILES = 32          # lists\*.txt read in one addon
MOST_FOLDERS = 64             # [folder ...] blocks in one addon
MOST_ITEMS = 256              # things in one folder
MOST_ITEMS_ADDON = 4096       # things in one addon
FILE_BYTES = 256 * 1024       # one text file
ADDON_BYTES = 2 * 1024 * 1024 # all files of one addon
ALL_BYTES = 8 * 1024 * 1024   # the text of all addons together
LINE = 400                    # characters on one line
DEPTH = 3                     # folders inside an addon folder
MOST_NAMES = 300              # files and folders in one addon, all its folders together
KINDS = ("txt", "luau", "wav", "ogg", "png")
IGNORED = ("thumbs.db", "desktop.ini", ".ds_store")
RESERVED = ("sandbox", "admin", "rp-base", "rykers", "rykersmod", "rykers-mod", "ours", "base", "core", "fursuit",
            "override", "chat", "voice", "kerosene", "vicehook", "vodka", "larp")
LATER_KINDS = ("preset", "dupes", "track", "map", "config", "tool", "tab", "thing", "weapon", "plugin", "mode")
UNUSED_KEYS = ("rp_api", "data", "base", "for", "needs", "depends", "files")
TABS = ("props", "vehicles", "people", "animals", "weapons")
DEVICES = ("con", "prn", "aux", "nul", "conin$", "conout$")
# Never in this repo at all: programs, and the game's own file kinds.
FORBIDDEN = ("dll", "asi", "exe", "sys", "scr", "msi", "com", "so", "dylib", "jar",
             "rpf", "ytd", "ydr", "yft", "ybn", "ydd", "ycd", "ymap", "ytyp", "ynv", "awc", "gxt2", "ymt")
# Files a template repo may have beside its addon folders (they are not part of an addon).
REPO_FILES = ("readme.md", "agents.md", "license", "license.txt", "licence", ".gitignore", ".gitattributes")
REPO_FOLDERS = ("tools", ".github", ".git")
REPARSE = 0x400               # FILE_ATTRIBUTE_REPARSE_POINT (a link or junction on Windows)

LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def lower(s):  # like the game: only A-Z change
    return s.translate(LOWER)


def trim(s):  # like the game: spaces and tabs only
    return s.strip(" \t")


def id_ok(s):
    return 1 <= len(s) <= 32 and all("a" <= c <= "z" or "0" <= c <= "9" or c in "-_" for c in s)


def reserved(s):
    return s in RESERVED or s.startswith("rykers-") or s.startswith("rykers_")


def text_ok(s, most):  # plain characters, nothing the game could take for a sign of its own
    return 1 <= len(s) <= most and all(32 <= ord(c) <= 126 and c not in "~<>%\\{}|" for c in s)


def name_ok(s):
    return 1 <= len(s) <= 64 and all("a" <= c <= "z" or "0" <= c <= "9" or c == "_" for c in s)


def is_number(s):
    return s.startswith("0x") or all("0" <= c <= "9" for c in s)


def number_in(s, lo, hi):
    if not s or len(s) > 6 or not all("0" <= c <= "9" for c in s):
        return None
    v = int(s)
    return v if lo <= v <= hi else None


def path_ok(rel):  # rel uses backslashes, like the game
    if not rel or len(rel) > 200 or rel[0] in "\\/" or ":" in rel:
        return False
    parts = rel.split("\\")
    if len(parts) > DEPTH + 1:
        return False
    for part in parts:
        if not part or len(part) > 64 or part in (".", "..") or part[-1] in ". " or "/" in part:
            return False
        if not all(c.isascii() and (c.isalnum() or c in " _-.") for c in part):
            return False
        base = lower(part.split(".")[0]).rstrip(" ")
        if base in DEVICES:
            return False
        if len(base) == 4 and base[:3] in ("com", "lpt") and base[3].isdigit():
            return False
    return True


def is_link(path):
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & REPARSE)


def show(s):  # something from a file, safe to print
    return "".join(c if 32 <= ord(c) < 127 else "?" for c in s[:40])


class Report:
    def __init__(self, name):
        self.name = name
        self.problems = []
        self.notes = []
        self.refused = False
        self.limits = set()

    def refuse(self, why):  # the game would not load the addon at all
        self.refused = True
        self.problems.append("REFUSED: " + why)

    def skip(self, file, line, why):  # the game loads the addon, but skips this (and says so in ViceHook.log)
        where = file if line == 0 else "%s line %d" % (file, line)
        self.problems.append("%s: %s" % (where, why))

    def limit(self, file, line, why):  # a limit was hit: like the game, said once per addon however often it is hit
        if why not in self.limits:
            self.limits.add(why)
            self.skip(file, line, why)

    def note(self, why):  # fine, but good to know
        self.notes.append(why)


# ---- The folder ----------------------------------------------------------------------------------------------------
def walk(top, rel, depth, r, out):
    try:
        names = sorted(os.listdir(os.path.join(top, *rel.split("\\")) if rel else top))
    except OSError as e:
        r.refuse("a folder can't be read (%s)" % e.strerror)
        return
    before = out["names"]
    out["names"] += len(names)
    if before <= MOST_NAMES < out["names"]:
        r.refuse("more than %d files and folders (empty folders count too)" % MOST_NAMES)
    for name in names:
        path = rel + "\\" + name if rel else name
        full = os.path.join(top, *path.split("\\"))
        shown = path.replace("\\", "/")
        if not all(32 <= ord(c) <= 126 for c in name):
            r.refuse("a file name with letters other than a-z, 0-9 and plain signs (%s)" % show(shown))
            continue
        if is_link(full):
            r.refuse("a link or junction inside (%s): links are never followed" % shown)
            continue
        isdir = os.path.isdir(full)
        low = lower(name)
        if not isdir and low in IGNORED:
            r.note("%s is ignored by the game (Windows or macOS makes it)" % shown)
            continue
        if not path_ok(path):
            r.refuse("a name that isn't allowed in an addon (%s)" % show(shown))
            continue
        lowpath = lower(path)
        if lowpath in out["lows"]:
            r.refuse("two names that differ only in upper and lower case (%s)" % shown)
            continue
        out["lows"].add(lowpath)
        if isdir:
            if depth >= DEPTH:
                r.refuse("folders nested too deep (%s): at most %d folders inside the addon folder" % (shown, DEPTH))
                continue
            walk(top, path, depth + 1, r, out)
            continue
        ext = low.rsplit(".", 1)[1] if "." in low else ""
        if ext not in KINDS:
            r.refuse("a file of a kind addons can't hold (%s): only txt, luau, wav, ogg and png" % shown)
            continue
        out["files"].append(path)
        out["bytes"] += os.path.getsize(full)


def read_text(top, rel, r):
    """One text file, whole, as the game reads it. Returns (text, None) or (None, why)."""
    full = os.path.join(top, *rel.split("\\"))
    try:
        st = os.lstat(full)
    except OSError:
        return None, "it can't be opened"
    if is_link(full) or stat.S_ISDIR(st.st_mode):
        return None, "it is a link"
    if st.st_nlink > 1:
        return None, "it is a hard link to another file"
    if st.st_size > FILE_BYTES:
        return None, "it is bigger than 256 KiB (it has %d KiB)" % ((st.st_size + 1023) // 1024)
    try:
        with open(full, "rb") as f:
            data = f.read()
    except OSError:
        return None, "it can't be read"
    if b"\0" in data:
        return None, "it isn't a text file"
    r.read_bytes = getattr(r, "read_bytes", 0) + len(data)
    return data.decode("latin-1"), None  # one character per byte, as the game sees it


def lines_of(text):
    v = text.split("\n")
    v = [l[:-1] if l.endswith("\r") else l for l in v]
    if v and v[0].startswith("\xef\xbb\xbf"):  # the UTF-8 mark
        v[0] = v[0][3:]
    return v


# ---- addon.txt -----------------------------------------------------------------------------------------------------
def read_manifest(top, r, a):
    if not os.path.lexists(os.path.join(top, "addon.txt")):
        return r.refuse("there is no addon.txt")
    text, why = read_text(top, "addon.txt", r)
    if text is None:
        return r.refuse("addon.txt: " + why)
    has = {}
    api = -1
    for n, raw in enumerate(lines_of(text)):
        at = n + 1
        if len(raw) > LINE:
            r.skip("addon.txt", at, "longer than 400 characters: ignored")
            continue
        l = trim(raw)
        if not l or l[0] == "#":
            continue
        if l.startswith("RYKERS "):
            if l != "RYKERS ADDON 1":
                r.refuse("addon.txt line %d: the first line says another kind or version: %s" % (at, show(l)))
            continue
        if "=" not in l:
            r.skip("addon.txt", at, "not a key = value line: ignored")
            continue
        key, v = lower(trim(l[:l.index("=")])), trim(l[l.index("=") + 1:])
        if key == "id":
            if not id_ok(v):
                r.refuse("addon.txt line %d: the id must be 1 to 32 of a-z, 0-9, - and _" % at)
                has["id"] = True
                a["id"] = None
                continue
            a["id"], has["id"] = v, True
        elif key in ("title", "name"):
            if text_ok(v, 32):
                a["title"], has["title"] = v, True
            else:
                r.skip("addon.txt", at, "the title must be 1 to 32 plain characters: ignored")
        elif key == "version":
            p = v.split(".")
            if len(p) == 3 and all(number_in(s, 0, 9999) is not None for s in p):
                a["version"], has["version"] = v, True
            else:
                r.skip("addon.txt", at, "the version must look like 1.2.0: ignored")
        elif key == "author":
            if text_ok(v, 32):
                has["author"] = True
            else:
                r.skip("addon.txt", at, "the author must be 1 to 32 plain characters: ignored")
        elif key == "kind":
            a["kind"], has["kind"] = lower(v), True
        elif key == "api":
            x = number_in(v, 0, 999)
            if x is not None:
                api, has["api"] = x, True
            else:
                r.skip("addon.txt", at, "api must be a whole number: ignored")
        elif key == "spoilers":
            if v in ("yes", "no"):
                a["spoilers"], has["spoilers"] = v == "yes", True
            else:
                r.skip("addon.txt", at, "spoilers must be yes or no (small letters): ignored")
        elif key == "description":
            if not text_ok(v, 200):
                r.skip("addon.txt", at, "the description must be at most 200 plain characters: ignored")
        elif key in ("licence", "license"):
            if not text_ok(v, 32):
                r.skip("addon.txt", at, "the licence must be at most 32 plain characters: ignored")
        elif key in UNUSED_KEYS:
            r.note("addon.txt line %d: '%s' is accepted, but this build doesn't use it yet" % (at, key))
        else:
            r.skip("addon.txt", at, "unknown key '%s': skipped" % show(key))
    for f in ("id", "title", "version", "author", "kind", "api", "spoilers"):
        if f not in has:
            r.refuse("addon.txt has no good %s" % f)
    if "api" in has and api > API:
        r.refuse("it needs a newer Rykers Mod (api %d, the game has %d)" % (api, API))
    kind = a.get("kind")
    if kind is not None and kind not in ("list", "mixed"):
        if kind in LATER_KINDS:
            r.refuse("kind %s isn't read by the game yet (only list and mixed)" % kind)
        else:
            r.refuse("kind '%s' doesn't exist" % show(kind))
    if a.get("spoilers"):
        r.note("spoilers = yes: the addon is hidden while No Spoilers is on")


# ---- lists\*.txt ---------------------------------------------------------------------------------------------------
def read_list(top, rel, r, folders):
    shown = rel.replace("\\", "/")
    text, why = read_text(top, rel, r)
    if text is None:
        return r.skip(shown, 0, "file skipped: " + why)
    lines = lines_of(text)
    n = 0
    while n < len(lines):
        l = trim(lines[n])
        if l and l[0] != "#":
            break
        n += 1
    head = trim(lines[n]).split(" ") if n < len(lines) else []
    if len(head) != 3 or head[0] != "RYKERS":
        return r.skip(shown, n + 1, "no header line RYKERS SPAWNLIST 1: file skipped")
    if head[1] != "SPAWNLIST":
        return r.skip(shown, n + 1, "kind %s isn't read from lists/ by the game: file skipped" % show(head[1]))
    if head[2] != "1":
        return r.skip(shown, n + 1, "SPAWNLIST version %s isn't known to the game: file skipped" % show(head[2]))
    cur = None        # the folder the lines are for
    outside = False   # in a block the game doesn't know: its lines are skipped with it
    for n in range(n + 1, len(lines)):
        at = n + 1
        if len(lines[n]) > LINE:
            r.skip(shown, at, "longer than 400 characters: ignored")
            continue
        l = trim(lines[n])
        if not l or l[0] == "#":
            continue
        if l[0] == "[":
            cur, outside = None, True
            w = trim(l[1:-1]).split(" ") if l[-1] == "]" else []
            if len(w) != 2 or w[0] != "folder":
                r.skip(shown, at, "a block the game doesn't know: skipped with its lines (write [folder <id>])")
                continue
            if not id_ok(w[1]):
                r.skip(shown, at, "a folder id must be 1 to 32 of a-z, 0-9, - and _: skipped with its lines")
                continue
            same = [f for f in folders if f["id"] == w[1]]
            if same:
                folders.remove(same[0])
                r.note("%s line %d: folder %s was already there; this later one wins" % (shown, at, w[1]))
            elif len(folders) >= MOST_FOLDERS:
                r.limit(shown, at, "more than 64 folders in this addon: skipped with its lines")
                continue
            cur = {"id": w[1], "title": w[1], "tab": "props", "parent": "", "file": shown, "line": at, "names": []}
            folders.append(cur)
            outside = False
            continue
        if l.startswith("disable "):
            fid = trim(l[8:])
            same = [f for f in folders if f["id"] == fid]
            if not same:
                r.skip(shown, at, "there is no folder %s to disable" % show(fid))
                continue
            folders.remove(same[0])
            cur, outside = None, False
            continue
        if "=" not in l:
            r.skip(shown, at, "not a key = value line: ignored")
            continue
        if cur is None:
            if not outside:
                r.skip(shown, at, "a line outside any [folder ...] block: ignored")
            continue
        key, v = lower(trim(l[:l.index("=")])), trim(l[l.index("=") + 1:])
        if key == "tab":
            t = lower(v)
            if t in TABS:
                cur["tab"] = t
            else:
                r.skip(shown, at, "tab must be props, vehicles, people, animals or weapons: ignored")
        elif key == "title":
            if text_ok(v, 32):
                cur["title"] = v
            else:
                r.skip(shown, at, "the title must be 1 to 32 plain characters: ignored")
        elif key == "parent":
            if id_ok(v) and v != cur["id"]:
                cur["parent"] = v
            else:
                r.skip(shown, at, "parent must be the id of another folder: ignored")
        elif key == "order":
            if number_in(v, 0, 999) is None:
                r.skip(shown, at, "order must be 0 to 999: ignored")
        elif key == "icon":
            if number_in(v, 0, 255) is None:
                r.skip(shown, at, "icon must be 0 to 255: ignored")
        elif key == "items":
            for piece in v.split(","):
                name = lower(trim(piece))
                if not name:
                    continue
                if len(cur["names"]) >= MOST_ITEMS * 4:
                    r.limit(shown, at, "far more than 256 names in folder %s: the rest skipped" % cur["id"])
                    break
                cur["names"].append((name, shown, at))
        else:
            r.skip(shown, at, "unknown key '%s': skipped" % show(key))


def resolve(r, folders):
    items = 0
    for f in folders:
        if f["parent"] and not any(o["id"] == f["parent"] for o in folders):
            r.skip(f["file"], f["line"], "parent %s isn't a folder of this addon: ignored" % f["parent"])
            f["parent"] = ""
        if f["parent"]:
            r.note("folder %s: parent is checked, but folders are still shown flat" % f["id"])
        if f["tab"] == "weapons":
            r.note("folder %s: weapon names are matched by a guess in this build; check the game's log" % f["id"])
        kept, full = [], False
        for name, file, at in f["names"]:
            if not name_ok(name):
                r.skip(file, at, "'%s' isn't a name (a-z, 0-9 and _ only): skipped" % show(name))
                continue
            if is_number(name):
                r.skip(file, at, "'%s' is a number: things are named by their model names, never by numbers: skipped" % name)
                continue
            if name in kept:
                r.note("%s line %d: '%s' is in folder %s twice; it counts once" % (file, at, name, f["id"]))
                continue
            if len(kept) >= MOST_ITEMS or items >= MOST_ITEMS_ADDON:
                if not full:
                    r.limit(file, at, "more than 256 things in folder %s: the rest skipped" % f["id"] if len(kept) >= MOST_ITEMS
                           else "more than 4096 things in this addon: the rest skipped")
                full = True
                continue
            kept.append(name)
            items += 1
        f["kept"] = kept
        if not kept:
            r.skip(f["file"], f["line"], "folder %s has nothing in it: not shown" % f["id"])
    return items


# ---- One addon -----------------------------------------------------------------------------------------------------
def check_addon(top):
    folder = os.path.basename(os.path.normpath(top))
    r = Report(folder)
    a = {}
    if is_link(top):
        r.refuse("the addon folder is a link or junction (links are never followed)")
        return r, a
    if not id_ok(folder):
        r.refuse("the folder name must be the addon's id: 1 to 32 of a-z, 0-9, - and _ (it is '%s')" % show(folder))
    elif reserved(folder):
        r.refuse("the id %s is reserved for Rykers Mod's own addons" % folder)
    out = {"files": [], "lows": set(), "bytes": 0, "names": 0}
    walk(top, "", 0, r, out)
    if len(out["files"]) > MOST_FILES:
        r.refuse("more than %d files (it has %d)" % (MOST_FILES, len(out["files"])))
    if out["bytes"] > ADDON_BYTES:
        r.refuse("more than 2 MiB of files (it has %.1f MiB)" % (out["bytes"] / 1048576))
    read_manifest(top, r, a)
    if a.get("id") and a["id"] != folder:
        r.refuse("the id in addon.txt (%s) isn't the folder's name (%s)" % (a["id"], show(folder)))
    lists = []
    for f in out["files"]:
        low = lower(f)
        if low.startswith("lists\\") and "\\" not in low[6:] and len(low) >= 10 and low.endswith(".txt"):
            lists.append(f)
        elif low.endswith(".luau"):
            r.note("%s: scripts are not run by this build yet" % f.replace("\\", "/"))
        elif low.endswith((".wav", ".ogg", ".png")):
            r.note("%s: not used by this build yet; it must be your own work, never from a game" % f.replace("\\", "/"))
        elif low not in ("addon.txt", "readme.txt"):
            r.note("%s: the game doesn't read this file (only addon.txt and lists/*.txt)" % f.replace("\\", "/"))
    lists.sort(key=lower)
    folders = []
    for i, f in enumerate(lists):
        if i >= MOST_LIST_FILES:
            r.limit(f.replace("\\", "/"), 0, "more than 32 list files: skipped")
            continue
        read_list(top, f, r, folders)
    if not lists:
        r.note("there are no lists/*.txt files, so nothing shows in the Addons tab")
    a["items"] = resolve(r, folders)
    a["folders"] = len([f for f in folders if f.get("kept")])
    a["lists"] = min(len(lists), MOST_LIST_FILES)
    a["bytes"] = getattr(r, "read_bytes", 0)
    if a["items"]:
        r.note("the game keeps a name only if the normal %s tab already has it; any other name is skipped "
               "with a line in ViceHook.log" % "/".join(sorted({f["tab"].capitalize() for f in folders if f.get("kept")})))
    return r, a


# ---- A repo with addon folders in it -------------------------------------------------------------------------------
def addon_folders(top):
    found = []
    for name in sorted(os.listdir(top)):
        full = os.path.join(top, name)
        if os.path.isdir(full) and lower(name) not in REPO_FOLDERS and os.path.lexists(os.path.join(full, "addon.txt")):
            found.append(full)
    return found


def check_repo_rest(top, addons):
    """The files beside the addon folders: never a program or a game file."""
    problems = []
    skip = {os.path.normcase(os.path.abspath(a)) for a in addons}
    for here, dirs, files in os.walk(top):
        dirs[:] = [d for d in dirs if d != ".git" and os.path.normcase(os.path.abspath(os.path.join(here, d))) not in skip]
        for f in files:
            rel = os.path.relpath(os.path.join(here, f), top).replace("\\", "/")
            ext = lower(f).rsplit(".", 1)[1] if "." in f else ""
            if ext in FORBIDDEN:
                problems.append("%s: programs and game files are never allowed in an addon repo" % rel)
            elif here == top and lower(f) not in REPO_FILES:
                problems.append("%s: an unexpected file next to the addon folders (an addon is a folder of its own)" % rel)
    return problems


def main(argv):
    targets = argv[1:] or [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
    bad = 0
    checked = 0
    total_bytes = 0
    for target in targets:
        if not os.path.isdir(target):
            print("%s: not a folder" % target)
            bad += 1
            continue
        if os.path.lexists(os.path.join(target, "addon.txt")):
            addons, rest = [target], []
        else:
            addons = addon_folders(target)
            if not addons:
                print("%s: no addon folder found (an addon folder has an addon.txt in it)" % target)
                bad += 1
                continue
            rest = check_repo_rest(target, addons)
            for p in rest:
                print("PROBLEM: " + p)
            bad += len(rest)
        for top in addons:
            checked += 1
            r, a = check_addon(top)
            total_bytes += a.get("bytes", 0)
            print("")
            print("== %s" % r.name)
            for p in r.problems:
                print("  PROBLEM  " + p)
            for n in r.notes:
                print("  note     " + n)
            if r.refused:
                print("  RESULT: the game would REFUSE this addon.")
                bad += 1
            elif r.problems:
                print("  RESULT: the game would load it, but skip %d thing(s) listed above." % len(r.problems))
                bad += 1
            else:
                print("  RESULT: OK. %s %s: %d list file(s), %d folder(s), %d name(s)."
                      % (a.get("id"), a.get("version"), a["lists"], a["folders"], a["items"]))
    if total_bytes > ALL_BYTES:
        print("PROBLEM: all these addons together have more than 8 MiB of text; the game stops reading there")
        bad += 1
    print("")
    if not checked and bad:
        print("Nothing was checked.")
        return 2
    print("All good: %d addon(s) checked, no problems." % checked if not bad else "Problems found (%d). Fix them and run this again." % bad)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
