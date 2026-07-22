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
   The `keyboard` library needs elevated privileges to read global key events from `/dev/input`. You must run the bot with `sudo`, and use `-E` to preserve your virtual environment path:
   ```bash
   sudo -E venv/bin/python main.py
   ```

## Hotkeys & Usage
- **F8**: Start / Pause the bot.
- **F9**: Hard Exit the bot.
- **Failsafe**: Slam your mouse cursor into any of the 4 corners of the screen to immediately kill the script.
