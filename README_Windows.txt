Kurose Chapter 3 — Reliable Data Transfer over UDP (Windows 10/11)

Required: Python 3.10+; Wireshark + Npcap for Part A.
All Python code uses Python standard library, and all traffic stays on 127.0.0.1.

1) Extract this ZIP to a regular local folder such as C:\\NetworkLab\\Ch3
2) Open PowerShell inside that folder.
3) Check: py -3 --version
4) Wireshark (optional while debugging): choose 'Adapter for loopback traffic capture'
   and display filter: tcp.port == 39011 || udp.port == 39012
5) Observe: py -3 observe_transport.py
6) Run baseline: py -3 run_tests.py --scenarios public_scenarios.json --out results_before
7) Edit ONLY sender.py and receiver.py; keep common.py / eventlog.py / fault_proxy.py /
   run_tests.py / public_scenarios.json unchanged.
8) Re-run: py -3 run_tests.py --scenarios public_scenarios.json --out results_after
9) Submit the requested code, logs, capture, report, and AI verification record.

Most failures are intentional. Public tests: T0-T5. Hidden tests are not included.
Important: CRC32 is a lab checksum, not the actual TCP or UDP checksum.
Do not claim that simulated fault injection shows real Internet packet loss.
