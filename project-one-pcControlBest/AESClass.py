import base64

from Crypto.Cipher import AES
from Crypto import Random
import hashlib


class AESCipher(object):

    def __init__(self, key):
        '''
        initialize the cipher with a given key
        :param key: the key used to decrypt and encrypt
        '''
        self.bs = AES.block_size
        self.key = hashlib.sha256(str(key).encode()).digest()

    def encrypt(self, raw):
        '''
        encrypt the text
        :param raw: the text string to encrypt
        :return: the encryption (base64-encoded ciphertext)
        '''
        raw = self._pad(raw)
        iv = Random.new().read(AES.block_size)
        cipher = AES.new(self.key, AES.MODE_CBC, iv)
        return base64.b64encode(iv + cipher.encrypt(raw.encode()))

    def encrypt_bytes(self, data):
        """
        encrypt bytes
        :param data: the bytes to encrypt
        :return: the encrypted bytes
        """
        padded_data = self._pad_bytes(data)
        iv = Random.new().read(AES.block_size)
        cipher = AES.new(self.key, AES.MODE_CBC, iv)
        ciphertext = cipher.encrypt(padded_data)
        return iv + ciphertext




    def decrypt(self, enc):
        '''
        decrypt the text
        :param enc: the encrypted string (base64-encoded string containing the IV and ciphertext)
        :return: the original text
        '''
        enc = base64.b64decode(enc)
        iv = enc[:AES.block_size]
        cipher = AES.new(self.key, AES.MODE_CBC, iv)
        return self._unpad(cipher.decrypt(enc[AES.block_size:])).decode('utf-8')


    def decrypt_file(self, enc):
        """
        decrypt the bytes
        :param enc: the encrypted bytes
        :return: the original file's bytes
        """
        iv = enc[:AES.block_size]
        ciphertext = enc[AES.block_size:]
        cipher = AES.new(self.key, AES.MODE_CBC, iv)
        plaintext_padded = cipher.decrypt(ciphertext)
        return self._unpad_bytes(plaintext_padded)


    def encrypt_file(self, file_path):
        """
        encrypt the file
        :param file:
        :return: encrypted string
        """
        with open(file_path, "rb") as f:
            data = f.read()
        return self.encrypt_bytes(data)



    def _pad(self, s):
        '''
         Pads the input string (to ensure its length is a multiple of the block size)
        :param s: The input string to pad
        :return: the padded string
        '''
        return s + (self.bs - len(s) % self.bs) * chr(self.bs - len(s) % self.bs)

    def _pad_bytes(self, s):
        '''
         Pads the input string (to ensure its length is a multiple of the block size)
        :param s: The input string to pad
        :return: the padded string
        '''
        n = self.bs - (len(s) % self.bs)
        padding = bytes([n])*n
        return s + padding



    @staticmethod
    def _unpad(s):
        '''
         removes PKCS#7 padding from the decrypted text.
        :param s: the padded text as bytes
        :return: the unpadded text as bytes
        '''
        return s[:-ord(s[len(s)- 1 :])]


    @staticmethod
    def _unpad_bytes(s):
        '''
         removes PKCS#7 padding from the decrypted text.
        :param s: padded bytes
        :return: unpadded bytes
        '''
        padding_len = s[-1]
        return s[:-padding_len]
