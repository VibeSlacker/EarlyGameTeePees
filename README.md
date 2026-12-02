# EarlyGameTeePees: Simple Hide Tent (Conan Exiles Enhanced port)

**Status: BETA (v2.0.0-beta).** Unofficial port of **Simple Hide Tent** by **Beer-Man_606**
([Steam Workshop 3212446932](https://steamcommunity.com/sharedfiles/filedetails/?id=3212446932))
to Conan Exiles Enhanced. The original was abandoned before Enhanced. All tent designs,
meshes and textures are Beer-Man_606's work; this port rebuilds the Blueprints, data tables
and materials so they load in Enhanced.

## What works / what doesn't
- Working (tested in game): placement, doors, bed stacking, tent storage, bedroll respawn.
- Known issues: tent colour looks greener than the original, camera can sit outside the tent,
  the two deco tents are untested.

## Install (players)
1. Download `EarlyGameTeePees.pak` from the [Releases](../../releases) page.
2. Put it in `Conan Exiles/ConanSandbox/Mods/`.
3. Add this line to `ConanSandbox/Mods/modlist.txt` (create the file if missing):
   `*EarlyGameTeePees.pak`
   (Use the full path to the pak if the short name doesn't load.)
4. Start the game. The server must run the same pak or you'll get a mod mismatch on join.

## Server owners
Put the same pak in the server's `ConanSandbox/Mods/` and add it to the server `modlist.txt`.

## What's in this repo
`tools/` = the Python/shell scripts used to rebuild the mod in the Enhanced Dev Kit.
No game assets are stored in the repo.
