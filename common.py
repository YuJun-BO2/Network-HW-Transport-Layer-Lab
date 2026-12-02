"""Instructional ABP packet format. Fixed support file; students do not edit.
Packet: type(1B 'D'/'A'), seq(1B 0/1), payload_length(2B network order),
        payload(0..512B), CRC32(4B network order) over header+payload.
CRC32 here is a lab error-detection mechanism, NOT TCP/UDP checksum.
"""
import struct
import zlib

MAX_PAYLOAD = 512
HEADER_LEN = 4
CHECKSUM_LEN = 4

class PacketError(ValueError):
    pass

def build_packet(packet_type, seq, payload=b''):
    if packet_type not in ('D', 'A'):
        raise ValueError('packet_type must be D or A')
    if seq not in (0, 1):
        raise ValueError('sequence must be 0 or 1')
    if isinstance(payload, str):
        payload = payload.encode('utf-8')
    if len(payload) > MAX_PAYLOAD or (packet_type == 'A' and payload):
        raise ValueError('invalid payload length')
    body = struct.pack('!cBH', packet_type.encode('ascii'), seq, len(payload)) + payload
    return body + struct.pack('!I', zlib.crc32(body) & 0xFFFFFFFF)

def parse_packet(raw, verify_checksum=True):
    if len(raw) < HEADER_LEN + CHECKSUM_LEN:
        raise PacketError('too short')
    try:
        raw_type, seq, nbytes = struct.unpack('!cBH', raw[:HEADER_LEN])
        packet_type = raw_type.decode('ascii')
    except Exception as exc:
        raise PacketError('invalid header') from exc
    if packet_type not in ('D','A') or seq not in (0,1):
        raise PacketError('invalid type or sequence')
    if nbytes > MAX_PAYLOAD or (packet_type == 'A' and nbytes != 0):
        raise PacketError('invalid length')
    if len(raw) != HEADER_LEN + nbytes + CHECKSUM_LEN:
        raise PacketError('packet size mismatch')
    expected, = struct.unpack('!I', raw[-4:])
    actual = zlib.crc32(raw[:-4]) & 0xFFFFFFFF
    if verify_checksum and expected != actual:
        raise PacketError('checksum mismatch')
    return {'type': packet_type, 'seq': seq, 'payload': raw[4:-4],
            'checksum_ok': expected == actual}
