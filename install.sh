#!/bin/sh
# Puts the launcher in ~/.local/share/VelkrynLauncher and in the app menu. Run it again after changing something.
set -e
cd "$(dirname "$0")"
home="$HOME/.local/share/VelkrynLauncher"
mkdir -p "$home/app/ui" "$HOME/.local/share/applications"
cp app.py asks.py game.py mods.py settings.py paths.py profiles.py setup.py update.py version.txt "$home/app/"
mkdir -p "$home/app/client" "$home/app/packs"
cp client/*.jar "$home/app/client/"
cp packs/*.json "$home/app/packs/"
cp ui/* "$home/app/ui/"
cat > "$HOME/.local/share/applications/dev.velkryn.Launcher.desktop" <<END
[Desktop Entry]
Type=Application
Name=Velkryn Launcher
Comment=Play Minecraft with Velkryn Client
Exec=/usr/bin/python3 "$home/app/app.py"
Icon=$home/app/ui/icon.png
Categories=Game;
StartupWMClass=dev.velkryn.Launcher
END
echo "Installed. Open it from the app menu: Velkryn Launcher"
