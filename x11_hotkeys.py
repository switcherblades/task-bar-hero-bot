"""Global hotkeys for Linux without root: the X server reports the key presses.

Has the two functions main.py needs from the `keyboard` library, which can only read keys as root.
"""
import logging
import os
import threading

from Xlib import X, XK
from Xlib.display import Display
from Xlib.ext import record
from Xlib.protocol import rq

_callbacks = {}
_listening = False
_display_name = os.environ.get('DISPLAY')  # the user's screen, before main.py switches to the virtual one


def add_hotkey(key, callback):
    """Calls callback whenever key is pressed, whichever window has the focus."""
    global _listening
    if not _listening:
        _start()
        _listening = True
    _callbacks[key] = callback


def unhook_all():
    """Forgets all hotkeys."""
    _callbacks.clear()


def _start():
    # Set up here rather than in the thread, so a failure stops the bot instead of leaving it without hotkeys
    keys, events = Display(_display_name), Display(_display_name)
    context = events.record_create_context(0, [record.AllClients], [{
        'core_requests': (0, 0), 'core_replies': (0, 0), 'ext_requests': (0, 0, 0, 0), 'ext_replies': (0, 0, 0, 0),
        'delivered_events': (0, 0), 'device_events': (X.KeyPress, X.KeyPress), 'errors': (0, 0),
        'client_started': False, 'client_died': False}])

    def handle(reply):
        data = reply.data if reply.category == record.FromServer else b''
        while data:
            event, data = rq.EventField(None).parse_binary_value(data, events.display, None, None)
            symbol = keys.keycode_to_keysym(event.detail, 0)
            for key, callback in list(_callbacks.items()):
                if symbol == XK.string_to_keysym(key):
                    try:
                        callback()
                    except Exception:
                        logging.exception(f"Hotkey {key} failed:")

    threading.Thread(target=events.record_enable_context, args=(context, handle), daemon=True).start()
