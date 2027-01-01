"""UI Overlay for the bot."""
import tkinter as tk
import config

class OverlayUI:
    """A small, semi-transparent window that stays on top to display status."""
    
    def __init__(self):
        """Initializes the Tkinter window."""
        self.root = tk.Tk()
        self.root.title("Bot Status")
        
        # Make the window stay on top always
        self.root.wm_attributes("-topmost", True)
        
        # Set semi-transparency (0.0 to 1.0)
        self.root.attributes("-alpha", 0.8)
        
        # Position the window
        self.root.geometry("250x160+10+10")
        
        # Configure window background
        self.root.configure(bg='black')
        
        # Create status label
        self.status_label = tk.Label(
            self.root, 
            text="Status: Initializing", 
            fg="white", 
            bg="black",
            font=("Helvetica", 12, "bold")
        )
        self.status_label.pack(expand=True, fill='both')
        
        self.plaguelands = tk.BooleanVar(value=config.PLAGUELANDS)
        tk.Checkbutton(self.root, text="Plaguelands", variable=self.plaguelands, fg="white", bg="black",
                       selectcolor="black", activebackground="black", activeforeground="white").pack()
        self.target = config.PLAGUE_ENTER_AT
        self.slider = tk.Scale(self.root, label="Enter at contamination:", from_=config.PLAGUE_LEAVE_AT, to=500, resolution=10,
                               orient="horizontal", length=220, fg="white", bg="black", troughcolor="#444", highlightthickness=0)
        self.slider.set(self.target)
        # Not read while it is being dragged, so that the bot does not act on a passing value
        self.slider.bind("<ButtonRelease-1>", lambda event: setattr(self, "target", self.slider.get()))
        self.slider.pack()
        self.pause_button = tk.Button(self.root, width=12, fg="white", bg="#444", activeforeground="white", activebackground="#666",
                                      highlightthickness=0)
        self.pause_button.pack(pady=4)

    def show_paused(self, paused: bool):
        """Labels the button with what it will do."""
        self.pause_button.config(text="Start (F8)" if paused else "Stop (F8)")

    def plague_enabled(self) -> bool:
        """Whether the user lets the bot switch between the Plaguelands and Torment 3-9."""
        return self.plaguelands.get()

    def plague_target(self) -> int:
        """Contamination at which the user wants the bot to enter the Plaguelands."""
        return self.target

    def update_status(self, text: str):
        """
        Dynamically changes the status label text.
        
        Args:
            text (str): The new status text.
        """
        self.status_label.config(text=f"Status: {text}")
        self.root.update()
        
    def destroy(self):
        """Destroys the Tkinter window."""
        self.root.destroy()
