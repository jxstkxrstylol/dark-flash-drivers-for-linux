# darkFlash EZ68 Linux Studio & CLI Driver
![darkFlash EZ68 Studio](preview.png)
Open-source native Linux GUI and CLI configurator for the **darkFlash EZ68** and Compatible with AFGVK 68-Key Magnetic Keyboard (`VID: 2e3c`, `PID: 5745` / `OHID 6812-EZ68`).

Built by reverse-engineering the proprietary Windows HID protocol (`OpenAgreementHID`), this tool communicates directly with the keyboard's microcontroller over `/dev/hidraw*`—saving all settings permanently to onboard flash memory with **zero Wine, VMs, or Windows software required**.

---

## Features

- **Visual 68-Key Configurator (`ez68_gui.py`):** Click individual keys (or select `All`, `WASD`, `Arrows`) to customize actuation and Rapid Trigger per key.
- **Rapid Trigger & Custom Actuation:** Tune initial actuation point (`0.01mm` – `2.00mm`) and dynamic Rapid Trigger press/release sensitivity (`0.01mm` – `2.00mm`).
- **One-Click Gaming Presets:** Built-in presets for **Counter Blox / FPS** (`0.20mm` actuation / `0.02mm` RT) and **Split Arrows** (`0.01mm` on arrow keys, `0.05mm` on typing keys).
- **Per-Key & Global RGB Control:** Pick any custom RGB color, switch between static and animated effect modes (`0`–`23`), or turn all LEDs completely off.
- **USB Polling Rate Switcher:** Switch hardware polling rates (`1000Hz`, `500Hz`, `250Hz`, `125Hz`).
- **Save & Load Profiles:** Save unlimited custom JSON key profiles locally and switch between games or typing setups in one click.
- **Live USB Status Indicator:** Automatically detects `/dev/hidraw*` connection status in real time.

---

## One-Command Setup & Launch (Linux / Ubuntu / Linux Mint)

Paste this single block into your terminal to clone the repo, install Tkinter, configure passwordless USB `udev` permissions, add **darkFlash EZ68 Studio** to your application menu, and launch the app:

```bash
git clone [https://github.com/jxstkxrstylol/dark-flash-drivers-for-linux.git](https://github.com/jxstkxrstylol/dark-flash-drivers-for-linux.git) ~/Downloads/ez68 && \
sudo apt update && sudo apt install -y python3-tk && \
echo 'SUBSYSTEM=="hidraw", ATTRS{idVendor}=="2e3c", ATTRS{idProduct}=="5745", MODE="0666"' | sudo tee /etc/udev/rules.d/99-ez68.rules && \
sudo udevadm control --reload-rules && sudo udevadm trigger && \
mkdir -p ~/.local/share/applications && \
cat << EOF > ~/.local/share/applications/ez68.desktop
[Desktop Entry]
Name=darkFlash EZ68 Studio
Comment=Configure Rapid Trigger, RGB, and Polling Rate on darkFlash EZ68
Exec=python3 $HOME/Downloads/ez68/ez68_gui.py
Icon=input-keyboard
Terminal=false
Type=Application
Categories=Settings;HardwareSettings;
EOF
update-desktop-database ~/.local/share/applications 2>/dev/null || true && \
python3 ~/Downloads/ez68/ez68_gui.py
```

*(Unplug and replug your keyboard once if `/dev/hidraw*` permissions do not update immediately. Afterward, you can reopen the app anytime from your Start Menu by searching **EZ68** or running `python3 ~/Downloads/ez68/ez68_gui.py`.)*

---

## CLI Usage (`ez68.py`)

You can also configure your keyboard directly from the terminal:

```bash
# Apply Split Profile (0.01mm arrows, 0.05mm other keys)
python3 ~/Downloads/ez68/ez68.py split

# Set Global Actuation & Rapid Trigger (Actuation_mm RT_Press_mm RT_Release_mm)
python3 ~/Downloads/ez68/ez68.py rt 0.20 0.02 0.02

# Disable Rapid Trigger for standard typing (1.50mm actuation, mode 0)
python3 ~/Downloads/ez68/ez68.py rt 1.50 0.10 0.10 0

# Set Custom RGB Color & Effect Mode (R G B Mode)
python3 ~/Downloads/ez68/ez68.py color 110 65 30 1

# Turn All LEDs Completely OFF
python3 ~/Downloads/ez68/ez68.py off
```

---

## How It Works Under the Hood

The darkFlash EZ68 (`2e3c:5745`) exposes a vendor-specific 64-byte USB HID interface (`Usage Page 0xFF00`) alongside its standard keyboard interface. Each command packet follows a 64-byte framed layout with a position-weighted checksum:

```text
Byte 0:      0x00 (HID Report ID)
Byte 1:      0xAA (Packet Header)
Byte 2:      Payload Length (N)
Byte 3:      Command Opcode
Byte 4:      Checksum = ((0xAA + 1) + (N + 2) + (Cmd + 3) + sum(Data[i] + i + 4)) & 0xFF
Bytes 5..63: Payload Data (zero-padded to 64 bytes total)
```

### Supported HID Opcodes

| Opcode | Function | Description |
| :--- | :--- | :--- |
| `0xA3` | `SetKeyST` | Toggles per-key Rapid Trigger mode (`1` = Active, `0` = Off) |
| `0x9C` | `SetSingleGlobalTrigger` | Sets per-key actuation travel (`0.01mm` increments) |
| `0x9E` | `SetRtFunction` | Sets per-key Rapid Trigger press & release sensitivity (`0.01mm` increments) |
| `0x96` / `0x97` | `SetLedEffect` / `SetKeyLed` | Configures RGB effect mode, 8-color palette, and per-key LED colors |
| `0x80` | `SetOrder` | Switches USB polling rate (`[0x11, rate]`), enables low-latency mode (`[0x10, 0x01]`), and commits settings to flash (`[0x02]`) |

---

## License & Disclaimer

Released under the [MIT License](LICENSE). This is an independent, community-developed open-source driver and is not affiliated with darkFlash. Use at your own discretion.
