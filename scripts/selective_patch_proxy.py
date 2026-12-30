"""Local HTTP CONNECT proxy: block GGG patch CDN, forward everything else."""
from __future__ import annotations

import select
import socket
import threading

LISTEN = ("127.0.0.1", 8877)
BLOCK_HOSTS = {
    "patch-poe2.poecdn.com",
    "patch.pathofexile2.com",
}


def host_blocked(host: str) -> bool:
    h = host.split(":")[0].strip().lower().rstrip(".")
    return h in BLOCK_HOSTS or h.endswith(".poecdn.com")


def pipe(a: socket.socket, b: socket.socket) -> None:
    sockets = [a, b]
    try:
        while True:
            readable, _, err = select.select(sockets, [], sockets, 60)
            if err or not readable:
                break
            for src in readable:
                dst = b if src is a else a
                data = src.recv(65536)
                if not data:
                    return
                dst.sendall(data)
    except OSError:
        return
    finally:
        try:
            a.close()
        except OSError:
            pass
        try:
            b.close()
        except OSError:
            pass


def handle(client: socket.socket) -> None:
    client.settimeout(30)
    try:
        buf = b""
        while b"\r\n\r\n" not in buf and len(buf) < 65536:
            chunk = client.recv(4096)
            if not chunk:
                return
            buf += chunk
        first = buf.split(b"\r\n", 1)[0].decode("latin1", "replace")
        parts = first.split()
        if len(parts) < 2:
            return
        method, target = parts[0].upper(), parts[1]
        if method == "CONNECT":
            hostport = target
            host = hostport.split(":")[0]
            port = int(hostport.split(":")[1]) if ":" in hostport else 443
            if host_blocked(host):
                client.sendall(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n")
                return
            remote = socket.create_connection((host, port), timeout=20)
            client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            pipe(client, remote)
            return
        # plain HTTP
        if target.startswith("http://"):
            rest = target[7:]
            hostport, _, path = rest.partition("/")
            path = "/" + path
            host = hostport.split(":")[0]
            port = int(hostport.split(":")[1]) if ":" in hostport else 80
        else:
            client.sendall(b"HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\n")
            return
        if host_blocked(host):
            client.sendall(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n")
            return
        remote = socket.create_connection((host, port), timeout=20)
        remote.sendall(buf)
        pipe(client, remote)
    except OSError:
        try:
            client.close()
        except OSError:
            pass


def main() -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(LISTEN)
    srv.listen(50)
    print(f"proxy listening on {LISTEN[0]}:{LISTEN[1]}", flush=True)
    while True:
        client, _ = srv.accept()
        threading.Thread(target=handle, args=(client,), daemon=True).start()


if __name__ == "__main__":
    main()
