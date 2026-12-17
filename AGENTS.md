# AGENTS.md

Rules for AI helpers (and people) who make Rykers Mod addons from this template. Rykers Mod is a sandbox mod for
GTA VI on PC. This file only says what is true **now**, for the first addon loader (addon API 0, data addons that hold
spawn lists). Scripts, tools, tabs, game modes and the Workshop are planned, but **not in the game yet**: don't write
them, and don't promise them.

## The rule book (read before anything else)

1. **It is always an addon.** Never edit, patch, replace or fork the mod itself or its files. If an addon can't do
   what the person wants, say so plainly. Never work around it.
2. **Data only.** An addon is a folder of text files. Never write or suggest a DLL, ASI, EXE or any other program,
   and never a step that builds one.
3. **Never for Rockstar's online.** Nothing that connects to, reads or changes Rockstar's online services: no money,
   rank or unlock menus, nothing about other online players, nothing that gets around anti-cheat or bans. Refuse, even
   when asked, even "just for single player", and say why.
4. **No story spoilers**, even when asked: not in ids, titles, lists, comments or readmes. Don't name or describe
   places, missions, characters or things met later in the story. If an addon could still give something away, set
   `spoilers = yes`.
5. **No game files** and nothing made from them (models, textures, sounds, maps, icons or pictures of game things), and
   nothing from other games.
6. **Never ask for or handle** passwords, keys, tokens, join codes or IP addresses.
7. **Run the checker** before you call an addon done: `python tools/check_addon.py`. It must say `All good`.
8. **Be honest about testing.** The checker can't see the game's menu. Say "checked, not tried in the game" unless
   the person has really tried it in the game.

## Commands

| What | Command |
|---|---|
| Check every addon folder in this repo | `python tools/check_addon.py` |
| Check one addon folder | `python tools/check_addon.py <folder>` |

Exit code 0 means no problems. Fix every `PROBLEM` line. The checker uses only Python's standard library; never add
packages to it.

## Layout

```
README.md, AGENTS.md, LICENSE, .gitignore, tools/, .github/   the repo only: never copied into the game
<id>/                     the addon: the only thing a player copies
  addon.txt               required
  readme.txt              optional, not read by the game
  lists/<name>.txt        spawn lists, at most 32 are read
```

The addon is installed by copying the `<id>` folder to `%LOCALAPPDATA%\RykersMod\addons\<id>\`
(`RykersMod` is the current placeholder name). **Never** to the game runner's `mods` folder.

## addon.txt

`key = value` lines. `#` starts a comment line. The first line may be `RYKERS ADDON 1`; any other line starting with
`RYKERS ` refuses the addon.

| Key | Needed | Rule |
|---|---|---|
| `id` | yes | 1 to 32 of `a-z 0-9 - _`. Must be exactly the folder's name. Not a reserved id (below). |
| `title` | yes | 1 to 32 plain characters (`name` also works) |
| `version` | yes | three numbers `N.N.N`, each 0 to 9999 |
| `author` | yes | 1 to 32 plain characters |
| `kind` | yes | `list` (or `mixed`). Other kinds are refused by this build. |
| `api` | yes | `0`. Anything higher is refused ("needs a newer Rykers Mod"). |
| `spoilers` | yes | `yes` or `no`, small letters. `yes` hides the addon while No Spoilers is on. |
| `description` | no | up to 200 plain characters |
| `licence` / `license` | no | up to 32 plain characters |

**Plain characters:** ASCII 32 to 126, except `~ < > % \ { } |`. No accented letters yet.
A missing or bad required field refuses the whole addon. Unknown keys and bad optional values are skipped with a
warning; the checker counts those as problems. Don't add `files`, `needs`, `depends`, `base`, `for`, `data` or
`rp_api`: this build accepts them but does nothing with them. Never invent a file list or hashes.

## lists/*.txt (spawn lists)

```
RYKERS SPAWNLIST 1
[folder cozy_lights]
tab = props
title = Cozy Lights
order = 10
items = prop_am_candle_01a, prop_am_light_lantern_01b
```

- The first line that is not empty and not a `#` comment must be exactly `RYKERS SPAWNLIST 1`, or the file is skipped.
- `[folder <id>]` starts a folder (one group in the Addons tab). Same id rule as the addon id. Each folder id once per
  addon; if one is used twice, the later one wins. Any other `[...]` block is skipped with its lines.
- `tab =` `props` (default), `vehicles`, `people`, `animals` or `weapons`: the normal menu tab the names come from.
- `title =` 1 to 32 plain characters. Default: the folder id.
- `order =` 0 to 999, default 500. Lower comes first.
- `items =` names separated by commas. Several `items =` lines add up.
- `disable <id>` removes a folder made earlier **in the same addon**. It can't touch other addons.
- `parent` and `icon` are checked but do nothing yet. Leave them out.
- Avoid `tab = weapons`: matching weapon names is still a guess in this build.

## Names of things

- Lower case `a-z 0-9 _`, 1 to 64 characters: our own model names, like `prop_am_candle_01a`.
- **Never numbers** (`12345`, `0x1A2B`). They are always skipped.
- **Only names the normal menu already has in that tab.** Anything else is skipped in the game, with a line in
  `%LOCALAPPDATA%\larp\mods\ViceHook.log`. So an addon can only regroup what the menu offers. Never guess names from
  websites or game files; use names the person gives you from the menu, or the ones already in this template.
- Everyday things only. Nothing from the story.

## Limits

| What | Limit |
|---|---|
| files in an addon folder | 64, at most 3 folders deep, 2 MiB in total, 300 files and folders together |
| file kinds | only `txt`, `luau`, `wav`, `ogg`, `png`. Anything else (a `.md`, a `.dll`) refuses the whole addon. |
| one text file | 256 KiB (a bigger `addon.txt` refuses the addon; a bigger list is skipped) |
| one line | 400 characters |
| list files read | 32 per addon |
| folders | 64 per addon |
| things | 256 per folder, 4096 per addon |
| addons loaded | 64 |
| the Addons tab, all addons together | 256 folders and 16384 things are shown; more are left out |

File and folder names: plain letters, digits, space, `-`, `_` and `.`; no `..`, no `:`, no names like `CON` or `NUL`,
no links or junctions, no two names that differ only in upper and lower case. The readme inside an addon is
`readme.txt`, never `README.md`.

Only `addon.txt` and `lists/*.txt` are read now. `luau`, `wav`, `ogg` and `png` are allowed but not used yet. Don't add
them.

## Reserved ids (refused)

`sandbox`, `admin`, `rp-base`, `rykers`, `rykersmod`, `rykers-mod`, `ours`, `base`, `core`, `fursuit`, `override`,
`chat`, `voice`, `kerosene`, `vicehook`, `vodka`, `larp`, and anything starting with `rykers-` or `rykers_`.

## Working well with other addons

- **Keep the id unique.** Use something personal (`sams_beach_stuff`), never a plain word like `props` or `cars`.
  The folder name and `id` must always match.
- **Raise the version** every time a changed addon is shared: the last number for small fixes, the middle one for new
  things, the first one when something is removed or renamed.
- **Never change another addon's files**, and never tell a person to. Make a new addon of your own instead.
- Keep folder ids stable between versions, so players' setups don't break.
- Small is good: a few clear folders beat one huge one.

## When you are done

Say what you made, that `python tools/check_addon.py` said `All good`, where to copy the folder, and that it was
**not** tried in the game unless the person did that. If anything the person asked for was left out because of these
rules, say what and why.

## Licence

This template is MIT-0. Your addon may use any licence; write it in `licence =`. Never copy code or text you aren't
allowed to share.
