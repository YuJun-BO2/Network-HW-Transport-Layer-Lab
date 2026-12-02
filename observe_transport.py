"""Simple one-command TCP vs UDP loopback exercise; no dependencies."""
import argparse
import socket
import threading
import time


def demo_tcp(port):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('127.0.0.1',port))
    server.listen(1)
    def server_task():
        conn,_=server.accept()
        with conn:
            chunks=[]
            while len(b''.join(chunks)) < len(b'TCP-HELLO-AGAIN'):
                chunk=conn.recv(4096)
                if not chunk:
                    break
                chunks.append(chunk)
            conn.sendall(b'ACK:'+b''.join(chunks))
        server.close()
    t=threading.Thread(target=server_task)
    t.start()
    with socket.create_connection(('127.0.0.1',port),timeout=3) as s:
        s.sendall(b'TCP-HELLO')
        s.sendall(b'-AGAIN')
        print('TCP response:',s.recv(4096))
    t.join()


def demo_udp(port):
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server.bind(('127.0.0.1',port))
    def server_task():
        message,address=server.recvfrom(4096)
        server.sendto(b'ACK:'+message,address)
        server.close()
    t=threading.Thread(target=server_task)
    t.start()
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.settimeout(3)
        s.sendto(b'UDP-HELLO',('127.0.0.1',port))
        print('UDP response:',s.recvfrom(4096)[0])
    t.join()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--tcp-port',type=int,default=39011)
    p.add_argument('--udp-port',type=int,default=39012)
    args=p.parse_args()
    print(f'Start loopback capture in Wireshark now (TCP port {args.tcp_port}, UDP port {args.udp_port}).')
    print('Waiting 3 seconds...')
    time.sleep(3)
    demo_tcp(args.tcp_port)
    demo_udp(args.udp_port)
