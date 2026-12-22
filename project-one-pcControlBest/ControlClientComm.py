import socket
import threading
from diffieHellman import DiffieHellman
from AESClass import AESCipher

class ControlClientComm:
    def __init__(self, serverIp, port, recvQ):
        """
        enter: serverIp string, port int, recvQ queue
        exit: starts client thread and connects to server
        """
        self.server_addr = (serverIp, port)
        self.my_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.my_sock.settimeout(1.0)
        self.recvQ = recvQ
        self.secret_aes = None
        self.running = True
        self.connected = False
        self.socket_valid = True
        
        self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
        self.receive_thread.start()
        
        self._exchange_keys()

    def _exchange_keys(self):
        """
        exchanges keys with server using Diffie-Hellman
        """
        p = 991
        g = 5
        dh = DiffieHellman(p, g)
        my_public = dh.generate_public_key()

        try:
            self.my_sock.sendto(f"KEYEX:{my_public}".encode(), self.server_addr)
            
            data, addr = self.my_sock.recvfrom(1024)
            if data.startswith(b"KEYEX:"):
                server_public = int(data[6:].decode())
                secret = dh.generate_shared_secret(server_public)
                self.secret_aes = AESCipher(secret)
                self.connected = True
                
        except Exception as e:
            self.close_client()

    def _receive_loop(self):
        """
        continuously receives messages and puts them into recvQ
        """
        while self.running:
            try:
                data, addr = self.my_sock.recvfrom(2048)
                
                if self.secret_aes:
                   
                    decrypted = self.secret_aes.decrypt_file(data).decode()
                    self.recvQ.put(decrypted)
                    
                else:
                    self.recvQ.put(data.decode())
                    
            except socket.timeout:
                continue
            except Exception as e:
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
                self.my_sock.sendto(encrypted, self.server_addr)
            else:
                self.my_sock.sendto(msg.encode(), self.server_addr)
        except Exception as e:
            self.connected = False

    def send_encoded_msg(self, msg):
            """
            enter: msg string
            exit: sends message to server (encrypted if possible)
            """
            if not self.socket_valid:
                return
                
            try:
                if self.secret_aes:
                    encrypted = self.secret_aes.encrypt_bytes(msg)
                    self.my_sock.sendto(encrypted, self.server_addr)
                else:
                    self.my_sock.sendto(msg, self.server_addr)
            except Exception as e:
                self.connected = False
