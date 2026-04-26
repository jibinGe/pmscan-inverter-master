# PMSCAN v1.0 Technical Communication Manual

This manual provides a detailed technical breakdown of how data is read from and written to the HF Inverter using the **PMSCAN v1.0** protocol. It is intended for developers and engineers to understand the underlying CAN bus addressing and data structures.

---

## 📡 Protocol Fundamentals
* **Protocol Type:** CAN 2.0B.
* **Frame Type:** Standard Frame (11-bit identifier).
* **Baud Rate:** 250 kbps (Default); 500 kbps (Configurable).
* **Data Length:** Fixed 8 bytes per frame.
* **Byte Order:** Intel / Little Endian (Least Significant Byte first).

---

## 📥 Reading Data (Telemetry / TX Protocol)
The inverter broadcasts these messages automatically. The computer "reads" these by listening for specific Message IDs.

### 1. Work State 1 (ID: `0x131`)
Contains primary AC performance metrics.

| Signal Name | Start Byte | Bit Length | Resolution | Formula / Example |
| :--- | :--- | :--- | :--- | :--- |
| **Inverter Voltage** | 0 | 16 | 0.1 | Value * 0.1 (e.g., 2300 = 230.0V) |
| **Grid Voltage** | 2 | 16 | 0.1 | Value * 0.1 (e.g., 2200 = 220.0V) |
| **Inverter Frequency** | 4 | 16 | 0.1 | Value * 0.1 (e.g., 500 = 50.0Hz) |
| **Grid Frequency** | 6 | 16 | 0.1 | Value * 0.1 (e.g., 600 = 60.0Hz) |

### 2. Work State 2 (ID: `0x132`)
Contains battery and power metrics.

| Signal Name | Start Byte | Bit Length | Resolution | Description |
| :--- | :--- | :--- | :--- | :--- |
| **Battery Voltage** | 0 | 16 | 0.1 | Real-time DC voltage (e.g., 136 = 13.6V) |
| **Charging Current** | 2 | 16 | 0.1 | Real-time current (e.g., 800 = 80.0A) |
| **Inverter Power** | 4 | 16 | 1.0 | Real-time load in Watts (e.g., 1000 = 1000W) |

### 3. Charging & Fault State (ID: `0x133`)
Contains status codes and system alerts.

| Signal Name | Start Byte | Bit Length | Scaling | Value Mapping |
| :--- | :--- | :--- | :--- | :--- |
| **Working Status** | 0 | 8 | 1.0 | `1, 3`: Charging; `2, 4`: Inverting |
| **Battery Type** | 1 | 8 | 1.0 | `F0`: Lead-Acid; `F1`: Gel; `F2`: Lithium Iron |
| **Fault Bits** | 6 | 16 | Bitwise | 1=Low Bat, 2=Over Bat, 4=Overload, 8=Chg Temp |

---

## 📤 Writing Data (Configuration / RX Protocol)
Configuration changes are performed by sending an 8-byte frame to the inverter.

### 1. Set AC Performance (ID: `0x102`)
Used to modify the output profile of the inverter.

* **Inverter Vac (Bytes 1-2):** Set AC Output Voltage. Resolution 0.1 (e.g., send 2300 for 230V).
* **Inverter Freq (Bytes 3-4):** Set AC Output Frequency. Resolution 0.1 (e.g., send 500 for 50Hz).

### 2. Set Charging & Battery (ID: `0x103`)
Used to define charging behavior and battery parameters.

* **Charge Voltage (Bytes 1-2):** Set Bulk Charge Voltage. Resolution 0.01 (e.g., 1460 = 14.6V).
* **Charge Current (Bytes 3-4):** Set Maximum Charge Current. Resolution 0.01 (e.g., 10000 = 100A).

### 3. System Control (ID: `0x104`)
Used for master power commands.

* **Inverter Switch (Byte 0):**
    * `0xF1`: Inverter power-on (开机).
    * `0xF0`: Inverter shutdown (关机).

---

## ⚙️ Logic & Addressing Summary
1.  **Addressing:** The inverter "listens" to IDs in the **0x100** range and "talks" on IDs in the **0x130** range.
2.  **Intel Format:** When sending 16-bit values (like 2300 / `0x08FC`), the software must swap the bytes. `0xFC` is sent first, followed by `0x08`.
3.  **Fixed Length:** Every message must be exactly 8 bytes. If a signal only takes 2 bytes, the remaining 6 bytes must be padded with `0x00`.