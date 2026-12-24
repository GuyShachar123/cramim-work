def pack(header, size, payload):
    return (header.zfill(10)+str(size).zfill(6)+payload).encode()
def unPack(msg):
    pass