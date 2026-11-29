import os, sys, glob, time, select

ARROWS = {56, 65, 66, 67}
ALL_KEYS = list(range(68))

def find_ez68_hidraw():
    matches = []
    for path in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        uevent = os.path.join(path, "device", "uevent")
        if os.path.exists(uevent):
            with open(uevent) as f:
                if "00002E3C:00005745" in f.read().upper():
                    matches.append("/dev/" + os.path.basename(path))
    if not matches:
        raise RuntimeError("EZ68 keyboard (2e3c:5745) not found!")
    return matches[-1]

def send_cmd(fd, cmd, data, wait=0.15):
    n = len(data)
    csum = ((0xAA + 1) + (n + 2) + (cmd + 3)) & 0xFF
    for i, b in enumerate(data):
        csum = (csum + b + i + 4) & 0xFF
    pkt = bytes([0x00, 0xAA, n, cmd, csum] + data + [0x00] * (60 - n))
    os.write(fd, pkt)
    r, _, _ = select.select([fd], [], [], wait)
    return list(os.read(fd, 64)) if r else None

def set_rgb(fd, r, g, b, mode=1):
    for i in range(0, len(ALL_KEYS), 11):
        payload = []
        for k in ALL_KEYS[i:i+11]:
            payload += [k, 0x00, r, g, b]
        send_cmd(fd, 0x97, payload, wait=0.05)
        time.sleep(0.01)

    resp = send_cmd(fd, 0x16, [0x00])
    if resp and len(resp) >= 47:
        header4 = resp[4:8]
        palette = [0x01, r, g, b] * 8
        tail = [mode & 0xFF, 15, 3, 1, 0, 0, 2]
        send_cmd(fd, 0x96, [0x00] + palette + [mode & 0xFF, 15, 3, 1, 0, 0x03], wait=0.15)

def apply_key_rt(fd, keys, act_mm, rtp_mm, rtr_mm, rt_mode=1):
    act_val = max(1, min(255, int(round(act_mm * 100))))
    rtp_val = max(1, min(255, int(round(rtp_mm * 100))))
    rtr_val = max(1, min(255, int(round(rtr_mm * 100))))

    for i in range(0, len(keys), 18):
        payload = []
        for k in keys[i:i+18]:
            payload += [k & 0xFF, (k >> 8) & 0xFF, rt_mode & 0xFF]
        send_cmd(fd, 0xA3, payload, wait=0.05)
        time.sleep(0.01)

    for i in range(0, len(keys), 28):
        payload = []
        for k in keys[i:i+28]:
            payload += [k, act_val]
        send_cmd(fd, 0x9C, payload, wait=0.05)
        time.sleep(0.01)

    for i in range(0, len(keys), 14):
        payload = []
        for k in keys[i:i+14]:
            payload += [k, 0x00, rtp_val, rtr_val]
        send_cmd(fd, 0x9E, payload, wait=0.05)
        time.sleep(0.01)


def set_snaptap(fd, enable=True, include_ws=False):
    pairs = [(33, 35)]
    if include_ws:
        pairs.append((18, 34))
    for k1, k2 in pairs:
        if enable:
            send_cmd(fd, 0x90, [k1, 0x00, 0x07, k2, 0x00], wait=0.05)
            time.sleep(0.01)
            send_cmd(fd, 0x90, [k2, 0x00, 0x07, k1, 0x00], wait=0.05)
            time.sleep(0.01)
            send_cmd(fd, 0xA3, [k1, 0x00, 0x05], wait=0.05)
            time.sleep(0.01)
            send_cmd(fd, 0xA3, [k2, 0x00, 0x05], wait=0.05)
            time.sleep(0.01)
        else:
            send_cmd(fd, 0x90, [k1, 0x00, 0x00, 0x04 if k1 == 33 else 0x1A, 0x00], wait=0.05)
            time.sleep(0.01)
            send_cmd(fd, 0x90, [k2, 0x00, 0x00, 0x07 if k2 == 35 else 0x16, 0x00], wait=0.05)
            time.sleep(0.01)
            send_cmd(fd, 0xA3, [k1, 0x00, 0x01], wait=0.05)
            time.sleep(0.01)
            send_cmd(fd, 0xA3, [k2, 0x00, 0x01], wait=0.05)
            time.sleep(0.01)

def save_flash(fd):
    send_cmd(fd, 0x80, [0x10, 0x01], wait=0.05)
    time.sleep(0.05)
    send_cmd(fd, 0x80, [0x02], wait=0.5)
    print("Applied & saved to flash!")

if __name__ == "__main__":
    dev_path = find_ez68_hidraw()
    _, action, *args = sys.argv
    fd = os.open(dev_path, os.O_RDWR | os.O_NONBLOCK)

    if action == "split":
        other_keys = [k for k in ALL_KEYS if k not in ARROWS]
        apply_key_rt(fd, other_keys, 0.05, 0.05, 0.05, rt_mode=1)
        apply_key_rt(fd, sorted(ARROWS), 0.01, 0.01, 0.01, rt_mode=1)
        save_flash(fd)
    elif action == "off":
        set_rgb(fd, 0, 0, 0, mode=0)
        save_flash(fd)
    elif action == "color":
        r, g, b, *rest = map(int, args)
        mode = rest.pop(0) if rest else 1
        set_rgb(fd, r, g, b, mode=mode)
        save_flash(fd)
    elif action == "snaptap":
        set_snaptap(fd, enable=(args.pop(0).lower() == "on"))
        save_flash(fd)
    elif action == "rt":
        act, rtp, rtr, *rest = map(float, args)
        rt_mode = int(rest.pop(0)) if rest else 1
        apply_key_rt(fd, ALL_KEYS, act, rtp, rtr, rt_mode=rt_mode)
        save_flash(fd)

    os.close(fd)
