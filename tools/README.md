# tools

## check_addon.py: the addon checker

It reads an addon folder the same way the game's addon loader does, and tells you what the game would refuse or
skip. It only reads files. It never changes anything.

You need **Python 3.8 or newer**. Nothing else to install.

### Run it

From the top folder of this repo:

```
python tools/check_addon.py
```

That checks every addon folder in the repo (every folder with an `addon.txt` in it). To check one folder, or an addon
somewhere else:

```
python tools/check_addon.py my_first_addon
python tools/check_addon.py "%LOCALAPPDATA%\RykersMod\addons\my_first_addon"
```

(`%LOCALAPPDATA%` works like that in Command Prompt. In PowerShell write `$env:LOCALAPPDATA` instead.) On some PCs
the command is `py` or `python3` instead of `python`.

### What it says

- `PROBLEM` lines say the file, the line and what is wrong. Fix every one of them.
- `REFUSED` means the game would not load the addon at all (for example: a bad id, a missing field in `addon.txt`,
  or a file kind addons can't hold).
- `note` lines are fine, but good to know.
- The last line is `All good` (exit code 0) or the number of problems (exit code 1). Exit code 2 means it found
  nothing to check.

### What it checks

- `addon.txt`: every field the game needs (`id`, `title`, `version`, `author`, `kind`, `api`, `spoilers`), their
  rules and lengths, and that `id` is the folder's name and not a reserved id.
- The folder: only `txt`, `luau`, `wav`, `ogg` and `png` files; at most 64 files, 2 MiB, 3 folders deep, 300 files and folders in all; safe file
  names; no links; no two names that differ only in upper and lower case.
- Each `lists\*.txt`: the `RYKERS SPAWNLIST 1` line, `[folder <id>]` blocks, keys and their ranges, lines up to 400
  characters, files up to 256 KiB, and the caps (32 list files, 64 folders, 256 things in a folder, 4096 in an addon).
- Next to the addon folders: no programs or game files anywhere in the repo.

### What it can't check

Whether a name is on the game's menu. The game keeps a name only if the normal tab already has it. Any other name is
skipped, with a line in `%LOCALAPPDATA%\larp\mods\ViceHook.log`. So after the checker says `All good`, also test it in
the game.

On GitHub, `.github/workflows/check.yml` runs the checker every time you push. A red cross on a commit means it found
a problem.
