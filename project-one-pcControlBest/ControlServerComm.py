import socket
import threading
import time
from diffieHellman import DiffieHellman
from AESClass import AESCipher


class ControlServerComm:
    def __init__(self, port, recvQ,picQ):
        """
        enter: port int, recvQ queue
        exit: starts server listening on port
        """
        self.my_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.my_sock.bind(("0.0.0.0", port))
        self.my_sock.settimeout(1.0)
        self.recvQ = recvQ
        self.picQ = picQ
        self.client_aes = {}
        self.running = True
        self.lock = threading.Lock()

        self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
        self.receive_thread.start()


    def _exchange_keys(self, addr, received_msg):
        """
        enter addr and received_msg
        exchanges keys with client using Diffie-Hellman
        """
        p = 991
        g = 5
        dh = DiffieHellman(p, g)
        my_public = dh.generate_public_key()
        data = received_msg

        try:
            client_public = int(data[6:].decode())

            msg = f"KEYEX:{my_public}".encode()
            self.my_sock.sendto(msg, addr)

        except Exception as e:
            return

        secret = dh.generate_shared_secret(client_public)
        aes_object = AESCipher(secret)

        with self.lock:
            self.client_aes[addr] = aes_object


    
    def _receive_loop(self):
        """
        enter none
        continuously receives messages from clients
        """
        while self.running:
            try:
                data, addr = self.my_sock.recvfrom(2048)

                if addr not in self.client_aes:
                    if data.startswith(b"KEYEX:"):
                        threading.Thread(target=self._exchange_keys, args=(addr, data), daemon=True).start()
                else:
                  
                    

                    decrypted = self.client_aes[addr].decrypt_file(data)

                    if len(decrypted) >= 4 and decrypted[:4] == b"imag":
                        try:  
                            size = int(decrypted[4:10].decode().lstrip('0'))
                        except Exception as e:
                            continue
                        self.recive_pic(addr,decrypted,size)
                    else:

                      self.recvQ.put((addr, decrypted.decode()))
                   

            except socket.timeout:
                continue
            except Exception as e:
                break
    def recive_pic(self, addr, start_data, size):
        image_bytes = start_data[10:]
        
        start_time = time.time()
        
        try:
            while len(image_bytes) < size:
                if time.time() - start_time > 0.5:
                    return
                
                try:
                    data, addr2 = self.my_sock.recvfrom(2048)
                    if addr == addr2:
                        image_bytes += self.client_aes[addr].decrypt_file(data)
                except socket.timeout:
                    continue
                    
            self.picQ.put(image_bytes)
            
        except Exception as e:
            pass
        

        

    def close(self):
        """
        closes server socket
        """
        self.running = False
        try:
            self.my_sock.close()
        except:
            pass

    def send_msg(self, msg, target_addr):
        """
        enter: msg string, target_addr
        exit: sends encrypted message to target
        """
        if target_addr in self.client_aes:
            encrypted = self.client_aes[target_addr].encrypt_bytes(msg.encode())
            try:
                self.my_sock.sendto(encrypted, target_addr)
            except Exception as e:
                pass
        else:
            self.send_raw(msg, target_addr)

    def send_raw(self, msg, target):
        """
        enter: msg string/bytes, target
        exit: sends raw (unencrypted) message
        """
        try:
            if isinstance(msg, str):
                msg = msg.encode()
            self.my_sock.sendto(msg, target)
        except Exception as e:
            pass
