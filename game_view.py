"""Scalable window onto a virtual screen for the game, so the bot never touches the real mouse (Linux only).

Closing this window leaves the virtual screen and the game running; start it again to reconnect.
"""
import os
import subprocess
import time
import tkinter as tk

from PIL import Image, ImageGrab, ImageTk
from Xlib import X, error
from Xlib.display import Display
from Xlib.ext import xtest

import config

SCREEN = ':9'
SIZE = (970, 892)  # the game window has a fixed size
FRAME_MS = 50


def start_screen():
    """Starts the virtual screen unless it is already running."""
    if os.path.exists(f'/tmp/.X11-unix/X{SCREEN[1:]}'):
        return
    subprocess.Popen(['Xvfb', SCREEN, '-screen', '0', '%dx%dx24' % SIZE, '-noreset'], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        # The bot runs as root because of the keyboard library
        if subprocess.run(['xhost', '+si:localuser:root'], env={**os.environ, 'DISPLAY': SCREEN},
                          capture_output=True).returncode == 0:
            return
        time.sleep(0.1)
    raise RuntimeError(f'Virtual screen {SCREEN} did not start')


class GameView:
    """Shows the virtual screen scaled to the window and forwards mouse input to it."""

    def __init__(self):
        self.screen = Display(SCREEN)
        self.root = tk.Tk()
        self.root.title('Task Bar Hero (virtual screen)')
        self.root.geometry('%dx%d' % SIZE)
        self.label = tk.Label(self.root, bg='black', bd=0)
        self.label.pack(expand=True, fill='both')
        self.box = (0, 0, *SIZE)
        self.label.bind('<Motion>', self.move)
        self.label.bind('<B1-Motion>', self.move)
        for button in (1, 2, 3, 4, 5):
            self.label.bind(f'<ButtonPress-{button}>', lambda e: self.button(e, X.ButtonPress))
            self.label.bind(f'<ButtonRelease-{button}>', lambda e: self.button(e, X.ButtonRelease))
        self.draw()
        self.align()

    def move(self, event):
        left, top, width, height = self.box
        x = min(max((event.x - left) * SIZE[0] // width, 0), SIZE[0] - 1)
        y = min(max((event.y - top) * SIZE[1] // height, 0), SIZE[1] - 1)
        xtest.fake_input(self.screen, X.MotionNotify, x=x, y=y)
        self.screen.flush()

    def button(self, event, kind):
        self.move(event)
        xtest.fake_input(self.screen, kind, event.num)
        self.screen.flush()

    def align(self):
        """Keeps the game in the corner: it opens slightly off the virtual screen."""
        try:
            for window in self.screen.screen().root.query_tree().children:
                if window.get_wm_name() == config.GAME_TITLE:
                    size = window.get_geometry()
                    if (size.x, size.y) != (0, 0):
                        window.configure(x=0, y=0)
        except error.XError:
            pass  # a window closed while it was being checked
        self.root.after(1000, self.align)

    def draw(self):
        frame = ImageGrab.grab(xdisplay=SCREEN)
        window = self.label.winfo_width(), self.label.winfo_height()
        scale = min(window[0] / SIZE[0], window[1] / SIZE[1])
        width, height = max(int(SIZE[0] * scale), 1), max(int(SIZE[1] * scale), 1)
        self.box = ((window[0] - width) // 2, (window[1] - height) // 2, width, height)
        if (width, height) != SIZE:
            frame = frame.resize((width, height), Image.BILINEAR)
        self.image = ImageTk.PhotoImage(frame)
        self.label.config(image=self.image)
        self.root.after(FRAME_MS, self.draw)


if __name__ == '__main__':
    start_screen()
    GameView().root.mainloop()
