"""Cross-platform deterministic UDP test harness. Fixed support file.
Usage: py -3 run_tests.py --scenarios public_scenarios.json --out results
Tests only sender.py and receiver.py; no need to start servers manually.
"""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

DEFAULT_MESSAGES = ['M0-hello', 'M1-網路測試', 'M2-finish']
BASE_DIR = Path(__file__).resolve().parent

def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]

def read_events(path):
    result = []
    if not path.exists():
        return result
    for line in path.read_text(encoding='utf-8').splitlines():
        try:
            result.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return result

def wait_ready(path, process, seconds=3):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if path.exists():
            return True
        if process.poll() is not None:
            return False
        time.sleep(0.02)
    return False

def terminate(proc):
    if proc is None:
        return
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=1.0)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2.0)

def run_case(case, output, sender_script, receiver_script):
    output.mkdir(parents=True, exist_ok=True)
    scenario_file = output / 'scenario.json'
    scenario_file.write_text(json.dumps({'rules':case.get('rules',[])}, ensure_ascii=False, indent=2), encoding='utf-8')
    messages = case.get('messages', DEFAULT_MESSAGES)
    (output / 'messages.json').write_text(json.dumps(messages, ensure_ascii=False, indent=2), encoding='utf-8')
    proxy_port, receiver_port = free_port(), free_port()
    while proxy_port == receiver_port:
        receiver_port = free_port()
    receiver_ready, proxy_ready = output / 'receiver.ready', output / 'proxy.ready'
    for ready in (receiver_ready, proxy_ready):
        ready.unlink(missing_ok=True)
    receiver_log, proxy_log, sender_log = (output / (name+'.jsonl') for name in ('receiver','proxy','sender'))
    r_out = (output / 'receiver_console.txt').open('w', encoding='utf-8')
    p_out = (output / 'proxy_console.txt').open('w', encoding='utf-8')
    s_out = (output / 'sender_console.txt').open('w', encoding='utf-8')
    receiver = proxy = None
    sender_return = -99
    problems = []
    try:
        receiver = subprocess.Popen([sys.executable, str(receiver_script), '--port', str(receiver_port),
            '--log', str(receiver_log), '--ready', str(receiver_ready)], cwd=str(BASE_DIR),
            stdout=r_out, stderr=subprocess.STDOUT)
        if not wait_ready(receiver_ready, receiver):
            problems.append('receiver startup failed')
            return False, problems
        proxy = subprocess.Popen([sys.executable, str(BASE_DIR/'fault_proxy.py'), '--port', str(proxy_port),
            '--receiver-port', str(receiver_port), '--scenario', str(scenario_file),
            '--log', str(proxy_log), '--ready', str(proxy_ready)], cwd=str(BASE_DIR),
            stdout=p_out, stderr=subprocess.STDOUT)
        if not wait_ready(proxy_ready, proxy):
            problems.append('proxy startup failed')
            return False, problems
        try:
            completed = subprocess.run([sys.executable, str(sender_script), '--host', '127.0.0.1',
                '--port', str(proxy_port), '--messages', str(output/'messages.json'),
                '--rto', '.2', '--max-attempts', '6', '--log', str(sender_log)],
                cwd=str(BASE_DIR), stdout=s_out, stderr=subprocess.STDOUT, timeout=7.0)
            sender_return = completed.returncode
        except subprocess.TimeoutExpired:
            problems.append('sender timed out (7 sec)')
        time.sleep(.45)  # allow pending ACK/delayed datagrams; not counted as delivery
    finally:
        terminate(proxy)
        terminate(receiver)
        r_out.close()
        p_out.close()
        s_out.close()
    s_events = read_events(sender_log)
    r_events = read_events(receiver_log)
    delivered = [e.get('message') for e in r_events if e.get('event') == 'DELIVER']
    send_events = [e for e in s_events if e.get('event') == 'SEND']
    retries = sum(1 for e in send_events if e.get('attempt', 1) > 1)
    if sender_return != 0 or not any(e.get('event') == 'COMPLETE' and e.get('count') == len(messages) for e in s_events):
        problems.append('sender did not complete')
    if delivered != messages:
        problems.append(f'delivery mismatch: expected {messages!r}, got {delivered!r}')
    if retries < case.get('min_retransmissions', 0):
        problems.append(f'too few retransmissions: {retries}')
    result = {'id':case['id'], 'pass':not problems, 'sender_exit':sender_return,
              'delivered':delivered, 'retry_count':retries, 'problems':problems}
    (output/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return not problems, problems

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--scenarios',default='public_scenarios.json')
    p.add_argument('--out',default='results')
    p.add_argument('--sender',default='sender.py')
    p.add_argument('--receiver',default='receiver.py')
    p.add_argument('--cases',default='',help='Comma-separated case IDs, or all')
    args=p.parse_args()
    fixture=json.loads(Path(args.scenarios).read_text(encoding='utf-8'))
    output=Path(args.out).resolve()
    sender = (BASE_DIR / args.sender).resolve() if not Path(args.sender).is_absolute() else Path(args.sender)
    receiver = (BASE_DIR / args.receiver).resolve() if not Path(args.receiver).is_absolute() else Path(args.receiver)
    picked=set(args.cases.split(',')) if args.cases else None
    cases=[c for c in fixture['cases'] if picked is None or c['id'] in picked]
    successes=0
    for c in cases:
        caseout=output/c['id']
        try:
            good, problems=run_case(c,caseout,sender,receiver)
        except Exception as exc:
            good,problems=False,[str(exc)]
        print(f"{c['id']}: {'PASS' if good else 'FAIL'} — {c['description']}")
        if problems:
            for e in problems:
                print('   ',e)
        successes+=bool(good)
    print(f'FINAL {successes}/{len(cases)} PASS; details: {output}')
    return 0 if successes==len(cases) else 1

if __name__=='__main__':
    raise SystemExit(main())
