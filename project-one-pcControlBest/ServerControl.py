import pyautogui
import socket
import threading
import time
import keyboard
from pynput.mouse import Controller
from pynput.mouse import Listener, Button
from tkinter import *
from PIL import Image, ImageTk
import io
import ControlServerComm
import queue
window = Tk()
window.attributes('-fullscreen', True)
window.overrideredirect(True)
window.config(bg="black")

screen_width = window.winfo_screenwidth()
screen_height = window.winfo_screenheight()


def exit_fullscreen(event=None):
    """
    Exit full screen and show window borders when Escape is pressed.
    """
    window.overrideredirect(False)
    window.attributes('-fullscreen', False)


window.bind("<Escape>", exit_fullscreen)

mouse = Controller()

bg_label = Label(window)
bg_label.place(x=0, y=0, relwidth=1, relheight=1)


def check_for_keypress():
    """
    Listens for a key press event.
    :return: The name of the key pressed or "exit" if Esc was pressed.
    """
    if keyboard.is_pressed('esc'):
        return "exit"

    event = keyboard.read_event()
    if event.event_type == "down":
        return event.name
    return None


def send_keyboard_input(com,client_addr):
    """
    Sends a keypress to the client over the socket.
    :param client_sock: The client socket.
    """
    key = check_for_keypress()
    if key and key != "exit":
      
        full = "<<key_Pressed>>" + key
        com.send_msg(full,client_addr)
        time.sleep(0.1)
    


    


def send_mouse_position(com, tx, ty,client_addr):
    """
    Sends the current mouse position to the client, scaled to target resolution.
    :param client_sock: The client socket.
    :param tx: Target screen width (remote).
    :param ty: Target screen height (remote).
    """
    myx, myy = pyautogui.size()
    scale_x = tx / myx
    scale_y = ty / myy
    mouse_x, mouse_y = mouse.position
    cords = str((mouse_x * scale_x, mouse_y * scale_y))
    
    full = "<<sending_cords>>" + cords
    com.send_msg(full,client_addr)





def create_on_click_handler(com,client_addr):
    """
    Creates a click event handler to send mouse button presses.
    :param client_sock: The client socket.
    :return: A function to handle mouse click events.
    """
    def on_click(x, y, button, pressed):
        if pressed:
        
            full = "<<mouse_press>>" + str(button)
            com.send_msg(full,client_addr)
            
    return on_click


def mouse_press_threaded_func(com,client_addr):
    """
    Runs mouse press listener in a separate thread.
    :param client: The client socket.
    """
    click_handler = create_on_click_handler(com,client_addr)
    listener = Listener(on_click=click_handler)
    listener.start()


def keyboard_thread_func(com,client_addr):
    """
    Continuously sends keyboard input to the client in a thread.
    :param sock: The client socket.
    """
    while True:
        send_keyboard_input(com,client_addr)


def mouse_thread_func(com, tx, ty,client_addr):
    """
    Continuously sends mouse position to the client in a thread.
    :param sock: The client socket.
    :param tx: Target screen width.
    :param ty: Target screen height.
    """
    last_position = None
    last_sent_time = 0
    while True:
        current_position = mouse.position
        now = time.time()

        if current_position != last_position and now - last_sent_time > 0.1:
            send_mouse_position(com, tx, ty,client_addr)
            last_position = current_position
            last_sent_time = now

        time.sleep(0.01)



def update_picture(pic_q):
    """
    Checks the picture queue non-blockingly and updates the GUI on the main thread.
    """
    try:
        frame_data = pic_q.get_nowait()

        image_stream = io.BytesIO(frame_data)
        img = Image.open(image_stream)
        img = img.resize((screen_width, screen_height), Image.Resampling.LANCZOS)

        photo = ImageTk.PhotoImage(img)
        bg_label.config(image=photo)
        bg_label.image = photo
    except queue.Empty:
        pass
    except Exception as e:
        pass
    
    window.after(10, update_picture, pic_q)


if __name__ == "__main__":
    recv_queue = queue.Queue()
    recv_queue2 = queue.Queue()
    recv_queue3 = queue.Queue()
    pic_q = queue.Queue()
    pic_q2 = queue.Queue()
    pic_q3 = queue.Queue()
    com = ControlServerComm.ControlServerComm(7766,recv_queue,pic_q)
    com2 = ControlServerComm.ControlServerComm(7767,recv_queue2,pic_q2)
    com3 = ControlServerComm.ControlServerComm(7768,recv_queue3,pic_q3)
   

    while True:
        try:
            addr, msg = recv_queue.get(timeout=1.0)
            if "ini" in msg:
                client_addr = addr
                target_size = msg[3:]
                break
        except queue.Empty:
            continue


    

    tup = tuple(map(float, target_size.split(",")))
    targetx, targety = tup[0], tup[1]

    
    threading.Thread(target=keyboard_thread_func, args=(com,client_addr), daemon=True).start()

    threading.Thread(target=mouse_thread_func, args=(com2, targetx, targety,client_addr), daemon=True).start()

    threading.Thread(target=mouse_press_threaded_func, args=(com3,client_addr), daemon=True).start()

    window.after(10, update_picture, pic_q)
    
    window.mainloop()
