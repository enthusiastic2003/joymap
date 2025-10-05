# window.py

import gi
from gi.repository import Gtk, Adw
import threading
from . import joymap_interface as ji
import threading
# Make sure you have a file named joymap_interface.py with a start_interface function
# import joymap_interface as ji

# This decorator is correct, it loads the UI from your compiled resources.
@Gtk.Template(resource_path='/com/sirjanh/joymap/window.ui')
class JoymapWindow(Adw.ApplicationWindow):
    __gtype_name__ = 'JoymapWindow'

    # Get references to the widgets from the UI file by their ID.
    label = Gtk.Template.Child()
    start_stop_button = Gtk.Template.Child() # Add this line for the button

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Add variables to keep track of the joystick state
        self.joystick_running = False
        self.joystick_thread = None

    # This decorator automatically connects the 'clicked' signal from the widget
    # with the ID "start_stop_button" to this method.
    # The name is important: on_<widget_id>_<signal_name>
    @Gtk.Template.Callback()
    def on_start_stop_clicked(self, button):
        """Handles the click event of the start/stop button."""
        if not self.joystick_running:
            print("Starting the virtual joystick...")
            # self.joystick_thread = threading.Thread(target=ji.start_interface, daemon=True)
            # self.joystick_thread.start()
            self.stop_event = threading.Event()
            # 2. Create and start the thread
            self.joystick_thread = threading.Thread(
                target=ji.start_interface,
                args=(self.stop_event,)  # Pass the event as an argument
            )
            self.joystick_thread.start()
            # Update the UI
            self.joystick_running = True
            self.label.set_label("Virtual Joystick is Running")
            button.set_label("Stop")
        else:
            # --- ⏹️ STOP LOGIC ---
            print("UI: Stop button clicked.")

            # 1. Signal the thread to stop
            if self.stop_event:
                self.stop_event.set()

            # 2. (Optional but recommended) Wait for the thread to finish
            if self.joystick_thread:
                self.joystick_thread.join(timeout=1) # Wait max 1 sec

            # 3. Update UI
            self.joystick_running = False
            self.label.set_label("Start the Virtual Joystick")
            button.set_label("Start")

