# Rykers Mod addon template

![Make your own addon: click here to get started](docs/cover.png)


A starting point for your own **Rykers Mod addon**. Rykers Mod is a sandbox mod for GTA VI on PC.

This template is a **data addon**: a folder of plain text files that adds your own folders of things to the
**Addons** tab of the Q menu. Nothing in it runs. It only lists things the menu already has, in your own groups.

You need a Rykers Mod build with the Addons tab (build 1.1 or newer).

## What's in here

| Path | What it is |
|---|---|
| `my_first_addon\` | **The addon itself.** This is the folder you copy into the game. |
| `my_first_addon\addon.txt` | Who the addon is: id, name, version, author and so on. |
| `my_first_addon\lists\my-first-list.txt` | A spawn list: two folders with eight everyday things. |
| `my_first_addon\readme.txt` | A short readme that travels with the addon. |
| `tools\check_addon.py` | The checker. It reads your addon the same way the game does. |
| `AGENTS.md` | Rules for AI helpers that make addons from this template. |
| `.github\workflows\check.yml` | Runs the checker on GitHub every time you push. |

Everything outside `my_first_addon\` is for this repo only. Don't copy it into the game.

## 1. Get a copy

- On GitHub: press **Use this template**, then **Create a new repository**. Or
- press **Code**, then **Download ZIP**, and unzip it.

## 2. Make it yours

1. Pick an id: 1 to 32 of `a-z`, `0-9`, `-` and `_`. Make it your own, so it can't clash with someone else's addon.
   For example `sams_beach_stuff`.
2. Rename the folder `my_first_addon` to your id.
3. In `addon.txt`, set `id` to the same id. Change `title`, `author` and `description`.
4. Change the list in `lists\my-first-list.txt`. Every line has a note above it that says what it does.
5. Every time you share a changed addon, make the `version` higher (for example `1.0.0` to `1.1.0`).

**Names in a list must be things the normal menu already has** (in the tab you pick with `tab =`). Any other name is
skipped. So an addon can never add something the menu leaves out.

## 3. Check it

You need Python 3 (nothing else to install). In this folder, run:

```
python tools/check_addon.py
```

`All good` means the game will read it. Anything else says the file, the line and what to fix. More in
[tools/README.md](tools/README.md).

## 4. Put it in the game

Copy **only the addon folder** (`my_first_addon`, or your id) to:

```
%LOCALAPPDATA%\RykersMod\addons\my_first_addon\
```

Paste `%LOCALAPPDATA%\RykersMod` into the address bar of File Explorer to get there. Make the `addons` folder if it
isn't there yet. (`RykersMod` is the folder name the current build uses. It may change before the public release.)

Never put an addon in the game runner's `mods` folder.

## 5. Test it

1. Start the game with Rykers Mod.
2. Open the **Q menu**.
3. Look for the **Addons** tab. Your folders are on the left (here: *Cozy Lights* and *Party Corner*).
4. Click a thing to spawn it, just like in the Props tab. Z undoes it.

You can change a list while the game runs: close the Q menu, save the file, and open the menu again.

If the tab isn't there, open `%LOCALAPPDATA%\larp\mods\ViceHook.log` and look for lines that start with `addons:`.
They say what was loaded, refused or skipped, and why.

## The rules

- **Data only.** An addon folder may hold only `txt`, `luau`, `wav`, `ogg` and `png` files. Never a program (no DLL,
  ASI or EXE). Anything else in the folder, even a `README.md`, makes the game refuse the whole addon. This build only
  reads `addon.txt` and `lists\*.txt`.
- **No game files** and nothing made from them (models, textures, sounds, maps, pictures of game things). No other
  games' files either.
- **No story spoilers**, in names, titles, lists or readmes. If something could give the story away, set
  `spoilers = yes`.
- **Never for Rockstar's online.** Nothing that connects to, reads or changes Rockstar's online services. Rykers Mod
  and its addons are for single player and our own co-op only.
- **Only your own addon's files.** Never change another addon's files or the mod itself.

## Licence

This template is **MIT-0** (see [LICENSE](LICENSE)): copy it, change it and share it, with or without credit. Your
own addon can use any licence you like. Write it in `licence =` in `addon.txt`.
