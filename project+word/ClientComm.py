import socket
import threading
from diffieHellman import DiffieHellman
from AESClass import AESCipher


class ClientComm:
    def __init__(self, serverIp, port, recvQ):
        """
        enter: serverIp string, port int, recvQ queue
        exit: starts client thread and connects to server
        """
        print(f"Connecting to {serverIp}:{port}")
        self.server_addr = (serverIp, port)
        self.my_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.my_sock.settimeout(1.0)
        self.recvQ = recvQ
        self.secret_aes = None
        self.running = True
        self.connected = False
        self.socket_valid = True

        try:
            self.my_sock.connect(self.server_addr)
        except Exception as e:
            print(f"Connection failed: {e}")
            self.close_client()
            return

        # Start key exchange
        self._exchange_keys()
        if not self.connected:
            return

        # Start receiver thread
        self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
        self.receive_thread.start()

    def _exchange_keys(self):
        """
        exchanges keys with server using Diffie-Hellman
        """
        p = 991
        g = 5
        dh = DiffieHellman(p, g)
        my_public = dh.generate_public_key()

        try:
            # Send public key to server
            self.my_sock.sendall(f"KEYEX:{my_public}".encode())

            # Wait for server's public key
            data = self.my_sock.recv(1024)
            if not data or not data.startswith(b"KEYEX:"):
                raise ValueError(f"Unexpected key exchange response: {data!r}")

            server_public = int(data[6:].decode())
            secret = dh.generate_shared_secret(server_public)
            self.secret_aes = AESCipher(secret)
            self.connected = True
            print("Key exchange complete")

        except Exception as e:
            print(f"Key exchange failed: {e}")
            self.close_client()

    def _receive_loop(self):
        """
        continuously receives messages and puts them into recvQ
        """
        while self.running:
            try:
                data = self.my_sock.recv(1024)
                if not data:
                    break

                # Try to decrypt if we have AES
                if self.secret_aes:
                    decrypted = self.secret_aes.decrypt_file(data).decode()
                    self.recvQ.put(decrypted)
                else:
                    # Raw message before key exchange
                    self.recvQ.put(data.decode())

            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    print(f"Receive error: {e}")
                break

    def close_client(self):
        """
        closes client socket
        """
        self.running = False
        self.connected = False
        self.socket_valid = False
        try:
            self.my_sock.close()
        except:
            pass

    def send_msg(self, msg):
        """
        enter: msg string
        exit: sends message to server (encrypted if possible)
        """
        if not self.socket_valid:
            return

        try:
            if self.secret_aes:
                encrypted = self.secret_aes.encrypt_bytes(msg.encode())
                self.my_sock.sendall(encrypted)
            else:
                self.my_sock.sendall(msg.encode())
        except Exception as e:
            print(f"Send error: {e}")
            self.connected = False

    def send_encoded_msg(self, msg):
        """
        enter: msg bytes
        exit: sends message to server (encrypted if possible)
        """
        if not self.socket_valid:
            return

        try:
            if self.secret_aes:
                encrypted = self.secret_aes.encrypt_bytes(msg)
                self.my_sock.sendall(encrypted)
            else:
                self.my_sock.sendall(msg)
        except Exception as e:
            print(f"Send error: {e}")
            self.connected = False
