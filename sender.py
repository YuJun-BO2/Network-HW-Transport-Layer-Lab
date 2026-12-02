"""STUDENT EDIT FILE: intentionally incomplete reliable-UDP sender.
Diagnose failures using tests and logs. Preserve CLI and event names.
"""
import argparse
import json
import socket
from common import build_packet, parse_packet, PacketError
from eventlog import EventLogger


def run(args):
    log = EventLogger(args.log)
    with open(args.messages, 'r', encoding='utf-8') as f:
        messages = json.load(f)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(('127.0.0.1', 0))
        sock.settimeout(args.rto)
        for index, message in enumerate(messages):
            seq = index % 2
            packet = build_packet('D', seq, message.encode('utf-8'))
            sock.sendto(packet, (args.host, args.port))
            log.write('SEND', index=index, seq=seq, attempt=1)
            try:
                ack_bytes, address = sock.recvfrom(2048)
            except socket.timeout:
                log.write('TIMEOUT', index=index, seq=seq)
                return 1
            try:
                ack = parse_packet(ack_bytes, verify_checksum=True)
            except PacketError:
                log.write('ACK_IGNORE', index=index, reason='malformed')
                return 1
            if ack['type'] == 'A':
                log.write('ACK_ACCEPT', index=index, seq=ack['seq'])
            else:
                log.write('ACK_IGNORE', index=index, reason='not ACK')
                return 1
    log.write('COMPLETE', count=len(messages))
    return 0

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--host', default='127.0.0.1')
    p.add_argument('--port', type=int, required=True)
    p.add_argument('--messages', required=True)
    p.add_argument('--rto', type=float, default=0.2)
    p.add_argument('--max-attempts', type=int, default=6)
    p.add_argument('--log', default='sender.jsonl')
    raise SystemExit(run(p.parse_args()))
