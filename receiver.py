"""STUDENT EDIT FILE: intentionally incomplete reliable-UDP receiver.
Diagnose failures using tests and logs. Preserve CLI and event names.
"""
import argparse
import socket
from common import build_packet, parse_packet, PacketError
from eventlog import EventLogger


def run(args):
    log = EventLogger(args.log)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(('127.0.0.1', args.port))
        sock.settimeout(0.5)
        if args.ready:
            with open(args.ready, 'w', encoding='utf-8') as f:
                f.write('ready')
        while True:
            try:
                data, address = sock.recvfrom(2048)
            except socket.timeout:
                continue
            try:
                pkt = parse_packet(data, verify_checksum=False)
            except PacketError as exc:
                log.write('CORRUPT', reason=str(exc))
                continue
            if pkt['type'] != 'D':
                continue
            payload_text = pkt['payload'].decode('utf-8', errors='replace')
            log.write('DELIVER', seq=pkt['seq'], message=payload_text)
            ack = build_packet('A', pkt['seq'])
            sock.sendto(ack, address)
            log.write('ACK_SEND', seq=pkt['seq'])

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--port', type=int, required=True)
    p.add_argument('--log', default='receiver.jsonl')
    p.add_argument('--ready', default='')
    raise SystemExit(run(p.parse_args()))
