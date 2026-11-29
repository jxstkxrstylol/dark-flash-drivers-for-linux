import os, sys, json, time, tkinter as tk
from tkinter import colorchooser, messagebox, simpledialog

BASE_DIR = os.path.expanduser("~/Downloads/ez68")
PROF_DIR = os.path.join(BASE_DIR, "profiles")
os.makedirs(PROF_DIR, exist_ok=True)
sys.path.insert(0, BASE_DIR)
import ez68

ROWS = [
    [("Esc",0,1),("1",1,1),("2",2,1),("3",3,1),("4",4,1),("5",5,1),("6",6,1),("7",7,1),("8",8,1),("9",9,1),("0",10,1),("-",11,1),("=",12,1),("Bksp",13,2),("Del",76,1)],
    [("Tab",16,1.5),("Q",17,1),("W",18,1),("E",19,1),("R",20,1),("T",21,1),("Y",22,1),("U",23,1),("I",24,1),("O",25,1),("P",26,1),("[",27,1),("]",28,1),("\\",29,1.5),("PgUp",75,1)],
    [("Caps",32,1.75),("A",33,1),("S",34,1),("D",35,1),("F",36,1),("G",37,1),("H",38,1),("J",39,1),("K",40,1),("L",41,1),(";",42,1),("'",43,1),("Enter",44,2.25),("PgDn",57,1)],
    [("LShift",48,2.25),("Z",49,1),("X",50,1),("C",51,1),("V",52,1),("B",53,1),("N",54,1),("M",55,1),(",",58,1),(".",59,1),("/",60,1),("RShift",61,1.75),("Up",56,1),("End",62,1)],
    [("LCtrl",64,1.25),("Win",65,1.25),("LAlt",66,1.25),("Space",68,6.25),("RAlt",70,1),("Fn",71,1),("RCtrl",72,1),("Left",77,1),("Down",78,1),("Right",79,1)],
]
ALL_SLOTS = [slot for row in ROWS for _, slot, _ in row]
ARROW_SLOTS, WASD_SLOTS = {56, 77, 78, 79}, {18, 33, 34, 35}
class EZ68App:
    def __init__(self, root):
        self.root = root
        self.root.title("darkFlash EZ68 Studio")
        self.root.geometry("940x670")
        self.root.configure(bg="#121215")
        self.root.resizable(False, False)
        self.selected = set(ALL_SLOTS)
        self.key_btns = {}
        self.key_cfg = {s: {"act": 0.20, "rtp": 0.02, "rtr": 0.02, "rt": 1, "rgb": "#6e411e"} for s in ALL_SLOTS}
        self.build_ui()
        self.refresh_selection_ui()
        self.poll_connection()

    def build_ui(self):
        bg, card, fg = "#121215", "#1e1e24", "#f4f4f5"
        top = tk.Frame(self.root, bg=bg)
        top.pack(fill="x", padx=18, pady=(12, 6))
        tk.Label(top, text="darkFlash EZ68 Studio", font=("Sans", 15, "bold"), bg=bg, fg=fg).pack(side="left")
        self.conn_lbl = tk.Label(top, text="● Checking USB...", font=("Sans", 10, "bold"), bg=bg, fg="#facc15")
        self.conn_lbl.pack(side="right")

        pbar = tk.Frame(self.root, bg=card, padx=10, pady=8)
        pbar.pack(fill="x", padx=18, pady=4)
        tk.Label(pbar, text="Profiles:", bg=card, fg="#a1a1aa", font=("Sans", 9, "bold")).pack(side="left")
        self.prof_var = tk.StringVar(value="Counter Blox")
        self.prof_menu = tk.OptionMenu(pbar, self.prof_var, *self.list_profiles())
        self.prof_menu.config(bg="#27272a", fg=fg, highlightthickness=0, width=16)
        self.prof_menu.pack(side="left", padx=6)
        tk.Button(pbar, text="Load & Apply", bg="#2563eb", fg="white", font=("Sans", 9, "bold"), command=self.load_profile).pack(side="left", padx=3)
        tk.Button(pbar, text="Save As...", bg="#3f3f46", fg="white", font=("Sans", 9, "bold"), command=self.save_profile).pack(side="left", padx=3)
        tk.Button(pbar, text="Split Arrows (0.01)", bg="#4f46e5", fg="white", font=("Sans", 9, "bold"), command=self.preset_split).pack(side="right", padx=3)
        tk.Button(pbar, text="Counter Blox", bg="#16a34a", fg="white", font=("Sans", 9, "bold"), command=self.preset_cb).pack(side="right", padx=3)

        kb = tk.LabelFrame(self.root, text=" Visual 68-Key Layout ", bg=card, fg="#a1a1aa", padx=10, pady=10)
        kb.pack(fill="x", padx=18, pady=6)
        sbar = tk.Frame(kb, bg=card)
        sbar.pack(fill="x", pady=(0, 8))
        for txt, fn in [("All (68)", lambda: self.set_sel(ALL_SLOTS)), ("WASD", lambda: self.set_sel(WASD_SLOTS)), ("Arrows", lambda: self.set_sel(ARROW_SLOTS)), ("Clear", lambda: self.set_sel([]))]:
            tk.Button(sbar, text=txt, bg="#27272a", fg=fg, font=("Sans", 8, "bold"), command=fn).pack(side="left", padx=4)
        self.sel_lbl = tk.Label(sbar, text="68 selected", bg=card, fg="#38bdf8", font=("Sans", 9, "bold"))
        self.sel_lbl.pack(side="right", padx=4)

        for row in ROWS:
            rf = tk.Frame(kb, bg=card)
            rf.pack(pady=2)
            for label, slot, u in row:
                btn = tk.Button(rf, text=label, width=max(3, int(round(u * 4.0))), height=2, font=("Sans", 8, "bold"), bg="#27272a", fg=fg, command=lambda s=slot: self.toggle_key(s))
                btn.pack(side="left", padx=2)
                self.key_btns[slot] = btn

        bot = tk.Frame(self.root, bg=bg)
        bot.pack(fill="both", expand=True, padx=18, pady=6)
        rtc = tk.LabelFrame(bot, text=" Actuation & Rapid Trigger ", bg=card, fg="#a1a1aa", padx=12, pady=8)
        rtc.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.act_var, self.rtp_var, self.rtr_var, self.rt_en = tk.DoubleVar(value=0.20), tk.DoubleVar(value=0.02), tk.DoubleVar(value=0.02), tk.IntVar(value=1)
        for lbl, var in [("Actuation (mm):", self.act_var), ("RT Press (mm):", self.rtp_var), ("RT Release (mm):", self.rtr_var)]:
            r = tk.Frame(rtc, bg=card); r.pack(fill="x", pady=2)
            tk.Label(r, text=lbl, width=15, anchor="w", bg=card, fg=fg, font=("Sans", 9)).pack(side="left")
            tk.Scale(r, from_=0.01, to=2.00, resolution=0.01, orient="horizontal", variable=var, bg=card, fg=fg, highlightthickness=0, length=210).pack(side="right")
        rtr = tk.Frame(rtc, bg=card); rtr.pack(fill="x", pady=(6, 0))
        tk.Checkbutton(rtr, text="RT Active", variable=self.rt_en, bg=card, fg=fg, selectcolor="#27272a").pack(side="left")
        tk.Button(rtr, text="Apply to Selected", bg="#16a34a", fg="white", font=("Sans", 9, "bold"), command=self.apply_selected_rt).pack(side="right")

        rgbc = tk.LabelFrame(bot, text=" RGB Lighting ", bg=card, fg="#a1a1aa", padx=12, pady=8)
        rgbc.pack(side="right", fill="both", expand=True, padx=(8, 0))
        mr = tk.Frame(rgbc, bg=card); mr.pack(fill="x", pady=4)
        tk.Label(mr, text="Mode (1=Static, 8-23=Anim):", bg=card, fg=fg, font=("Sans", 9)).pack(side="left")
        self.mode_var = tk.IntVar(value=1)
        tk.Spinbox(mr, from_=0, to=23, textvariable=self.mode_var, width=5).pack(side="right")
        tk.Button(rgbc, text="Paint Selected Keys", bg="#6e411e", fg="white", font=("Sans", 9, "bold"), command=self.paint_selected_rgb).pack(fill="x", pady=4)
        tk.Button(rgbc, text="Turn All LEDs OFF", bg="#dc2626", fg="white", font=("Sans", 9, "bold"), command=self.leds_off).pack(fill="x", pady=4)

        pr_row = tk.Frame(rgbc, bg=card); pr_row.pack(fill="x", pady=(6, 2))
        tk.Label(pr_row, text="USB Polling Rate:", bg=card, fg=fg, font=("Sans", 9)).pack(side="left")
        self.rate_var = tk.StringVar(value="1000Hz")
        rmenu = tk.OptionMenu(pr_row, self.rate_var, "1000Hz", "500Hz", "250Hz", "125Hz")
        rmenu.config(bg="#27272a", fg=fg, highlightthickness=0, width=7)
        rmenu.pack(side="left", padx=6)
        tk.Button(pr_row, text="Set Rate", bg="#2563eb", fg="white", font=("Sans", 8, "bold"), command=self.set_polling_rate).pack(side="right")

        self.status_var = tk.StringVar(value="Ready")
        tk.Label(self.root, textvariable=self.status_var, bg=bg, fg="#4ade80", font=("Sans", 9)).pack(pady=(0, 8))
    def poll_connection(self):
        try:
            dev = ez68.find_ez68_hidraw()
            self.conn_lbl.config(text=f"● Connected ({os.path.basename(dev)} • 1000Hz)", fg="#4ade80")
        except Exception:
            self.conn_lbl.config(text="● Disconnected", fg="#f87171")
        self.root.after(2000, self.poll_connection)

    def toggle_key(self, s):
        self.selected.remove(s) if s in self.selected else self.selected.add(s)
        self.refresh_selection_ui()

    def set_sel(self, slots):
        self.selected = set(slots)
        self.refresh_selection_ui()

    def refresh_selection_ui(self):
        self.sel_lbl.config(text=f"{len(self.selected)} selected")
        for s, btn in self.key_btns.items():
            btn.config(bg="#2563eb" if s in self.selected else "#27272a", fg="white" if s in self.selected else "#d4d4d8")

    def open_fd(self):
        path = ez68.find_ez68_hidraw()
        try:
            return os.open(path, os.O_RDWR | os.O_NONBLOCK)
        except PermissionError:
            os.system(f"sudo chmod 666 {path}")
            return os.open(path, os.O_RDWR | os.O_NONBLOCK)

    def apply_selected_rt(self):
        if not self.selected: return
        act, rtp, rtr, mode = round(self.act_var.get(), 2), round(self.rtp_var.get(), 2), round(self.rtr_var.get(), 2), self.rt_en.get()
        fd = self.open_fd()
        ez68.apply_key_rt(fd, sorted(self.selected), act, rtp, rtr, rt_mode=mode)
        ez68.save_flash(fd); os.close(fd)
        for s in self.selected: self.key_cfg[s].update({"act": act, "rtp": rtp, "rtr": rtr, "rt": mode})
        self.status_var.set(f"Saved RT ({act}/{rtp}mm) to {len(self.selected)} keys!")

    def paint_selected_rgb(self):
        if not self.selected: return
        rgb, hx = colorchooser.askcolor(title="Pick RGB Color", initialcolor="#6e411e")
        if not rgb: return
        r, g, b = map(int, rgb); mode = self.mode_var.get()
        fd = self.open_fd(); keys = sorted(self.selected)
        if len(keys) == len(ALL_SLOTS):
            ez68.set_rgb(fd, r, g, b, mode=mode)
        else:
            for i in range(0, len(keys), 11):
                payload = [x for k in keys[i:i+11] for x in (k, 0, r, g, b)]
                ez68.send_cmd(fd, 0x97, payload, wait=0.05); time.sleep(0.01)
            resp = ez68.send_cmd(fd, 0x16, [0x00])
            if resp and len(resp) >= 47:
                ez68.send_cmd(fd, 0x96, resp[4:8] + ([1, r, g, b] * 8) + [8, 15, 3, 1, 0, 0, 2], wait=0.15)
        ez68.save_flash(fd); os.close(fd)
        self.status_var.set(f"Painted {len(keys)} keys ({r}, {g}, {b}) & saved!")

    def set_polling_rate(self):
        codes = {"1000Hz": 0, "500Hz": 1, "250Hz": 2, "125Hz": 3}
        label = self.rate_var.get()
        fd = self.open_fd()
        try:
            ez68.send_cmd(fd, 0x80, [0x11, codes[label]], wait=0.1)
        except OSError:
            pass
        finally:
            try:
                os.close(fd)
            except OSError:
                pass
        time.sleep(0.6)
        self.status_var.set(f"Polling rate set to {label} ({os.path.basename(ez68.find_ez68_hidraw())})!")

    def leds_off(self):
        fd = self.open_fd(); ez68.set_rgb(fd, 0, 0, 0, mode=0); ez68.save_flash(fd); os.close(fd)
        self.status_var.set("LEDs OFF & saved!")

    def preset_cb(self):
        self.set_sel(ALL_SLOTS); self.act_var.set(0.20); self.rtp_var.set(0.02); self.rtr_var.set(0.02); self.rt_en.set(1); self.apply_selected_rt()

    def preset_split(self):
        fd = self.open_fd()
        ez68.apply_key_rt(fd, [k for k in ALL_SLOTS if k not in ARROW_SLOTS], 0.05, 0.05, 0.05, rt_mode=1)
        ez68.apply_key_rt(fd, sorted(ARROW_SLOTS), 0.01, 0.01, 0.01, rt_mode=1)
        ez68.save_flash(fd); os.close(fd)
        self.status_var.set("Applied Split Profile!")

    def list_profiles(self):
        return [f[:-5] for f in sorted(os.listdir(PROF_DIR)) if f.endswith(".json")] or ["Default"]

    def save_profile(self):
        name = simpledialog.askstring("Save Profile", "Profile name:")
        if not name: return
        safe = "".join(c for c in name if c.isalnum() or c in (" ", "_", "-")).strip()
        with open(os.path.join(PROF_DIR, f"{safe}.json"), "w") as f: json.dump({str(k): v for k, v in self.key_cfg.items()}, f)
        self.prof_menu["menu"].delete(0, "end")
        for p in self.list_profiles(): self.prof_menu["menu"].add_command(label=p, command=lambda v=p: self.prof_var.set(v))
        self.prof_var.set(safe); self.status_var.set(f"Saved '{safe}'!")

    def load_profile(self):
        path = os.path.join(PROF_DIR, f"{self.prof_var.get()}.json")
        if not os.path.exists(path): return
        data = json.load(open(path)); fd = self.open_fd()
        for ks, cfg in data.items():
            k = int(ks); self.key_cfg[k] = cfg
            ez68.apply_key_rt(fd, [k], cfg["act"], cfg["rtp"], cfg["rtr"], rt_mode=cfg["rt"])
        ez68.save_flash(fd); os.close(fd); self.status_var.set(f"Loaded '{self.prof_var.get()}'!")

if __name__ == "__main__":
    root = tk.Tk(); EZ68App(root); root.mainloop()
