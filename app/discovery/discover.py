import ipaddress
import socket
import struct
import time
import select
from typing import Dict, Any



class Discovery:
    def __init__(self):
        self.PORT = 10001
        self.PROBES = [
            b"\x01\x00\x00\x00",
            b"\x02\x08\x00\x00",
        ]

    def _mac_fmt(self, b: bytes) -> str:
        return ":".join(f"{x:02x}" for x in b)

    def _parse_ubnt_tlv(self, data: bytes) -> Dict[str, Any] | None:
        if len(data) < 4:
            return None
        total_len = struct.unpack(">H", data[2:4])[0]
        if len(data) != total_len + 4:
            return None

        info: Dict[str, Any] = {}
        payload = data[4:]
        pos = 0
        while pos + 3 <= len(payload):
            t = payload[pos]
            l = struct.unpack(">H", payload[pos + 1:pos + 3])[0]
            pos += 3
            if pos + l > len(payload):
                break
            v = payload[pos:pos + l]
            pos += l

            if t == 0x01 and l >= 6:
                info["mac"] = self._mac_fmt(v[:6])
            elif t == 0x0B:
                info["hostname"] = v.decode(errors="ignore")
            elif t in (0x14, 0x15, 0x0C):
                info["model"] = v.decode(errors="ignore")
            elif t == 0x03:
                info["firmware"] = v.decode(errors="ignore")
            elif t == 0x16:
                info["version"] = v.decode(errors="ignore")

        return info if "mac" in info else None

    def _send(self, sock: socket.socket, target_ip: str, port: int):
        for p in self.PROBES:
            try:
                sock.sendto(p, (target_ip, port))
            except OSError:
                pass

    def _recv_loop(self, sock: socket.socket, timeout_s: float) -> Dict[str, Dict[str, Any]]:
        found: Dict[str, Dict[str, Any]] = {}
        end = time.time() + timeout_s
        while time.time() < end:
            r, _, _ = select.select([sock], [], [], max(0.0, end - time.time()))
            if not r:
                break
            data, (src_ip, _) = sock.recvfrom(4096)
            info = self._parse_ubnt_tlv(data)
            if not info:
                continue
            cur = found.get(src_ip, {})
            cur.update({k: v for k, v in info.items() if v})
            found[src_ip] = cur
        return found

    def _discover(self, timeout_s: float = 1, port: int = 10001, fallback_unicast: bool = True) -> Dict[
        str, Dict[str, Any]]:
        net = ipaddress.ip_network("192.168.1.0/24", strict=False)
        directed_bcast = str(net.broadcast_address)

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("", 0))

        # 1) جرّب broadcastين (الأسرع)
        self._send(sock, "255.255.255.255", port)
        self._send(sock, directed_bcast, port)

        found = self._recv_loop(sock, timeout_s)

        # 2) fallback اختياري: unicast سريع (إذا الشبكة تمنع broadcast)
        if fallback_unicast and not found:
            for host in net.hosts():
                self._send(sock, str(host), port)
            found = self._recv_loop(sock, timeout_s)

        sock.close()
        return found


    def discover(self):
        devs = self._discover()
        devices = []
        for ip, d in sorted(devs.items(), key=lambda x: tuple(map(int, x[0].split(".")))):
            devices.append(
                {
                    "ip": f"{ip} ",
                    "name": f"{(d.get('hostname', ''))} ",
                    "model": f"{(d.get('model', ''))} ",
                    "mac": f"{(d.get('mac', ''))} ",
                    "firmware": f"{(d.get('firmware', ''))}",
                    "port": 22,
                    "username": "admin",
                    "password": "password",
                }

            )
        return devices
