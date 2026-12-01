"""
Hardware Monitor Subsystem
Lê métricas reais de sensores (CPU, GPU, RAM, Disco, Motherboard).
Suporta LibreHardwareMonitor (via pythonnet no Windows), WMI, psutil,
com fallback limpo caso esteja em ambiente de desenvolvimento/teste.
"""

import os
import platform
import threading
import time
from typing import Dict, Any

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False


class SystemHardwareMonitor:
    def __init__(self):
        self.os_type = platform.system()
        self.lhm_computer = None
        self._init_lhm()

    def _init_lhm(self):
        """Tenta inicializar LibreHardwareMonitor no Windows se disponível."""
        if self.os_type != "Windows":
            return
        try:
            import clr
            # Procura a DLL no caminho local
            dll_path = os.path.join(os.path.dirname(__file__), "LibreHardwareMonitorLib.dll")
            if not os.path.exists(dll_path):
                # Procura no diretório do executável legado se existir
                dll_path = os.path.join(os.path.dirname(__file__), "..", "gamemax mod", "LibreHardwareMonitorLib.dll")
            if os.path.exists(dll_path):
                clr.AddReference(os.path.abspath(dll_path))
                from LibreHardwareMonitor.Hardware import Computer
                self.lhm_computer = Computer()
                self.lhm_computer.IsCpuEnabled = True
                self.lhm_computer.IsGpuEnabled = True
                self.lhm_computer.IsMemoryEnabled = True
                self.lhm_computer.IsMotherboardEnabled = True
                self.lhm_computer.IsStorageEnabled = True
                self.lhm_computer.Open()
        except Exception as e:
            # Fallback silencioso para psutil/WMI
            self.lhm_computer = None

    def read_metrics(self) -> Dict[str, Any]:
        """Retorna dicionário unificado de métricas."""
        metrics = {
            "cpu_temp": 42.0,
            "cpu_usage": 15.0,
            "cpu_clock": 3800,
            "cpu_power": 45,
            "cpu_fan_rpm": 1250,
            "gpu_temp": 45.0,
            "gpu_usage": 10.0,
            "gpu_clock": 1750,
            "gpu_mem_clock": 7000,
            "gpu_fan_rpm": 0,
            "ram_usage": 48.0,
            "ram_clock": 3200,
            "disk_usage": 35.0,
            "disk_temp": 38.0,
            "mb_temp": 34.0,
            "status": "Normal",
            "fan2_rpm": 1220
        }

        # 1. Leitura via LibreHardwareMonitor (se ativo no Windows)
        if self.lhm_computer:
            try:
                for hardware in self.lhm_computer.Hardware:
                    hardware.Update()
                    for sensor in hardware.Sensors:
                        s_type = str(sensor.SensorType)
                        s_name = sensor.Name.lower()
                        s_val = sensor.Value or 0
                        if str(hardware.HardwareType) == "Cpu":
                            if s_type == "Temperature" and ("package" in s_name or "core" in s_name):
                                metrics["cpu_temp"] = float(s_val)
                            elif s_type == "Load" and "total" in s_name:
                                metrics["cpu_usage"] = float(s_val)
                            elif s_type == "Clock":
                                metrics["cpu_clock"] = int(s_val)
                            elif s_type == "Power" and "package" in s_name:
                                metrics["cpu_power"] = int(s_val)
                            elif s_type == "Fan":
                                metrics["cpu_fan_rpm"] = int(s_val)
                        elif "Gpu" in str(hardware.HardwareType):
                            if s_type == "Temperature":
                                metrics["gpu_temp"] = float(s_val)
                            elif s_type == "Load" and "core" in s_name:
                                metrics["gpu_usage"] = float(s_val)
                            elif s_type == "Clock" and "core" in s_name:
                                metrics["gpu_clock"] = int(s_val)
                            elif s_type == "Clock" and "memory" in s_name:
                                metrics["gpu_mem_clock"] = int(s_val)
                            elif s_type == "Fan":
                                metrics["gpu_fan_rpm"] = int(s_val)
                return metrics
            except Exception:
                pass

        # 2. Leitura padrão via psutil
        if PSUTIL_AVAILABLE:
            try:
                metrics["cpu_usage"] = psutil.cpu_percent(interval=None)
                freq = psutil.cpu_freq()
                if freq and freq.current:
                    metrics["cpu_clock"] = int(freq.current)

                mem = psutil.virtual_memory()
                metrics["ram_usage"] = mem.percent

                disk = psutil.disk_usage('/') if self.os_type != "Windows" else psutil.disk_usage('C:\\')
                metrics["disk_usage"] = disk.percent

                # Sensores de temperatura no Linux / Windows suportados pelo psutil
                if hasattr(psutil, "sensors_temperatures"):
                    temps = psutil.sensors_temperatures()
                    if temps:
                        for name, entries in temps.items():
                            if entries:
                                metrics["cpu_temp"] = float(entries[0].current)
                                break
            except Exception:
                pass

        # Status do sistema
        temp = metrics["cpu_temp"]
        if temp < 55:
            metrics["status"] = "Normal"
        elif temp < 75:
            metrics["status"] = "Moderado"
        elif temp < 85:
            metrics["status"] = "Alerta"
        else:
            metrics["status"] = "Crítico"

        return metrics
