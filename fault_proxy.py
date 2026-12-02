"""Fixed deterministic UDP fault injector. Do not modify.
Rules: {'direction':'DATA'|'ACK', 'seq':0|1, 'occurrence':N,
        'action':'drop'|'corrupt'|'delay'|'duplicate'|'wrong_ack',
        'delay_ms':300 (only delay)}.
An occurrence counts packets with the same direction and seq.
"""
import argparse
import heapq
import json
import select
import socket
import struct
import time
from collections import defaultdict
from common import build_packet
from eventlog import EventLogger


def main(args):
    with open(args.scenario, 'r', encoding='utf-8') as f:
        scenario = json.load(f)
    rules = scenario.get('rules', [])
    log = EventLogger(args.log)
    receiver_address = ('127.0.0.1', args.receiver_port)
    sender_address = None
    counters = defaultdict(int)
    delayed = []
    order = 0
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(('127.0.0.1', args.port))
        if args.ready:
            with open(args.ready, 'w', encoding='utf-8') as f:
                f.write('ready')
        while True:
            now = time.monotonic()
            while delayed and delayed[0][0] <= now:
                _, _, raw, target = heapq.heappop(delayed)
                sock.sendto(raw, target)
                log.write('FORWARD_DELAYED')
            timeout = max(0, min(.1, delayed[0][0] - now)) if delayed else 0.1
            ready, _, _ = select.select([sock], [], [], timeout)
            if not ready:
                continue
            raw, origin = sock.recvfrom(2048)
            is_ack = origin == receiver_address
            direction = 'ACK' if is_ack else 'DATA'
            if not is_ack:
                sender_address = origin
                target = receiver_address
            elif sender_address is not None:
                target = sender_address
            else:
                continue
            if len(raw) < 2:
                continue
            seq = raw[1]
            counters[(direction, seq)] += 1
            occurrence = counters[(direction, seq)]
            rule = next((r for r in rules if r.get('direction') == direction
                         and r.get('seq') == seq and r.get('occurrence') == occurrence), None)
            if rule is None:
                sock.sendto(raw, target)
                log.write('FORWARD', direction=direction, seq=seq, occurrence=occurrence)
                continue
            action = rule['action']
            if action == 'drop':
                log.write('DROP', direction=direction, seq=seq, occurrence=occurrence)
            elif action == 'corrupt':
                modified = bytearray(raw)
                modified[4 if direction == 'DATA' and len(raw) > 8 else -1] ^= 0x20
                sock.sendto(bytes(modified), target)
                log.write('CORRUPT', direction=direction, seq=seq)
            elif action == 'delay':
                order += 1
                ms = int(rule.get('delay_ms', 300))
                heapq.heappush(delayed, (time.monotonic() + ms / 1000.0, order, raw, target))
                log.write('DELAY', direction=direction, seq=seq, ms=ms)
            elif action == 'duplicate':
                sock.sendto(raw, target)
                sock.sendto(raw, target)
                log.write('DUPLICATE', direction=direction, seq=seq)
            elif action == 'wrong_ack' and direction == 'ACK':
                sock.sendto(build_packet('A', 1 - seq), target)
                log.write('WRONG_ACK', direction=direction, seq=seq, wrong_seq=1-seq)
            else:
                sock.sendto(raw, target)
                log.write('UNKNOWN_RULE', action=action)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--port', type=int, required=True)
    p.add_argument('--receiver-port', type=int, required=True)
    p.add_argument('--scenario', required=True)
    p.add_argument('--log', required=True)
    p.add_argument('--ready', default='')
    main(p.parse_args())
