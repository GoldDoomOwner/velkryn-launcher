"""Test only: opens the window, visits every page and saves pictures of them."""
import sys
import app
from gi.repository import GLib, WebKit2
out, pages = sys.argv[1], ['home', 'profiles', 'mods', 'worlds', 'speed', 'log']
one = app.Launcher()
one.set_application_id('dev.velkryn.LauncherTest')
def step(i=0):
    if i == len(pages):
        one.quit(); return False
    one.web.evaluate_javascript(f'show("{pages[i]}")', -1, None, None, None, None)
    def snap():
        def done(web, result):
            web.get_snapshot_finish(result).write_to_png(f'{out}/{pages[i]}.png')
            step(i + 1)
        one.web.get_snapshot(WebKit2.SnapshotRegion.VISIBLE, WebKit2.SnapshotOptions.NONE, None, done)
        return False
    GLib.timeout_add(1500, snap)
    return False
GLib.timeout_add(3500, step)
one.run()
