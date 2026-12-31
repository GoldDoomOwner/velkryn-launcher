# Velkryn Launcher

A launcher for Minecraft 1.21.11 with Fabric, tuned for FPS, with Velkryn Client built in. For Linux and Windows.

**Velkryn Client is a cheat client.** Only use it in your own worlds, or on servers where the owner and the players are fine with it. Other servers will ban you for it.

## Install

You need a Minecraft account that owns the game, and the free [Prism Launcher](https://prismlauncher.org/download/). Prism does the Microsoft sign-in and starts the game; this launcher never sees your password.

**Windows:** download `Velkryn Launcher.exe` from the releases and open it. Windows may warn about it because the file isn't signed.

**Linux (Arch):**

```sh
sudo pacman -S --needed prismlauncher python-gobject webkit2gtk-4.1
sh install.sh
```

Then open Velkryn Launcher, press Install, sign in, and press Launch. The first start takes a few minutes.

## What it does

- Gets about 105 mods from Modrinth and checks every file against its known hash
- Switches mods on and off, and adds your own
- Profiles: more setups next to the main one, each with its own mods and worlds. Make an empty one, or import a modpack (`.mrpack`); Velkryn Client is added by itself. Modpacks have to be for 1.21.11 with Fabric
- Jumps straight into a world or server
- Speed page: video presets, view distance and memory. On Linux also full power and GameMode while you play
- Rust mode: a button next to Launch that makes the game find biomes with Rust instead of Java. Same worlds, about 3% less processor work while new land is made, no difference on servers
- Brings over your OneClient settings and worlds (Linux)
- Updates itself from the releases here, checked against GitHub's hash. Can be switched off on the Speed page

## In the game

Press Right Shift. **Mods** has 33 displays and view mods you can drag around, **Cheats** has the cheats, and the shirt has your skins and capes.

- Changing your skin sends it to Mojang with your own sign-in, like the official launcher does.
- Capes are only visible to you. Put a GIF, PNG or JPG in with "Add cape".
- The white V next to a name marks other Velkryn players. Servers can see that mark too, so they can tell you use Velkryn. Switch off "Velkryn logo" to hide it.

## Files

| File | What it is |
| --- | --- |
| `app.py`, `app_windows.py` | The window on Linux and on Windows |
| `asks.py` | What the pages can ask for |
| `game.py`, `settings.py`, `mods.py`, `profiles.py`, `setup.py` | Starting the game, settings, mods, profiles and modpacks, first install |
| `ui/` | The pages |
| `update.py` | Automatic updates |
| `pack.json` | The mods, where they come from and their hashes |

The font is Poppins; its license is in `ui/license-ui-font.txt`. The mods belong to their makers and are downloaded from Modrinth, not stored here.

NOT AN OFFICIAL MINECRAFT PRODUCT. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT.
