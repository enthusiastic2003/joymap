import uinput
import time
import select
from evdev import InputDevice, categorize, ecodes, list_devices
import time
import threading

# --- ⚙️ USER CONFIGURATION: CHANGE THESE! ---
# Find the unique names for your devices by running:
# sudo python -m evdev.list_devices
def start_interface(stop_event: threading.Event):
    while not stop_event.is_set():
        print("   - Interface is running...")
        MOUSE_KEYWORD = "dell"  # <-- Use a unique word from your mouse's name here
        KEYBOARD_KEYWORD = "keyboard" # <-- Use a unique word from your keyboard's name here

        # Set how quickly (in seconds) the joystick returns to center after the mouse stops.
        MOUSE_RESET_TIMEOUT = 0.05 # 50 milliseconds

        # Map keyboard keys to controller buttons (Bumpers, Face Buttons, Start/Select)
        button_map = {
            ecodes.KEY_LEFTSHIFT: uinput.BTN_SOUTH,  # A Button -> Left Shift
            ecodes.KEY_E:         uinput.BTN_EAST,   # B Button -> E key
            ecodes.KEY_SPACE:     uinput.BTN_WEST,   # X Button -> Space Bar
            ecodes.KEY_1:         uinput.BTN_TL,     # L Bumper -> '1' key
            ecodes.KEY_3:         uinput.BTN_TR,     # R Bumper -> '3' key
            ecodes.KEY_ENTER:     uinput.BTN_START,  # + Button -> Enter
            ecodes.KEY_M:         uinput.BTN_SELECT, # - Button -> 'm' key
            ecodes.KEY_C:         uinput.BTN_THUMBL, # <<< ADDED: Left Stick Click -> 'c' key
            ecodes.KEY_Q:         uinput.BTN_THUMBR, # <<< ADDED: Right Stick Click -> 'q' key
        }

        # Map keyboard keys to analog triggers (0 = released, 1023 = fully pressed)
        trigger_map = {
            ecodes.KEY_LEFTCTRL: uinput.ABS_Z,       # ZL Trigger -> Left Ctrl
        }

        # Map WASD to the left analog stick
        movement_map = { 'W': ecodes.KEY_W, 'A': ecodes.KEY_A, 'S': ecodes.KEY_S, 'D': ecodes.KEY_D }
        # Map IJKL to the D-pad
        dpad_map = { 'UP': ecodes.KEY_I, 'DOWN': ecodes.KEY_K, 'LEFT': ecodes.KEY_J, 'RIGHT': ecodes.KEY_L }
        # ---------------------------------------------

        def find_device_by_name(name_keyword):
            devices = [InputDevice(path) for path in list_devices()]
            for device in devices:
                if name_keyword.lower() in device.name.lower():
                    print(f"Found '{name_keyword}' device: {device.path} ({device.name})")
                    return device
            return None

        # --- Main script ---
        mouse = find_device_by_name(MOUSE_KEYWORD)
        keyboard = find_device_by_name(KEYBOARD_KEYWORD)

        if not mouse or not keyboard:
            print("Error: Could not find the specified mouse and/or keyboard device."); exit(1)

        events = (
            uinput.BTN_SOUTH, uinput.BTN_EAST, uinput.BTN_NORTH, uinput.BTN_WEST, uinput.BTN_TL, uinput.BTN_TR,
            uinput.BTN_SELECT, uinput.BTN_START, uinput.BTN_MODE, uinput.BTN_THUMBL, uinput.BTN_THUMBR,
            uinput.ABS_X + (-32767, 32767, 0, 0), uinput.ABS_Y + (-32767, 32767, 0, 0),
            uinput.ABS_RX + (-32767, 32767, 0, 2000),
            uinput.ABS_RY + (-32767, 32767, 0, 2000),
            uinput.ABS_Z + (0, 1023, 0, 0), uinput.ABS_RZ + (0, 1023, 0, 0),
            uinput.ABS_HAT0X + (-1, 1, 0, 0), uinput.ABS_HAT0Y + (-1, 1, 0, 0),
        )

        # Invert maps for faster lookups
        movement_map_inv = {v: k for k, v in movement_map.items()}
        dpad_map_inv = {v: k for k, v in dpad_map.items()}

        key_states = { 'W': False, 'A': False, 'S': False, 'D': False }
        dpad_states = { 'UP': False, 'DOWN': False, 'LEFT': False, 'RIGHT': False }

        try:
            with uinput.Device(events, name="Virtual Xbox 360 Controller") as device:
                # --- START: Flush all inputs on startup ---
                print("Flushing initial controller state to neutral...")
                device.emit(uinput.ABS_X, 0, syn=False)
                device.emit(uinput.ABS_Y, 0, syn=False)
                device.emit(uinput.ABS_RX, 0, syn=False)
                device.emit(uinput.ABS_RY, 0, syn=False)
                device.emit(uinput.ABS_Z, 0, syn=False)
                device.emit(uinput.ABS_RZ, 0, syn=False)
                device.emit(uinput.ABS_HAT0X, 0, syn=False)
                device.emit(uinput.ABS_HAT0Y, 0, syn=False)
                all_buttons = [
                    uinput.BTN_SOUTH, uinput.BTN_EAST, uinput.BTN_NORTH, uinput.BTN_WEST,
                    uinput.BTN_TL, uinput.BTN_TR, uinput.BTN_SELECT, uinput.BTN_START,
                    uinput.BTN_MODE, uinput.BTN_THUMBL, uinput.BTN_THUMBR
                ]
                for btn in all_buttons:
                    device.emit(btn, 0, syn=False)
                device.syn()
                # --- END: Flush block ---

                print("Virtual controller created."); print("Controls are ON. Press F1 to toggle.")
                is_grabbed = True; mouse.grab(); keyboard.grab()
                lx, ly, rx, ry, hat0x, hat0y = 0, 0, 0, 0, 0, 0
                scale = 150; needs_sync = False
                last_mouse_move_time = time.time()

                while True:
                    r, w, x = select.select([mouse, keyboard], [], [], MOUSE_RESET_TIMEOUT)

                    for dev in r:
                        for event in dev.read():
                            if dev == keyboard and event.type == ecodes.EV_KEY and event.code == ecodes.KEY_F1 and event.value == 1:
                                is_grabbed = not is_grabbed
                                if is_grabbed: print("Controls ON"); mouse.grab(); keyboard.grab()
                                else: print("Controls OFF. Press F1 to re-enable."); mouse.ungrab(); keyboard.ungrab()
                                continue

                            if is_grabbed:
                                if dev == mouse:
                                    if event.type == ecodes.EV_REL:
                                        last_mouse_move_time = time.time()
                                        if event.code == ecodes.REL_X: rx += event.value * scale
                                        elif event.code == ecodes.REL_Y: ry += event.value * scale
                                        rx, ry = max(-32767, min(32767, rx)), max(-32767, min(32767, ry))
                                        device.emit(uinput.ABS_RX, rx, syn=False); device.emit(uinput.ABS_RY, ry, syn=False)
                                        needs_sync = True
                                    elif event.type == ecodes.EV_KEY:
                                        if event.code == ecodes.BTN_LEFT:
                                            device.emit(uinput.BTN_NORTH, (event.value != 0), syn=False); needs_sync = True # Y Button
                                        elif event.code == ecodes.BTN_RIGHT:
                                            is_pressed = (event.value != 0)
                                            device.emit(uinput.ABS_RZ, 1023 if is_pressed else 0, syn=False); needs_sync = True # ZR Trigger

                                if dev == keyboard and event.type == ecodes.EV_KEY:
                                    if event.code in button_map:
                                        device.emit(button_map[event.code], (event.value != 0), syn=False); needs_sync = True
                                    elif event.code in trigger_map:
                                        is_pressed = (event.value != 0)
                                        device.emit(trigger_map[event.code], 1023 if is_pressed else 0, syn=False); needs_sync = True
                                    elif event.code in movement_map_inv:
                                        key_states[movement_map_inv[event.code]] = (event.value != 0)
                                        new_lx = 32767 if key_states['D'] else -32767 if key_states['A'] else 0
                                        new_ly = 32767 if key_states['S'] else -32767 if key_states['W'] else 0
                                        if new_lx != lx or new_ly != ly:
                                            lx, ly = new_lx, new_ly
                                            device.emit(uinput.ABS_X, lx, syn=False); device.emit(uinput.ABS_Y, ly, syn=False)
                                            needs_sync = True
                                    elif event.code in dpad_map_inv:
                                        dpad_states[dpad_map_inv[event.code]] = (event.value != 0)
                                        new_hat0x = 1 if dpad_states['RIGHT'] else -1 if dpad_states['LEFT'] else 0
                                        new_hat0y = 1 if dpad_states['DOWN'] else -1 if dpad_states['UP'] else 0
                                        if new_hat0x != hat0x or new_hat0y != hat0y:
                                            hat0x, hat0y = new_hat0x, new_hat0y
                                            device.emit(uinput.ABS_HAT0X, hat0x, syn=False); device.emit(uinput.ABS_HAT0Y, hat0y, syn=False)
                                            needs_sync = True

                    if is_grabbed and (rx != 0 or ry != 0):
                        if (time.time() - last_mouse_move_time) > MOUSE_RESET_TIMEOUT:
                            rx, ry = 0, 0
                            device.emit(uinput.ABS_RX, rx, syn=False)
                            device.emit(uinput.ABS_RY, ry, syn=False)
                            needs_sync = True

                    if is_grabbed and needs_sync:
                        device.syn()
                        needs_sync = False

        except KeyboardInterrupt: print("\nStopping...")
        except Exception as e: print(f"An error occurred: {e}")
        finally:
            print("Releasing mouse and keyboard control.")
            if 'mouse' in locals() and mouse: mouse.ungrab()
            if 'keyboard' in locals() and keyboard: keyboard.ungrab()
    print("⏹️ Interface thread has stopped.")

