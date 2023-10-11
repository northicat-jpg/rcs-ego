from crccheck.crc import Crc16X25

# CRC16-X25
def calc_crc16(data):
    crcinst = Crc16X25()
    crcinst.process(data)
    return crcinst.finalbytes()


