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
        # 依交替序號判斷新資料與重複資料。
        expected_seq = 0
        delivered = False
        while True:
            try:
                data, address = sock.recvfrom(2048)
            except socket.timeout:
                continue
            try:
                # 驗證封包格式和 CRC32，避免交付損毀資料。
                pkt = parse_packet(data, verify_checksum=True)
            except PacketError as exc:
                log.write('CORRUPT', reason=str(exc))
                continue
            if pkt['type'] != 'D':
                continue
            # 新資料只交付一次；重複資料仍需重送 ACK。
            if pkt['seq'] == expected_seq:
                try:
                    payload_text = pkt['payload'].decode('utf-8')
                except UnicodeDecodeError:
                    log.write('CORRUPT', reason='invalid UTF-8')
                    continue
                log.write('DELIVER', seq=pkt['seq'], message=payload_text)
                expected_seq = 1 - expected_seq
                delivered = True
            elif not delivered:
                # 尚未交付第一筆資料時，不能確認非預期序號。
                continue
            ack = build_packet('A', pkt['seq'])
            sock.sendto(ack, address)
            log.write('ACK_SEND', seq=pkt['seq'])

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--port', type=int, required=True)
    p.add_argument('--log', default='receiver.jsonl')
    p.add_argument('--ready', default='')
    raise SystemExit(run(p.parse_args()))
