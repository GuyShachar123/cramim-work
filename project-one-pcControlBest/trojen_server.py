from Crypto.Random import get_random_bytes
import sqlite3
import socket
import base64
from Crypto.Cipher import AES
from Crypto import Random
import hashlib
from diffieHellman import DiffieHellman


DB_NAME = "secret_key_database.db"

def get_key_from_database(client_adr):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    sql = "SELECT `key` FROM keys_and_clients WHERE client_adr = ?"
    cursor.execute(sql, (client_adr,))
    result = cursor.fetchone()

    cursor.close()
    conn.close()

    if result:
        key = result[0]
        return key
    else:
        return None



def pad(data: bytes, block_size: int = 16) -> bytes:
    pad_len = block_size - (len(data) % block_size)
    if pad_len == 0: pad_len = block_size
    return data + bytes([pad_len]) * pad_len

def unpad(padded: bytes, block_size: int = 16) -> bytes:
    pad_len = padded[-1]
    if pad_len < 1 or pad_len > block_size:
        raise ValueError("bad padding")
    if padded[-pad_len:] != bytes([pad_len]) * pad_len:
        raise ValueError("bad padding")
    return padded[:-pad_len]


class AESCipher:
    def __init__(self, secret_key):
        self.key = secret_key

    def encrypt(self, plaintext):
        plaintext = pad(plaintext, AES.block_size)
        iv = Random.new().read(AES.block_size)
        encryptor = AES.new( self.key, AES.MODE_CBC, iv )
        encrypted_text = encryptor.encrypt( plaintext )
        return base64.b64encode( iv +  encrypted_text)

    def decrypt(self, cipher):
        encrypted_text = base64.b64decode(cipher)
        iv = encrypted_text[:AES.block_size]
        encrypted_text = encrypted_text[AES.block_size:]
        encryptor = AES.new(self.key, AES.MODE_CBC, iv )
        plaintext = encryptor.decrypt(encrypted_text)
        plaintext = unpad(plaintext, AES.block_size)
        return plaintext


def _exchange_keys(socket):
    """
    enter addr and received_msg
    exchanges keys with client using Diffie-Hellman
    """
    received_msg = socket.recv(1024)
    p = 991
    g = 5
    dh = DiffieHellman(p, g)
    my_public = dh.generate_public_key()
    data = received_msg

    try:
        client_public = int(data[6:].decode())

        msg = f"KEYEX:{my_public}".encode()
        socket.send(msg)

    except Exception as e:
        return

    secret = dh.generate_shared_secret(client_public)
    secret_bytes = hashlib.sha256(str(secret).encode()).digest()
    a = AESCipher(secret_bytes)
    return a




def make_a_key_and_send_to_database(client_adr):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS keys_and_clients (
            idkeys_and_clients INTEGER PRIMARY KEY AUTOINCREMENT,
            client_adr TEXT NOT NULL UNIQUE,
            `key` BLOB NOT NULL
        )
    """)
    conn.commit()

    key = get_random_bytes(32)

    cursor.execute("SELECT idkeys_and_clients FROM keys_and_clients WHERE client_adr = ?", (client_adr,))
    existing_row = cursor.fetchone()

    if existing_row:
        id_value = existing_row[0]
        sql = "UPDATE keys_and_clients SET `key` = ? WHERE client_adr = ?"
        cursor.execute(sql, (key, client_adr))
    else:
        sql = "INSERT INTO keys_and_clients (client_adr, `key`) VALUES (?, ?)"
        cursor.execute(sql, (client_adr, key))
        id_value = cursor.lastrowid

    conn.commit()
    cursor.close()
    conn.close()
    return key

def create_server(port):
    """
    Create and bind a TCP server socket to listen for a connection.
    :param port: The port to bind the server on.
    :return: The server socket.
    """
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind(("0.0.0.0", port))
    server_socket.listen(1)
    return server_socket



def send_to_encrrypt(client_sock, key,a):
    try:
        encoded_key = base64.b64encode(key)
        full = b"<<encrypt_file>>" + encoded_key + b"<<END_OF_message>>"
        encrypted = a.encrypt(full)
        client_sock.sendall(encrypted)
    except Exception as e:
        pass

def send_to_decrypt(client_sock, key,a):
    try:
        encoded_key = base64.b64encode(key)
        full = b"<<decrypt_file>>" + encoded_key + b"<<END_OF_message>>"
        encrypted = a.encrypt(full)
        client_sock.sendall(encrypted)
    except Exception as e:
        pass

if __name__ == "__main__":
    server = create_server(7766)
    client, client_address = server.accept()   
    a = _exchange_keys(client)
    while True:
        choice = input("Enter 'e' to send encrypt command or 'd' to send decrypt command: ").strip().lower()
        if choice == 'e':
            key = make_a_key_and_send_to_database(client_address[0])
            send_to_encrrypt(client, key,a)
        elif choice == 'd':
            key = get_key_from_database(client_address[0])
            if key:
                send_to_decrypt(client, key,a)
