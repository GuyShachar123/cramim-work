import random

class DiffieHellman:
    def __init__(self, p, g):
        """
        enter: prime p, generator g
        exit: initializes private key and stores p, g
        """
        self.p = p
        self.g = g
        self.private_key = random.randint(2, p-2)

    def generate_public_key(self):
        """
        enter: none
        exit: public key to send to other party
        """
        return pow(self.g, self.private_key, self.p)

    def generate_shared_secret(self, other_public_key):
        """
        enter: other party's public key
        exit: shared secret key
        """
        return pow(other_public_key, self.private_key, self.p)

    @staticmethod
    def test():
        """
        Test function for Diffie-Hellman key exchange
        """
        p = 991
        g = 5
        
        alice = DiffieHellman(p, g)
        alice_public = alice.generate_public_key()
        
        bob = DiffieHellman(p, g)
        bob_public = bob.generate_public_key()
        
        alice_secret = alice.generate_shared_secret(bob_public)
        bob_secret = bob.generate_shared_secret(alice_public)
        
        return alice_secret == bob_secret

if __name__ == "__main__":
    DiffieHellman.test()
