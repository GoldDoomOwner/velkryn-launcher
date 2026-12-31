"""Test only (VELKRYN_TEST=folder): installs for real, visits every page, saves pictures and what went wrong, then closes."""
import time, traceback
import game, mods, profiles, settings, setup
from paths import *


def window(launcher, notes):
    """Moves and resizes the window with the real mouse."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    form = launcher.window.native
    # The page must be in front for the mouse to reach it.
    user32.SetForegroundWindow(wintypes.HWND(form.Handle.ToInt64()))

    def place():
        box = form.Bounds
        return box.X, box.Y, box.Width, box.Height

    def drag(x, y, by_x, by_y):
        user32.SetCursorPos(x, y)
        time.sleep(.4)
        user32.mouse_event(2, 0, 0, 0, 0)
        time.sleep(.8)
        for i in range(1, 11):
            user32.SetCursorPos(x + by_x * i // 10, y + by_y * i // 10)
            time.sleep(.05)
        user32.mouse_event(4, 0, 0, 0, 0)
        time.sleep(.6)

    x, y, wide, high = first = place()
    drag(x + wide // 2 + 150, y + 14, -20, 15)
    moved = place()
    x, y, wide, high = moved
    drag(x + 2, y + high // 2, 40, 0)
    smaller = place()
    launcher.on_window('big')
    time.sleep(.5)
    big = place()
    launcher.on_window('big')
    time.sleep(.5)
    notes.append(f'border: {form.FormBorderStyle}; start {first}, moved {moved}, resized {smaller}, big {big}, back {place()}')
    return moved[:2] != first[:2] and moved[2:] == first[2:] and smaller[2] < moved[2] and big[2] > smaller[2] and place() == smaller


def run(launcher, out):
    out.mkdir(parents=True, exist_ok=True)
    notes = []
    try:
        from PIL import ImageGrab
        ask = launcher.window.evaluate_js
        ask('window.wrong = []; addEventListener("error", e => wrong.push(e.message)); addEventListener("unhandledrejection", e => wrong.push(String(e.reason)))')
        time.sleep(4)
        ImageGrab.grab().save(out / 'first.png')
        notes.append('first button: ' + ask('document.querySelector("#play").textContent'))
        launcher.on_install()
        notes.append(f'mods: {len(mods.all_mods())}, velkryn: {mods.all_mods()[0]["id"]}, prism: {game.prism_program()}')
        ask('location.reload()')
        time.sleep(4)
        for page in ('home', 'profiles', 'mods', 'worlds', 'speed', 'log'):
            ask(f'show("{page}")')
            time.sleep(1.5)
            ImageGrab.grab().save(out / f'{page}.png')
        notes.append('button: ' + ask('document.querySelector("#play").textContent') + ', rows: ' + str(ask('document.querySelectorAll("#modlist .row").length')))
        file = next(m['file'] for m in mods.all_mods() if m['id'] == 'zoomify')
        launcher.on_switch(file, False)
        off = next(m['on'] for m in mods.all_mods() if m['file'] == file)
        launcher.on_switch(file, True)
        notes.append(f'switching a mod off works: {not off}; game running: {game.pid()}; errors: {ask("window.wrong || []")}')
        made = launcher.on_create('Test ✨', 'small')
        launcher.on_use(made)
        second = [m['id'] for m in mods.all_mods()]
        launcher.on_remove(made)
        # 1.12.2 takes another client, another loader and Java 8.
        made = launcher.on_create('Old', 'small', '1.12.2')
        launcher.on_use(made)
        old = [m['id'] for m in mods.all_mods()] == ['velkryn'] and 'net.minecraftforge' in (INSTANCES / made / 'mmc-pack.json').read_text() and '1.8.0' in game.subprocess.run([settings.java(8), '-version'], capture_output=True, text=True).stderr
        launcher.on_remove(made)
        notes.append(f'a profile for 1.12.2 works: {old}')
        profile = sorted(second) == ['fabric-api', 'second-client'] and old and not (INSTANCES / made).exists() and instance().name == MAIN
        notes.append(f'making, using and deleting a profile works: {profile}')
        framed = window(launcher, notes)
        notes.append('PASS' if setup.ready() and not off and profile and framed else 'FAIL')
    except Exception:
        notes += ['FAIL', traceback.format_exc()]
    (out / 'notes.txt').write_text('\n'.join(notes), encoding='utf-8')
    launcher.window.destroy()
