import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import serial
import serial.tools.list_ports
import threading
import csv
import sys
import glob
from datetime import datetime

class HFInverterUltimate:
    def __init__(self, root):
        self.root = root
        self.root.title("HF Inverter Master Suite - PMSCAN v1.0")
        self.root.geometry("1000x850")
        self.root.configure(bg="#000000")
        
        self.ser = None
        self.running = False
        self.log_data = []

        # Telemetry Variables (From Send Protocol)
        self.vars = {
            "inv_v": tk.StringVar(value="0.0"), "grid_v": tk.StringVar(value="0.0"),
            "inv_f": tk.StringVar(value="0.0"), "grid_f": tk.StringVar(value="0.0"),
            "bat_v": tk.StringVar(value="0.0"), "chg_i": tk.StringVar(value="0.0"),
            "pwr": tk.StringVar(value="0"), "mode": tk.StringVar(value="---"),
            "bat_type": tk.StringVar(value="---"), "faults": tk.StringVar(value="None")
        }

        self.setup_ui()
        self.refresh_ports()

    def setup_ui(self):
        # --- Connection Bar ---
        top = ttk.Frame(self.root)
        top.pack(fill="x", padx=10, pady=10)
        
        ttk.Label(top, text="Device:").pack(side="left")
        self.port_sel = ttk.Combobox(top, width=35)
        self.port_sel.pack(side="left", padx=5)
        
        ttk.Button(top, text="🔄", width=3, command=self.refresh_ports).pack(side="left")
        self.btn_conn = ttk.Button(top, text="Connect", command=self.toggle_conn)
        self.btn_conn.pack(side="left", padx=10)

        # --- Dashboard: Real-Time Telemetry ---
        dash = ttk.LabelFrame(self.root, text="System Monitor")
        dash.pack(fill="x", padx=10, pady=5)
        
        metrics = [
            ("Inv Voltage", "inv_v", "V"), ("Grid Voltage", "grid_v", "V"), 
            ("Inv Freq", "inv_f", "Hz"), ("Grid Freq", "grid_f", "Hz"),
            ("Bat Voltage", "bat_v", "V"), ("Chg Current", "chg_i", "A"),
            ("Load Power", "pwr", "W")
        ]
        for i, (l, v, u) in enumerate(metrics):
            f = tk.Frame(dash, bg="white", highlightbackground="#ddd", highlightthickness=1)
            f.grid(row=i//4, column=i%4, padx=10, pady=10, sticky="nsew")
            tk.Label(f, text=l, bg="white", font=("Arial", 9)).pack()
            tk.Label(f, textvariable=self.vars[v], bg="white", font=("Arial", 16, "bold"), fg="#007AFF").pack()
            tk.Label(f, text=u, bg="white", font=("Arial", 8)).pack()

        # --- Settings Tabs ---
        tabs = ttk.Notebook(self.root)
        tabs.pack(fill="both", expand=True, padx=10, pady=5)

        # Tab 1: Parameters (The "Write" logic)
        t_cfg = ttk.Frame(tabs)
        tabs.add(t_cfg, text="Configuration")
        
        # AC Config (ID 0x102)
        ac_f = ttk.LabelFrame(t_cfg, text="AC Output Settings (0x102)")
        ac_f.pack(fill="x", padx=10, pady=5)
        self.e_ac_v = self.add_row(ac_f, "AC Output Voltage (V):", "230.0", 0)
        self.e_ac_f = self.add_row(ac_f, "Output Frequency (Hz):", "50.0", 1)
        ttk.Button(ac_f, text="Update AC Settings", command=self.write_ac).grid(row=2, column=1, pady=10)

        # Battery Config (ID 0x103)
        ba_f = ttk.LabelFrame(t_cfg, text="Battery & Charging Settings (0x103)")
        ba_f.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(ba_f, text="Battery Type:").grid(row=0, column=0, padx=5, sticky="w")
        self.c_bat_type = ttk.Combobox(ba_f, values=["Lead-Acid (F0)", "Gel (F1)", "Lithium Iron (F2)"])
        self.c_bat_type.current(0)
        self.c_bat_type.grid(row=0, column=1, padx=5, pady=5)

        self.e_ch_v = self.add_row(ba_f, "Charge Voltage (V):", "14.40", 1)
        self.e_ch_i = self.add_row(ba_f, "Charge Current (A):", "60.0", 2)
        self.e_low_v = self.add_row(ba_f, "Low Bat Cutoff (V):", "10.5", 3)
        
        ttk.Button(ba_f, text="Update Battery Config", command=self.write_bat).grid(row=4, column=1, pady=10)

        # Tab 2: Diagnostics & Controls
        t_diag = ttk.Frame(tabs)
        tabs.add(t_diag, text="Diagnostics & Power")
        
        diag_f = ttk.Frame(t_diag)
        diag_f.pack(pady=20)
        ttk.Label(diag_f, text="System Mode:", font=("Arial", 11)).grid(row=0, column=0, pady=5)
        ttk.Label(diag_f, textvariable=self.vars["mode"], font=("Arial", 11, "bold")).grid(row=0, column=1)
        ttk.Label(diag_f, text="Fault Status:", font=("Arial", 11)).grid(row=1, column=0, pady=5)
        ttk.Label(diag_f, textvariable=self.vars["faults"], font=("Arial", 11, "bold"), foreground="red").grid(row=1, column=1)
        
        # Power Control (ID 0x104)
        ttk.Button(t_diag, text="POWER ON (F1)", width=20, command=lambda: self.send_cmd(0x104, [0xF1])).pack(pady=5)
        ttk.Button(t_diag, text="POWER OFF (F0)", width=20, command=lambda: self.send_cmd(0x104, [0xF0])).pack(pady=5)

        # Tab 3: Data Logger
        t_log = ttk.Frame(tabs)
        tabs.add(t_log, text="Data Logger")
        l_btns = ttk.Frame(t_log)
        l_btns.pack(fill="x")
        ttk.Button(l_btns, text="Export to CSV", command=self.export_csv).pack(side="left", padx=5)
        ttk.Button(l_btns, text="Clear Log", command=self.clear_log).pack(side="left")

        self.tree = ttk.Treeview(t_log, columns=("Time", "ID", "Data"), show="headings")
        self.tree.heading("Time", text="Timestamp"); self.tree.heading("ID", text="CAN ID"); self.tree.heading("Data", text="Hex Data")
        self.tree.pack(fill="both", expand=True)

    def add_row(self, p, l, d, r):
        ttk.Label(p, text=l).grid(row=r, column=0, padx=5, pady=2, sticky="w")
        e = ttk.Entry(p, width=15); e.insert(0, d); e.grid(row=r, column=1, padx=5)
        return e

    # --- Comms & Logic ---
    def toggle_conn(self):
        if not self.running:
            try:
                self.ser = serial.Serial(self.port_sel.get(), 2000000, timeout=0.1)
                # Adapter Config (250kbps, Standard)
                cfg = [0xaa, 0x55, 0x12, 0x05, 0x01] + [0x00]*14
                cfg.append(sum(cfg[2:]) & 0xff)
                self.ser.write(bytes(cfg))
                self.running = True
                self.btn_conn.config(text="Disconnect")
                threading.Thread(target=self.rx_loop, daemon=True).start()
            except Exception as e: messagebox.showerror("Error", str(e))
        else:
            self.running = False
            if self.ser: self.ser.close()
            self.btn_conn.config(text="Connect")

    def send_cmd(self, cid, data):
        if not self.running: return
        p = (data + [0x00]*8)[:8]
        msg = [0xaa, 0xc8, cid & 0xff, (cid >> 8) & 0xff] + p + [0x55]
        self.ser.write(bytes(msg))

    def write_ac(self):
        # ID 0x102, Res 0.1
        v = int(float(self.e_ac_v.get()) * 10)
        f = int(float(self.e_ac_f.get()) * 10)
        self.send_cmd(0x102, [0x00, v & 0xff, (v >> 8) & 0xff, f & 0xff, (f >> 8) & 0xff])

    def write_bat(self):
        # ID 0x103, Res 0.01 for Volts/Amps, 0.1 for Low Voltage
        cv = int(float(self.e_ch_v.get()) * 100)
        ci = int(float(self.e_ch_i.get()) * 100)
        lv = int(float(self.e_low_v.get()) * 10)
        # Battery Type Mapping
        t_map = {"Lead-Acid (F0)": 0xF0, "Gel (F1)": 0xF1, "Lithium Iron (F2)": 0xF2}
        b_type = t_map.get(self.c_bat_type.get(), 0xF0)
        
        self.send_cmd(0x103, [0x00, b_type, cv & 0xff, (cv >> 8) & 0xff, ci & 0xff, (ci >> 8) & 0xff, lv & 0xff])

    def rx_loop(self):
        while self.running:
            if self.ser.in_waiting >= 13:
                h = self.ser.read(2)
                if h[0] == 0xaa:
                    b = self.ser.read((h[1] & 0x0f) + 3)
                    if b[-1] == 0x55:
                        cid = b[0] | (b[1] << 8)
                        self.parse(cid, b[2:-1])

    def parse(self, cid, d):
        if cid == 0x131: # Work State 1
            self.vars["inv_v"].set(f"{(d[1]<<8|d[0])*0.1:.1f}")
            self.vars["grid_v"].set(f"{(d[3]<<8|d[2])*0.1:.1f}")
            self.vars["inv_f"].set(f"{(d[5]<<8|d[4])*0.1:.1f}")
            self.vars["grid_f"].set(f"{(d[7]<<8|d[6])*0.1:.1f}")
        elif cid == 0x132: # Work State 2
            self.vars["bat_v"].set(f"{(d[1]<<8|d[0])*0.1:.1f}")
            self.vars["chg_i"].set(f"{(d[3]<<8|d[2])*0.1:.1f}")
            self.vars["pwr"].set(f"{d[5]<<8|d[4]}")
        elif cid == 0x133: # Diagnostics
            self.vars["mode"].set("Charging" if d[0] in [1,3] else "Inverting")
            f_list = []
            f_bits = {1:"Low Bat", 2:"Over Bat", 4:"Overload", 8:"Charge Temp", 16:"Dischg Temp"}
            for bit, name in f_bits.items():
                if d[6] & bit: f_list.append(name)
            self.vars["faults"].set(", ".join(f_list) if f_list else "None")
        
        # Logging
        ts = datetime.now().strftime("%H:%M:%S")
        hex_d = " ".join(f"{x:02x}" for x in d)
        self.log_data.append([ts, hex(cid), hex_d])
        self.tree.insert("", 0, values=(ts, hex(cid), hex_d))

    def export_csv(self):
        p = filedialog.asksaveasfilename(defaultextension=".csv")
        if p:
            with open(p, 'w', newline='') as f:
                csv.writer(f).writerows([["Time", "ID", "Data"]] + self.log_data)
            messagebox.showinfo("Log", "Exported successfully.")

    def clear_log(self):
        self.log_data.clear(); 
        for i in self.tree.get_children(): self.tree.delete(i)

    def refresh_ports(self):
        ports = [p.device for p in serial.tools.list_ports.comports()]
        if sys.platform == 'darwin': ports += glob.glob('/dev/cu.usbserial*')
        self.port_sel['values'] = list(set(ports))

if __name__ == "__main__":
    root = tk.Tk()
    HFInverterUltimate(root)
    root.mainloop()