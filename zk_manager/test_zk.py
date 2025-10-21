from zk import ZK
from zk.exception import ZKError

IP = "192.168.8.102"
PORTS = [4370]            # لو ظنّيت منفذ مختلف أضفه هنا
COMM_KEYS = [0, 1234]     # غيّر/أضف أي مفاتيح محتملة لديك
FORCE_UDP_OPTIONS = [False, True]
TIMEOUTS = [6, 10, 15]    # جرّب زيادات بسيطة

def try_connect(ip, port, key, udp, tout):
    print(f"--> Trying ip={ip} port={port} key={key} udp={udp} timeout={tout}")
    zk = ZK(ip, port=port, timeout=tout, password=key, force_udp=udp, ommit_ping=True)
    conn = zk.connect()
    conn.disable_device()
    logs = conn.get_attendance() or []
    print(f"    ✓ Connected. logs={len(logs)}")
    conn.enable_device()
    conn.disconnect()
    return True

ok = False
for p in PORTS:
    for k in COMM_KEYS:
        for udp in FORCE_UDP_OPTIONS:
            for t in TIMEOUTS:
                try:
                    if try_connect(IP, p, k, udp, t):
                        ok = True
                        raise SystemExit(0)
                except ZKError as e:
                    print(f"    ZKError: {e}")
                except Exception as e:
                    print(f"    OtherError: {e}")

if not ok:
    print("✗ All attempts failed. Likely Comm Key mismatch, wrong protocol, or device busy.")
