# HF Inverter Master Suite (PMSCAN v1.0)

A professional cross-platform GUI application designed to monitor and configure High-Frequency (HF) Charging & Inverter Integrated machines using the **PMSCAN v1.0** protocol over CAN Bus.

## 🚀 Features

- **Real-Time Monitoring:** Live dashboard for Inverter Voltage, Grid Voltage, Frequency, Battery Voltage, Charging Current, and Load Power.
- **Configuration Management:** Update AC Output settings (Voltage/Frequency) and Battery/Charging parameters.
- **Battery Type Selection:** Supports Lead-Acid (F0), Gel (F1), and Lithium Iron (F2) profiles.
- **Diagnostic Engine:** Decodes real-time fault bits including Low Battery, Overload, and Temperature alerts.
- **Data Logging:** Threaded logger to capture raw CAN traffic with CSV export functionality for analysis.
- **Power Control:** Remote System Power ON/OFF commands.

## 🛠 Hardware Requirements

To use this software, you need the following hardware (commonly available in India):

1.  **USB-to-CAN Adapter:** Waveshare USB-to-CAN (Model A) is highly recommended.
2.  **Cable:** Standard Twisted Pair or a cut Cat6 Ethernet cable (typically Pin 4 for CAN_H and Pin 5 for CAN_L).
3.  **Computer:** Windows 10/11 or macOS (including Apple Silicon M1/M2/M3).

## 📥 Installation

### Prerequisites
- Python 3.x installed.
- **CH341 Driver:** Ensure the USB-to-Serial driver for your specific OS is installed for the Waveshare adapter to be recognized.

### Setup
1. Clone or download the project files.
2. Install the required Python library:
   ```bash
   pip install pyserial

### License & Safety
This tool is for professional use. Always verify battery cutoff and charging voltages against your battery’s datasheet before committing changes to the inverter firmware.