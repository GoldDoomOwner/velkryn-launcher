"""Test only (VELKRYN_TEST=folder): installs for real, visits every page, saves pictures and what went wrong, then closes."""
import time, traceback
import game, mods, setup
from paths import *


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
        for page in ('home', 'mods', 'worlds', 'speed', 'log'):
            ask(f'show("{page}")')
            time.sleep(1.5)
            ImageGrab.grab().save(out / f'{page}.png')
        notes.append('button: ' + ask('document.querySelector("#play").textContent') + ', rows: ' + str(ask('document.querySelectorAll("#modlist .row").length')))
        file = next(m['file'] for m in mods.all_mods() if m['id'] == 'zoomify')
        launcher.on_switch(file, False)
        off = next(m['on'] for m in mods.all_mods() if m['file'] == file)
        launcher.on_switch(file, True)
        notes.append(f'switching a mod off works: {not off}; game running: {game.pid()}; errors: {ask("window.wrong || []")}')
        notes.append('PASS' if setup.ready() and not off else 'FAIL')
    except Exception:
        notes += ['FAIL', traceback.format_exc()]
    (out / 'notes.txt').write_text('\n'.join(notes), encoding='utf-8')
    launcher.window.destroy()
