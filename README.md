# Task Bar Hero Automation Bot

This project is a State Machine-based automation bot built in Python, using Computer Vision (OpenCV) and PyAutoGUI to automate game tasks such as Looting, Stashing, and Synthesis. The script uses hotkeys to toggle execution and provides a transparent Tkinter overlay for real-time status monitoring.

## 🪟 Windows 11 Setup

1. **Prerequisites**:
   - Ensure Python 3.x is installed. During installation, make sure to check the box to **"Add Python to PATH"**.

> [!WARNING]
> **Windows Display Scaling must be set exactly to 100%**. If scaling is set higher (e.g., 125% or 150%), the PyAutoGUI and OpenCV pixel matching logic will fail due to coordinate distortion.

2. **Environment Setup**:
   Open a terminal (Command Prompt or PowerShell) and run the following commands to create and activate a virtual environment:
   ```cmd
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install Dependencies**:
   ```cmd
   pip install -r requirements.txt
   ```

4. **Running the Bot**:
   ```cmd
   python main.py
   ```

> [!IMPORTANT]
> If the game you are automating is run as Administrator, the terminal running the bot **must also be opened as Administrator**. Otherwise, the `keyboard` library will not be able to read your hotkeys or send inputs into the game window.

---

## 🐧 Linux (Ubuntu/Debian) Setup

1. **System Dependencies**:
   Linux requires a few system-level packages to handle virtual environments and screenshots. Run the following command:
   ```bash
   sudo apt update && sudo apt install python3-venv gnome-screenshot
   ```

> [!WARNING]
> **Wayland is not supported** by `gnome-screenshot` or `pyautogui` for taking screenshots or sending inputs. You MUST log out and switch to an **X11 / Xorg session** on your login screen.

2. **Environment Setup**:
   Create and activate a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Running the Bot**:
   ```bash
   venv/bin/python main.py
   ```

5. **Optional: game in its own scalable window**:
   The bot moves the real mouse, so it gets in the way of other work. To keep it off your desktop, run the game on a virtual screen (needs `sudo apt install xvfb`):
   ```bash
   venv/bin/python game_view.py
   ```
   Set the game's Steam launch options to `DISPLAY=:9 %command%`, start the game, then start the bot on the same screen:
   ```bash
   venv/bin/python main.py --virtual
   ```
   Clear the launch options to get the game back on the desktop.

## Hotkeys & Usage
- **F8**, or the button in the status window: Start / Pause the bot.
- **F9**: Hard Exit the bot. Closing the status window does the same.
- **Failsafe**: Slam your mouse cursor into any of the 4 corners of the screen to stop the bot. It restarts paused after 5 seconds.

The **Plaguelands** checkbox in the status window lets the bot switch between the Plaguelands and Torment 3-9 and burn gray, green and blue materials (never equipment) with Corrosion to stay there. It is off by default. The slider under it sets the contamination at which the bot enters the Plaguelands; below it the bot burns materials, as many as are needed. It starts at 200; the limits are in `config.py`.
