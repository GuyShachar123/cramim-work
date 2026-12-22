import pyautogui
import threading
import time
import keyboard
from pynput.mouse import Controller
from pynput.mouse import Listener, Button
import io
import ControlClientComm
import queue

screen_width, screen_height = pyautogui.size()
mouse = Controller()

        
def handle_mouse(cords_str):
    """
    Move the mouse to the given screen coordinates.

    Args:
        cords_str (str): A string like '(x,y)' representing coordinates.
    """
    try:
        cords_tuple = tuple(map(float, cords_str.strip("()").split(",")))
        mouse.position = cords_tuple
    except Exception as e:
        pass

def handle_keyboard(key):
    """
    Simulate a key press and release on the local machine.

    Args:
        key (str): The key to press (e.g., 'a', 'ctrl+c').
    """
    try:
        keyboard.press_and_release(key)
    except Exception as e:
        pass

def handle_mouse_press(butoon):
    """
    Simulate a mouse click (left or right button).

    Args:
        butoon (str): String representation of button (e.g., 'Button.left').
    """
    button_str = butoon
    try:
        if button_str == "Button.left":
            mouse.click(Button.left)
        elif button_str == "Button.right":
            mouse.click(Button.right)
    except Exception as e:
        pass

def send_screen_loop(com):
    while True:
        try:
            screenshot = pyautogui.screenshot()
            buffer = io.BytesIO()
            screenshot.save(buffer, format="JPEG", quality=30)
            img_bytes = buffer.getvalue()
            
            total_size = len(img_bytes)
            header = b"imag" + str(total_size).zfill(6).encode()
            com.send_encoded_msg(header + img_bytes[:1004])
            
            chunk_size = 1024
            for i in range(1004, total_size, chunk_size):
                chunk = img_bytes[i:i + chunk_size]
                com.send_encoded_msg(chunk)

            time.sleep(0.033)
        except Exception as e:
            break

def listener_thread_keyboard(recv_queue):
    """
    Listen for control commands (keyboard, mouse movement, mouse click) from the server.
    """
    while True:
       
        try:
            msg = recv_queue.get()
           
            if "<<key_Pressed>>" in msg:
                handle_keyboard(msg[len('<<key_Pressed>>'):])

        except Exception as e:
            pass



def listener_thread_mouse(recv_queue):
    """
    Listen for control commands (keyboard, mouse movement, mouse click) from the server.
    """
    while True:
       
        try:
            msg = recv_queue.get()
            if "<<sending_cords>>" in msg:
                handle_mouse(msg[len('<<sending_cords>>'):])

            if "<<mouse_press>>" in msg:
                handle_mouse_press(msg[len('<<mouse_press>>'):])

        except Exception as e:
            pass



if __name__ == "__main__":
    recv_queue = queue.Queue()
    recv_queue2 = queue.Queue()
    recv_queue3 = queue.Queue()
    com = ControlClientComm.ControlClientComm("127.0.0.1",7766,recv_queue)
    com2 = ControlClientComm.ControlClientComm("127.0.0.1",7767,recv_queue2)
    com3 = ControlClientComm.ControlClientComm("127.0.0.1",7768,recv_queue3)
    str1 = f"ini{screen_width},{screen_height}"
    com.send_msg(str1)

    threading.Thread(target= listener_thread_keyboard, args=(recv_queue2 ,), daemon=True).start()
    threading.Thread(target= listener_thread_mouse, args=(recv_queue3 ,), daemon=True).start()


    send_screen_loop(com)

    while True:
        time.sleep(1)
