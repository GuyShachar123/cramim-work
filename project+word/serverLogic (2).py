import ServerComm
import queue
import dbClass
import hashlib
if __name__ == "__main__":
    db = dbClass.DB()

    recv_queue = queue.Queue()
    com = ServerComm.ServerComm(7766, recv_queue)
    while True:
        try:
            addr, msg = recv_queue.get(timeout=1.0)
            if msg.startswith("login"):
                user = msg.split(',')[1]
                password = msg.split(',')[2]
                hashed = hashlib.sha256(password.encode()).hexdigest()
                if db.user_exists(user) and db.verify_user(user,hashed):
                    com.send_msg("GOODlogin",addr)
                else:
                    com.send_msg("BADlogin", addr)
            elif msg.startswith("signup"):
                user = msg.split(',')[1]
                password = msg.split(',')[2]
                hashed = hashlib.sha256(password.encode()).hexdigest()
                if db.user_exists(user):
                    com.send_msg("userExists",addr)
                else:
                    db.add_user(user,hashed)
                    com.send_msg("GOODsignup",addr)
        except queue.Empty:
            continue