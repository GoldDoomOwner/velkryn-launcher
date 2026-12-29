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
- Jumps straight into a world or server
- Speed page: video presets, view distance and memory. On Linux also full power and GameMode while you play
- Brings over your OneClient settings and worlds (Linux)

## Files

| File | What it is |
| --- | --- |
| `app.py`, `app_windows.py` | The window on Linux and on Windows |
| `asks.py` | What the pages can ask for |
| `game.py`, `settings.py`, `mods.py`, `setup.py` | Starting the game, settings, mods, first install |
| `ui/` | The pages |
| `pack.json` | The mods, where they come from and their hashes |

The font is Poppins; its license is in `ui/license-ui-font.txt`. The mods belong to their makers and are downloaded from Modrinth, not stored here.

NOT AN OFFICIAL MINECRAFT PRODUCT. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT.
