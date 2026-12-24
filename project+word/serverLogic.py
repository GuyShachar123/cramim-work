import ServerComm
import queue
import dbClass
import hashlib
import secrets
import hmac

def hash_password(password, salt):

    bytes = f"{salt}{password}".encode()
    return hashlib.sha256(bytes).hexdigest()

if __name__ == "__main__":
    db = dbClass.DB()

    recv_queue = queue.Queue()
    com = ServerComm.ServerComm(7766, recv_queue)
    while True:
        try:
            addr, msg = recv_queue.get(timeout=1.0)
            if msg.startswith("login"):
                parts = msg.split(",")
                user = parts[1]
                password = parts[2]
                auth_row = db.get_user_auth(user)
                if auth_row:
                    stored_hash, salt = auth_row
                    candidate_hash = hash_password(password, salt)
                    if hmac.compare_digest(stored_hash, candidate_hash):
                        com.send_msg("GOODlogin", addr)
                    else:
                        com.send_msg("BADlogin", addr)
                else:
                    com.send_msg("BADlogin", addr)
            elif msg.startswith("signup"):
                parts = msg.split(",")
                user = parts[1]
                password = parts[2]
                if not user or not password:
                    com.send_msg("BADsignup", addr)
                elif db.user_exists(user):
                    com.send_msg("userExists", addr)
                else:
                    salt = secrets.token_hex(16)
                    hashed = hash_password(password, salt)
                    if db.add_user(user, hashed, salt):
                        com.send_msg("GOODsignup", addr)
                    else:
                        com.send_msg("BADsignup", addr)
        except queue.Empty:
            continue