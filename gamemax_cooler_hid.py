"""
GameMax Air Cooler USB HID Driver
Engenharia reversa do protocolo oficial GAMEMAX.exe (V_1.0.0.06 / Witmod)
Dispositivo USB: VID 0x5131, PID 0x2007 (MSR / Mini HID)
"""

import time
import struct
import threading
from typing import Optional, Callable, Dict, Any

try:
    import hid
    HID_AVAILABLE = True
except ImportError:
    HID_AVAILABLE = False


class GameMaxCoolerHID:
    VID = 0x5131
    PID = 0x2007
    REPORT_SIZE = 65  # 1 byte report ID (0x00) + 64 bytes payload

    def __init__(self):
        self.device = None
        self.is_connected = False
        self.device_path = None
        self._lock = threading.Lock()
        self.last_error = ""

    def connect(self) -> bool:
        """Localiza e abre o dispositivo USB HID GameMax."""
        if not HID_AVAILABLE:
            self.last_error = "Biblioteca hidapi/hid não instalada."
            return False

        with self._lock:
            try:
                # Enumeração segura
                device_list = hid.enumerate(self.VID, self.PID)
                if not device_list:
                    self.is_connected = False
                    self.last_error = f"Dispositivo GameMax (VID {hex(self.VID)}:PID {hex(self.PID)}) não encontrado."
                    return False

                # Abre o primeiro dispositivo compatível
                target_dev = device_list[0]
                self.device_path = target_dev['path']
                
                dev = hid.device()
                dev.open_path(self.device_path)
                dev.set_nonblocking(True)
                
                self.device = dev
                self.is_connected = True
                self.last_error = ""
                return True
            except Exception as e:
                self.is_connected = False
                self.last_error = f"Erro ao conectar via HID: {e}"
                return False

    def disconnect(self):
        """Fecha a conexão USB HID com segurança."""
        with self._lock:
            if self.device:
                try:
                    self.device.close()
                except Exception:
                    pass
                self.device = None
            self.is_connected = False

    def build_telemetry_packet(self, data: Dict[str, Any], use_fahrenheit: bool = False) -> bytes:
        """
        Constrói o pacote exato de 65 bytes decodificado do GAMEMAX.exe:
        - byte[0]: Report ID (0x00)
        - byte[1]: Header / Opcode (0x40 = 64)
        - byte[2]: CPU Temp (°C ou °F com bit 7 setado)
        - byte[3]: CPU Usage % (0-100)
        - byte[4..5]: CPU Clock MHz (16-bit Big Endian)
        - byte[6..7]: CPU Power / Watts (16-bit Big Endian)
        - byte[8..9]: CPU Fan RPM (16-bit Big Endian)
        - byte[10]: GPU Temp (°C ou °F com bit 7 setado)
        - byte[11]: GPU Usage % (0-100)
        - byte[12..13]: GPU Clock MHz (16-bit Big Endian)
        - byte[14..15]: GPU Mem Clock / Power (16-bit Big Endian)
        - byte[16..17]: GPU Fan RPM (16-bit Big Endian)
        - byte[18]: Memory Usage % (0-100)
        - byte[19..20]: Memory Clock MHz (16-bit Big Endian)
        - byte[21]: Storage Usage % (0-100)
        - byte[22..23]: Storage Temp / metric (16-bit Big Endian)
        - byte[24..25]: Motherboard Temp / metric (16-bit Big Endian)
        - byte[26]: Ano (ou dois dígitos)
        - byte[27]: Mês ou Dia
        - byte[28]: Hora
        - byte[29]: Minuto
        - byte[30]: Checksum (soma dos bytes 1..29 modulo 256)
        - byte[31..64]: Padding 0x00
        """
        buf = bytearray(self.REPORT_SIZE)
        buf[0] = 0x00  # Report ID
        buf[1] = 0x40  # Header fixo oficial

        # CPU Temp
        cpu_temp = int(data.get('cpu_temp', 0))
        if use_fahrenheit:
            cpu_temp_f = int(cpu_temp * 9 / 5 + 32)
            buf[2] = (cpu_temp_f & 0x7F) | 0x80
        else:
            buf[2] = cpu_temp & 0x7F

        # CPU Metrics
        buf[3] = int(data.get('cpu_usage', 0)) & 0xFF
        cpu_clock = int(data.get('cpu_clock', 0))
        buf[4] = (cpu_clock >> 8) & 0xFF
        buf[5] = cpu_clock & 0xFF

        cpu_power = int(data.get('cpu_power', 0))
        buf[6] = (cpu_power >> 8) & 0xFF
        buf[7] = cpu_power & 0xFF

        cpu_fan = int(data.get('cpu_fan_rpm', 0))
        buf[8] = (cpu_fan >> 8) & 0xFF
        buf[9] = cpu_fan & 0xFF

        # GPU Temp & Metrics
        gpu_temp = int(data.get('gpu_temp', 0))
        if use_fahrenheit:
            gpu_temp_f = int(gpu_temp * 9 / 5 + 32)
            buf[10] = (gpu_temp_f & 0x7F) | 0x80
        else:
            buf[10] = gpu_temp & 0x7F

        buf[11] = int(data.get('gpu_usage', 0)) & 0xFF
        gpu_clock = int(data.get('gpu_clock', 0))
        buf[12] = (gpu_clock >> 8) & 0xFF
        buf[13] = gpu_clock & 0xFF

        gpu_mem_clock = int(data.get('gpu_mem_clock', 0))
        buf[14] = (gpu_mem_clock >> 8) & 0xFF
        buf[15] = gpu_mem_clock & 0xFF

        gpu_fan = int(data.get('gpu_fan_rpm', 0))
        buf[16] = (gpu_fan >> 8) & 0xFF
        buf[17] = gpu_fan & 0xFF

        # Memory & Storage
        buf[18] = int(data.get('ram_usage', 0)) & 0xFF
        ram_clock = int(data.get('ram_clock', 0))
        buf[19] = (ram_clock >> 8) & 0xFF
        buf[20] = ram_clock & 0xFF

        buf[21] = int(data.get('disk_usage', 0)) & 0xFF
        disk_temp = int(data.get('disk_temp', 0))
        buf[22] = (disk_temp >> 8) & 0xFF
        buf[23] = disk_temp & 0xFF

        mb_temp = int(data.get('mb_temp', 0))
        buf[24] = (mb_temp >> 8) & 0xFF
        buf[25] = mb_temp & 0xFF

        # Data e Hora
        now = time.localtime()
        buf[26] = (now.tm_year % 100) & 0xFF
        buf[27] = now.tm_mon & 0xFF
        buf[28] = now.tm_hour & 0xFF
        buf[29] = now.tm_min & 0xFF

        # Checksum (Soma de buf[1..29] truncada em 8 bits)
        checksum = sum(buf[1:30]) & 0xFF
        buf[30] = checksum

        return bytes(buf)

    def send_telemetry(self, data: Dict[str, Any], use_fahrenheit: bool = False) -> bool:
        """Envia o frame de telemetria ao dispositivo via hid_write."""
        packet = self.build_telemetry_packet(data, use_fahrenheit)
        with self._lock:
            if not self.device or not self.is_connected:
                return False
            try:
                res = self.device.write(packet)
                return res >= 0
            except Exception as e:
                self.is_connected = False
                self.last_error = f"Erro no envio HID: {e}"
                return False
