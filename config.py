"""
Gerenciamento de Configuração da Aplicação GameMax Control
Salva e restaura parâmetros em arquivo JSON local.
"""

import os
import json

DEFAULT_CONFIG = {
    "language": "pt-BR",
    "temp_unit": "C",           # "C" ou "F"
    "polling_interval_ms": 1000,
    "minimize_to_tray": True,
    "start_with_windows": False,
    "theme_accent": "#00FF66",  # Verde neon GameMax
    "led_lion_enabled": True,
    "led_temp_enabled": True,
    "led_sync": True,
    "fan_profile": "Equilibrado", # "Silencioso", "Equilibrado", "Desempenho", "Personalizado"
    "custom_fan_curve": [
        {"temp": 30, "pwm": 30},
        {"temp": 50, "pwm": 50},
        {"temp": 70, "pwm": 75},
        {"temp": 85, "pwm": 100}
    ]
}

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "gamemax_config.json")


def load_config() -> dict:
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                cfg = DEFAULT_CONFIG.copy()
                cfg.update(data)
                return cfg
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()


def save_config(cfg: dict):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Erro ao salvar configuração: {e}")
