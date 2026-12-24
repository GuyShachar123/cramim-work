import socket
import threading
import time
from diffieHellman import DiffieHellman
from AESClass import AESCipher


class ServerComm:
    def __init__(self, port, recvQ):
        """
        enter: port int, recvQ queue
        exit: starts server listening on port
        """
        print(f"Server listening on port {port}")
        self.my_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.my_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.my_sock.bind(("0.0.0.0", port))
        self.my_sock.listen()
        self.my_sock.settimeout(1.0)
        self.recvQ = recvQ
        self.client_aes = {}   # addr -> aes cipher
        self.client_socks = {} # addr -> client socket
        self.running = True
        self.lock = threading.Lock()

        # Start accept thread
        self.accept_thread = threading.Thread(target=self._accept_loop, daemon=True)
        self.accept_thread.start()

    def _accept_loop(self):
        """
        accepts incoming TCP connections and starts a receiver thread per client
        """
        while self.running:
            try:
                conn, addr = self.my_sock.accept()
                conn.settimeout(1.0)
                with self.lock:
                    self.client_socks[addr] = conn
                threading.Thread(
                    target=self._receive_loop, args=(conn, addr), daemon=True
                ).start()
            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    print(f"Accept error: {e}")
                break

    def _exchange_keys(self, conn, addr, received_msg):
        """
        enter conn, addr and received_msg
        exchanges keys with client using Diffie-Hellman
        """
        p = 991
        g = 5
        dh = DiffieHellman(p, g)
        my_public = dh.generate_public_key()
        data = received_msg

        try:
            # Get client's public key from message
            client_public = int(data[6:].decode())

            # Send server's public key
            msg = f"KEYEX:{my_public}".encode()
            conn.sendall(msg)

        except Exception as e:
            print(f"Key exchange failed: {e}")
            return

        # Calculate shared secret
        secret = dh.generate_shared_secret(client_public)
        aes_object = AESCipher(secret)

        with self.lock:
            self.client_aes[addr] = aes_object

        print(f"Key established with {addr}")

    def _receive_loop(self, conn, addr):
        """
        enter conn, addr
        continuously receives messages from client
        """
        while self.running:
            try:
                data = conn.recv(1024)
                if not data:
                    break

                # Handle key exchange if needed
                if addr not in self.client_aes:
                    if data.startswith(b"KEYEX:"):
                        threading.Thread(
                            target=self._exchange_keys, args=(conn, addr, data), daemon=True
                        ).start()
                    else:
                        print(f"Received non-key message from {addr} before key exchange not adding")
                else:
                    decrypted = self.client_aes[addr].decrypt_file(data)
                    self.recvQ.put((addr, decrypted.decode()))

            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    print(f"Receive error: {e}")
                break

        with self.lock:
            self.client_aes.pop(addr, None)
            self.client_socks.pop(addr, None)
        try:
            conn.close()
        except:
            pass

    def close(self):
        """
        closes server and client sockets
        """
        self.running = False
        with self.lock:
            for conn in self.client_socks.values():
                try:
                    conn.close()
                except:
                    pass
            self.client_socks.clear()
        try:
            self.my_sock.close()
        except:
            pass
        print("Server closed")

    def send_msg(self, msg, target_addr):
        """
        enter: msg string, target_addr
        exit: sends encrypted message to target
        """
        conn = self.client_socks.get(target_addr)
        if not conn:
            return

        if target_addr in self.client_aes:
            encrypted = self.client_aes[target_addr].encrypt_bytes(msg.encode())
            try:
                conn.sendall(encrypted)
            except Exception as e:
                print(f"Send error to {target_addr}: {e}")
        else:
            self.send_raw(msg, target_addr)

    def send_raw(self, msg, target):
        """
        enter: msg string/bytes, target
        exit: sends raw (unencrypted) message
        """
        conn = self.client_socks.get(target)
        if not conn:
            return

        try:
            if isinstance(msg, str):
                msg = msg.encode()
            conn.sendall(msg)
        except Exception as e:
            print(f"Raw send error: {e}")