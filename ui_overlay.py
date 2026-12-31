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
        self.root.geometry("250x75+10+10")
        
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

    def plague_enabled(self) -> bool:
        """Whether the user lets the bot switch between the Plaguelands and Torment 3-9."""
        return self.plaguelands.get()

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
