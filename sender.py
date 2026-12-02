"""STUDENT EDIT FILE: intentionally incomplete reliable-UDP sender.
Diagnose failures using tests and logs. Preserve CLI and event names.
"""
import argparse
import json
import socket
import time
from common import build_packet, parse_packet, PacketError
from eventlog import EventLogger


def run(args):
    log = EventLogger(args.log)
    with open(args.messages, 'r', encoding='utf-8') as f:
        messages = json.load(f)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(('127.0.0.1', 0))
        # 解析目的位址，供後續驗證 ACK 來源。
        target = (socket.gethostbyname(args.host), args.port)
        for index, message in enumerate(messages):
            seq = index % 2
            packet = build_packet('D', seq, message.encode('utf-8'))
            # 同一筆資料逾時後重傳，直到收到正確 ACK 或達到嘗試上限。
            for attempt in range(1, args.max_attempts + 1):
                sock.sendto(packet, target)
                log.write('SEND', index=index, seq=seq, attempt=attempt)
                # 固定本次截止時間，避免無效 ACK 重設等待時間。
                deadline = time.monotonic() + args.rto
                acknowledged = False
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        log.write('TIMEOUT', index=index, seq=seq)
                        break
                    sock.settimeout(remaining)
                    try:
                        ack_bytes, address = sock.recvfrom(2048)
                    except socket.timeout:
                        log.write('TIMEOUT', index=index, seq=seq)
                        break
                    # 只接受來源、格式和序號都正確的 ACK。
                    if address != target:
                        log.write('ACK_IGNORE', index=index, reason='wrong source')
                        continue
                    try:
                        ack = parse_packet(ack_bytes, verify_checksum=True)
                    except PacketError:
                        log.write('ACK_IGNORE', index=index, reason='malformed')
                        continue
                    if ack['type'] != 'A':
                        log.write('ACK_IGNORE', index=index, reason='not ACK')
                    elif ack['seq'] != seq:
                        log.write('ACK_IGNORE', index=index, reason='wrong sequence')
                    else:
                        log.write('ACK_ACCEPT', index=index, seq=ack['seq'])
                        acknowledged = True
                        break
                if acknowledged:
                    break
            else:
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
