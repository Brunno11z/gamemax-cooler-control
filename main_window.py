"""
GameMax Air Cooler Control - Interface Gráfica Moderna (PySide6)
Baseada na referência visual: Tema Escuro Premium (Grafite/Preto) com detalhes Verde Neon (#00FF66 / #DEF750).
Totalmente em Português do Brasil (pt-BR).
"""

import sys
from PySide6.QtCore import Qt, QTimer, Signal, Slot, QPoint
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QBrush, QLinearGradient
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QStackedWidget, QRadioButton, QButtonGroup,
    QSlider, QGridLayout, QCheckBox, QComboBox, QScrollArea, QTextEdit
)

from config import load_config, save_config
from hardware_monitor import SystemHardwareMonitor
from gamemax_cooler_hid import GameMaxCoolerHID


class MetricCard(QFrame):
    """Cartão elegante com borda sutil e fundo escuro."""
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            MetricCard {
                background-color: #16191D;
                border: 1px solid #262B32;
                border-radius: 12px;
            }
        """)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(18, 16, 18, 16)
        self.layout.setSpacing(10)

        self.title_label = QLabel(title.upper())
        self.title_label.setStyleSheet("color: #7A8593; font-size: 11px; font-weight: bold; letter-spacing: 1px;")
        self.layout.addWidget(self.title_label)


class RadialTempGauge(QWidget):
    """Medidor circular estilizado de temperatura com gradiente."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.temp_val = 0.0
        self.unit = "°C"
        self.setMinimumSize(160, 160)

    def set_value(self, val: float, unit: str = "°C"):
        self.temp_val = val
        self.unit = unit
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        side = min(w, h)
        rect = QFrame().rect()

        center_x = w / 2
        center_y = h / 2
        radius = side / 2 - 16

        # Fundo do arco
        bg_pen = QPen(QColor("#22272E"), 10, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(bg_pen)
        painter.drawArc(center_x - radius, center_y - radius, radius * 2, radius * 2, -45 * 16, 270 * 16)

        # Cor do progresso baseada na temperatura
        if self.temp_val < 55:
            accent_color = QColor("#00FF66") # Verde GameMax
        elif self.temp_val < 75:
            accent_color = QColor("#FFB800") # Amarelo/Laranja
        else:
            accent_color = QColor("#FF3B30") # Vermelho crítico

        fg_pen = QPen(accent_color, 10, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(fg_pen)

        # Mapeia 20°C - 100°C para 270 graus
        clamped = max(20.0, min(100.0, self.temp_val))
        span_angle = -int(((clamped - 20) / 80.0) * 270 * 16)
        painter.drawArc(center_x - radius, center_y - radius, radius * 2, radius * 2, 225 * 16, span_angle)

        # Texto da temperatura
        painter.setPen(QColor("#FFFFFF"))
        painter.setFont(QFont("Segoe UI", 32, QFont.Bold))
        text = f"{int(self.temp_val)}{self.unit}"
        painter.drawText(self.rect(), Qt.AlignCenter, text)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.hid = GameMaxCoolerHID()
        self.monitor = SystemHardwareMonitor()

        self.setWindowTitle("GameMax Air Cooler Control — Painel de Gestão")
        self.setMinimumSize(1100, 720)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0E1013;
                color: #FFFFFF;
                font-family: 'Segoe UI', -apple-system, sans-serif;
            }
            QLabel {
                color: #ECEFF4;
            }
            QPushButton {
                background-color: #1E232A;
                border: 1px solid #2C323B;
                border-radius: 8px;
                color: #FFFFFF;
                font-size: 13px;
                font-weight: 600;
                padding: 10px 18px;
            }
            QPushButton:hover {
                background-color: #272E37;
                border-color: #00FF66;
            }
            QPushButton:pressed {
                background-color: #171B21;
            }
        """)

        # Tenta conexão inicial
        self.hid.connect()

        self._build_ui()

        # Timer de atualização de sensores e envio HID
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._on_tick)
        self.timer.start(self.cfg.get("polling_interval_ms", 1000))

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Barra Lateral de Navegação
        sidebar = self._create_sidebar()
        main_layout.addWidget(sidebar)

        # 2. Área Central de Conteúdo
        content_container = QWidget()
        content_layout = QVBoxLayout(content_container)
        content_layout.setContentsMargins(28, 24, 28, 24)
        content_layout.setSpacing(20)

        # Barra Superior de Status
        topbar = self._create_topbar()
        content_layout.addWidget(topbar)

        # Páginas empilhadas
        self.pages = QStackedWidget()
        self.page_dashboard = self._create_dashboard_page()
        self.page_cooling = self._create_cooling_page()
        self.page_lighting = self._create_lighting_page()
        self.page_performance = self._create_performance_page()
        self.page_settings = self._create_settings_page()

        self.pages.addWidget(self.page_dashboard)
        self.pages.addWidget(self.page_cooling)
        self.pages.addWidget(self.page_lighting)
        self.pages.addWidget(self.page_performance)
        self.pages.addWidget(self.page_settings)

        content_layout.addWidget(self.pages)
        main_layout.addWidget(content_container, 1)

    def _create_sidebar(self) -> QWidget:
        bar = QFrame()
        bar.setFixedWidth(240)
        bar.setStyleSheet("""
            QFrame {
                background-color: #121519;
                border-right: 1px solid #1F242B;
            }
        """)
        layout = QVBoxLayout(bar)
        layout.setContentsMargins(18, 24, 18, 24)
        layout.setSpacing(10)

        # Logo / Cabeçalho da marca
        logo_layout = QHBoxLayout()
        logo_dot = QLabel("●")
        logo_dot.setStyleSheet("color: #00FF66; font-size: 18px;")
        brand_name = QLabel("GAMEMAX")
        brand_name.setStyleSheet("color: #FFFFFF; font-size: 18px; font-weight: 900; letter-spacing: 2px;")
        logo_layout.addWidget(logo_dot)
        logo_layout.addWidget(brand_name)
        logo_layout.addStretch()
        layout.addLayout(logo_layout)

        subtitle = QLabel("AIR COOLER CONTROL")
        subtitle.setStyleSheet("color: #5A6472; font-size: 10px; font-weight: 700; letter-spacing: 1.5px; margin-bottom: 20px;")
        layout.addWidget(subtitle)

        # Botões de Navegação
        self.nav_buttons = []
        nav_items = [
            ("PAINEL", 0),
            ("REFRIGERAÇÃO", 1),
            ("ILUMINAÇÃO", 2),
            ("DESEMPENHO", 3),
            ("CONFIGURAÇÕES", 4),
        ]

        for text, index in nav_items:
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    border: none;
                    border-radius: 8px;
                    text-align: left;
                    padding: 12px 14px;
                    font-size: 12px;
                    font-weight: 700;
                    color: #8C98A8;
                    letter-spacing: 1px;
                }
                QPushButton:hover {
                    background-color: #1A1F26;
                    color: #FFFFFF;
                }
                QPushButton:checked {
                    background-color: #1E2721;
                    color: #00FF66;
                    border-left: 3px solid #00FF66;
                }
            """)
            btn.clicked.connect(lambda checked=False, idx=index: self._navigate_to(idx))
            layout.addWidget(btn)
            self.nav_buttons.append(btn)

        self.nav_buttons[0].setChecked(True)
        layout.addStretch()

        # Versão no rodapé
        ver_label = QLabel("Versão 2.0 (Pro pt-BR)")
        ver_label.setStyleSheet("color: #434B56; font-size: 11px; text-align: center;")
        layout.addWidget(ver_label)

        return bar

    def _navigate_to(self, index: int):
        for i, btn in enumerate(self.nav_buttons):
            btn.setChecked(i == index)
        self.pages.setCurrentIndex(index)

    def _create_topbar(self) -> QWidget:
        topbar = QFrame()
        topbar.setStyleSheet("""
            QFrame {
                background-color: #14171C;
                border: 1px solid #20252C;
                border-radius: 10px;
                padding: 4px 12px;
            }
        """)
        layout = QHBoxLayout(topbar)
        layout.setContentsMargins(14, 8, 14, 8)

        # Indicador de Conexão Hardware
        self.status_icon = QLabel("●")
        self.status_icon.setStyleSheet("color: #FF3B30; font-size: 16px;")
        self.status_text = QLabel("Dispositivo USB: Desconectado")
        self.status_text.setStyleSheet("color: #ECEFF4; font-size: 12px; font-weight: 600;")

        layout.addWidget(self.status_icon)
        layout.addWidget(self.status_text)
        layout.addStretch()

        self.reconnect_btn = QPushButton("Reconectar USB")
        self.reconnect_btn.setFixedHeight(32)
        self.reconnect_btn.setStyleSheet("font-size: 11px; padding: 4px 12px;")
        self.reconnect_btn.clicked.connect(self._reconnect_hid)
        layout.addWidget(self.reconnect_btn)

        return topbar

    def _create_dashboard_page(self) -> QWidget:
        page = QWidget()
        layout = QGridLayout(page)
        layout.setSpacing(18)
        layout.setContentsMargins(0, 0, 0, 0)

        # 1. Cartão Temperatura CPU (Destaque Principal)
        self.card_cpu_temp = MetricCard("Temperatura da CPU")
        self.radial_gauge = RadialTempGauge()
        self.lbl_cpu_status = QLabel("Status: Normal (Excelente)")
        self.lbl_cpu_status.setAlignment(Qt.AlignCenter)
        self.lbl_cpu_status.setStyleSheet("color: #00FF66; font-weight: bold; font-size: 13px;")

        self.card_cpu_temp.layout.addWidget(self.radial_gauge, 1, Qt.AlignCenter)
        self.card_cpu_temp.layout.addWidget(self.lbl_cpu_status)
        layout.addWidget(self.card_cpu_temp, 0, 0, 2, 1)

        # 2. Cartão Estado Geral do Sistema
        card_sys = MetricCard("Métricas em Tempo Real")
        sys_grid = QGridLayout()
        sys_grid.setSpacing(12)

        self.lbl_cpu_usage = QLabel("0 %")
        self.lbl_cpu_clock = QLabel("0 MHz")
        self.lbl_cpu_power = QLabel("0 W")
        self.lbl_ram_usage = QLabel("0 %")

        def add_sys_row(row, title, val_lbl):
            t_lbl = QLabel(title)
            t_lbl.setStyleSheet("color: #7A8593; font-size: 12px;")
            val_lbl.setStyleSheet("color: #FFFFFF; font-size: 16px; font-weight: bold;")
            sys_grid.addWidget(t_lbl, row, 0)
            sys_grid.addWidget(val_lbl, row, 1, Qt.AlignRight)

        add_sys_row(0, "Carga da CPU:", self.lbl_cpu_usage)
        add_sys_row(1, "Clock da CPU:", self.lbl_cpu_clock)
        add_sys_row(2, "Potência da CPU:", self.lbl_cpu_power)
        add_sys_row(3, "Uso de Memória RAM:", self.lbl_ram_usage)

        card_sys.layout.addLayout(sys_grid)
        layout.addWidget(card_sys, 0, 1)

        # 3. Cartão Ventoinhas (RPM)
        card_fans = MetricCard("Velocidade das Ventoinhas")
        fans_grid = QGridLayout()

        self.lbl_fan1_rpm = QLabel("0 RPM")
        self.lbl_fan1_rpm.setStyleSheet("color: #00FF66; font-size: 22px; font-weight: bold;")
        self.lbl_fan2_rpm = QLabel("0 RPM")
        self.lbl_fan2_rpm.setStyleSheet("color: #00FF66; font-size: 22px; font-weight: bold;")

        lbl1 = QLabel("Ventoinha 1 (CPU Fan):")
        lbl1.setStyleSheet("color: #8C98A8; font-size: 12px;")
        lbl2 = QLabel("Ventoinha 2 (Cooler Fan):")
        lbl2.setStyleSheet("color: #8C98A8; font-size: 12px;")

        fans_grid.addWidget(lbl1, 0, 0)
        fans_grid.addWidget(self.lbl_fan1_rpm, 0, 1, Qt.AlignRight)
        fans_grid.addWidget(lbl2, 1, 0)
        fans_grid.addWidget(self.lbl_fan2_rpm, 1, 1, Qt.AlignRight)

        card_fans.layout.addLayout(fans_grid)
        layout.addWidget(card_fans, 1, 1)

        # 4. Cartão Rápido de Zonas de LED (Dashboard)
        card_quick_led = MetricCard("Controle Rápido de Iluminação")
        quick_led_layout = QHBoxLayout()

        self.btn_quick_lion = QPushButton("LED Leão: LIGADO")
        self.btn_quick_temp = QPushButton("LED Temp: LIGADO")
        self.btn_quick_both = QPushButton("Sincronizar Ambos")

        self.btn_quick_lion.clicked.connect(self._toggle_lion_led)
        self.btn_quick_temp.clicked.connect(self._toggle_temp_led)
        self.btn_quick_both.clicked.connect(self._sync_all_leds)

        quick_led_layout.addWidget(self.btn_quick_lion)
        quick_led_layout.addWidget(self.btn_quick_temp)
        quick_led_layout.addWidget(self.btn_quick_both)

        card_quick_led.layout.addLayout(quick_led_layout)
        layout.addWidget(card_quick_led, 2, 0, 1, 2)

        return page

    def _create_cooling_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        card = MetricCard("Perfis de Refrigeração e Curva de Ventoinhas")
        desc = QLabel("Selecione um perfil pré-configurado ou ajuste o comportamento térmico.")
        desc.setStyleSheet("color: #8C98A8; font-size: 13px; margin-bottom: 12px;")
        card.layout.addWidget(desc)

        profiles_layout = QHBoxLayout()
        for p_name in ["Silencioso", "Equilibrado", "Desempenho", "Máximo (100%)"]:
            btn = QPushButton(p_name)
            btn.clicked.connect(lambda ch=False, name=p_name: self._set_fan_profile(name))
            profiles_layout.addWidget(btn)
        card.layout.addLayout(profiles_layout)

        card.layout.addSpacing(20)
        info_card = QLabel(
            "Nota Técnica sobre Ventoinhas:\n"
            "As ventoinhas PWM do cooler físico são conectadas ao conector CPU_FAN da placa-mãe.\n"
            "O software lê a rotação real (RPM) através dos sensores do barramento de hardware.\n"
            "A curva térmica pode ser gerenciada diretamente via BIOS ou integrada ao perfil de potência."
        )
        info_card.setStyleSheet("color: #A0ACB9; background-color: #121519; padding: 14px; border-radius: 8px; line-height: 1.5;")
        card.layout.addWidget(info_card)
        card.layout.addStretch()

        layout.addWidget(card)
        return page

    def _create_lighting_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        card = MetricCard("Gestão de Iluminação — Controle de Zonas LED")
        
        intro = QLabel("Gerencie individualmente as zonas de iluminação do GameMax Air Cooler.")
        intro.setStyleSheet("color: #A0ACB9; font-size: 13px;")
        card.layout.addWidget(intro)

        # 3 Opções Solicitadas no Prompt Mestre
        zones_grid = QGridLayout()
        zones_grid.setSpacing(16)

        # Opção 1: LED do Leão
        self.btn_lion_zone = QPushButton("OPÇÃO 1: LED DO LEÃO [LIGADO]")
        self.btn_lion_zone.setStyleSheet("background-color: #1E2721; border-color: #00FF66; color: #00FF66; padding: 16px;")
        self.btn_lion_zone.clicked.connect(self._toggle_lion_led)
        zones_grid.addWidget(self.btn_lion_zone, 0, 0)

        # Opção 2: LED da Temperatura
        self.btn_temp_zone = QPushButton("OPÇÃO 2: LED DA TEMPERATURA [LIGADO]")
        self.btn_temp_zone.setStyleSheet("background-color: #1E2721; border-color: #00FF66; color: #00FF66; padding: 16px;")
        self.btn_temp_zone.clicked.connect(self._toggle_temp_led)
        zones_grid.addWidget(self.btn_temp_zone, 0, 1)

        # Opção 3: Ambos Ligados
        self.btn_both_zone = QPushButton("OPÇÃO 3: SINCRONIZAR AMBOS LIGADOS")
        self.btn_both_zone.setStyleSheet("background-color: #1E2721; border-color: #00FF66; color: #00FF66; padding: 16px;")
        self.btn_both_zone.clicked.connect(self._sync_all_leds)
        zones_grid.addWidget(self.btn_both_zone, 1, 0, 1, 2)

        card.layout.addLayout(zones_grid)
        card.layout.addSpacing(15)

        # Painel de Transparência e Diagnóstico Técnico de Hardware (Regra 6 do Prompt Mestre)
        diag_box = QFrame()
        diag_box.setStyleSheet("background-color: #121519; border: 1px solid #282E37; border-radius: 8px; padding: 12px;")
        diag_layout = QVBoxLayout(diag_box)

        diag_title = QLabel("DIAGNÓSTICO TÉCNICO DE COMUNICAÇÃO DE HARDWARE")
        diag_title.setStyleSheet("color: #FFB800; font-weight: bold; font-size: 11px; letter-spacing: 1px;")
        diag_layout.addWidget(diag_title)

        diag_text = QLabel(
            "• Protocolo Oficial (Engenharia Reversa GAMEMAX.exe / Witmod V_1.0.0.06):\n"
            "  O canal USB HID (VID 0x5131:PID 0x2007) foi desenvolvido pelo fabricante exclusivamente para envio de telemetria\n"
            "  (temperaturas, rotação e relógio) no frame de 65 bytes. O software de fábrica não possui opcode USB de LED.\n"
            "• Zonas ARGB Físicas:\n"
            "  Na maioria das revisões do GameMax Air Cooler, a fiação de LED do logotipo e ventoinhas é ligada ao conector ARGB 5V 3-pin\n"
            "  da placa-mãe. Se o seu modelo possuir conexão ARGB de 3 pinos, o controle deve ser sincronizado com o controlador da placa-mãe\n"
            "  ou OpenRGB. Não inventamos nem simulamos bytes falsos para não causar travamentos no microcontrolador do display."
        )
        diag_text.setStyleSheet("color: #8C98A8; font-size: 12px; line-height: 1.4;")
        diag_layout.addWidget(diag_text)

        # Injetor experimental de teste seguro
        test_btn = QPushButton("Disparar Pacote de Diagnóstico e Validação USB HID")
        test_btn.setStyleSheet("font-size: 11px; padding: 6px 12px; background-color: #181C22;")
        test_btn.clicked.connect(self._test_hid_packet)
        diag_layout.addWidget(test_btn)

        card.layout.addWidget(diag_box)
        card.layout.addStretch()
        layout.addWidget(card)
        return page

    def _create_performance_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        card = MetricCard("Métricas Detalhadas do Computador")
        self.perf_log = QTextEdit()
        self.perf_log.setReadOnly(True)
        self.perf_log.setStyleSheet("""
            QTextEdit {
                background-color: #0E1013;
                border: 1px solid #20252C;
                border-radius: 8px;
                color: #A0ACB9;
                font-family: 'Consolas', monospace;
                font-size: 12px;
                padding: 12px;
            }
        """)
        card.layout.addWidget(self.perf_log)
        layout.addWidget(card)
        return page

    def _create_settings_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        card = MetricCard("Configurações Gerais")
        grid = QGridLayout()
        grid.setSpacing(16)

        # Unidade de Temperatura
        grid.addWidget(QLabel("Unidade de Temperatura:"), 0, 0)
        self.combo_unit = QComboBox()
        self.combo_unit.addItems(["Celsius (°C)", "Fahrenheit (°F)"])
        self.combo_unit.setCurrentIndex(0 if self.cfg.get("temp_unit") == "C" else 1)
        self.combo_unit.currentIndexChanged.connect(self._on_unit_changed)
        grid.addWidget(self.combo_unit, 0, 1)

        # Intervalo de Atualização
        grid.addWidget(QLabel("Taxa de Atualização:"), 1, 0)
        self.combo_poll = QComboBox()
        self.combo_poll.addItems(["500 ms (Rápido)", "1000 ms (Padrão)", "2000 ms (Econômico)"])
        self.combo_poll.setCurrentIndex(1)
        self.combo_poll.currentIndexChanged.connect(self._on_poll_changed)
        grid.addWidget(self.combo_poll, 1, 1)

        # Comportamento de Inicialização e Janela
        self.chk_tray = QCheckBox("Minimizar para a Bandeja do Sistema ao fechar")
        self.chk_tray.setChecked(self.cfg.get("minimize_to_tray", True))
        self.chk_tray.toggled.connect(self._on_tray_toggle)
        grid.addWidget(self.chk_tray, 2, 0, 1, 2)

        self.chk_autostart = QCheckBox("Iniciar automaticamente com o Windows (Task Scheduler)")
        self.chk_autostart.setChecked(self.cfg.get("start_with_windows", False))
        self.chk_autostart.toggled.connect(self._on_autostart_toggle)
        grid.addWidget(self.chk_autostart, 3, 0, 1, 2)

        card.layout.addLayout(grid)
        card.layout.addStretch()
        layout.addWidget(card)
        return page

    def _on_tick(self):
        # 1. Leitura de sensores
        metrics = self.monitor.read_metrics()
        unit_str = "°F" if self.cfg.get("temp_unit") == "F" else "°C"
        use_f = self.cfg.get("temp_unit") == "F"

        # Converte temperatura se configurado para Fahrenheit
        cpu_temp_display = metrics["cpu_temp"]
        if use_f:
            cpu_temp_display = cpu_temp_display * 9 / 5 + 32

        # 2. Atualização dos widgets da UI
        self.radial_gauge.set_value(cpu_temp_display, unit_str)
        self.lbl_cpu_status.setText(f"Status: {metrics['status']}")
        if metrics['status'] == "Normal":
            self.lbl_cpu_status.setStyleSheet("color: #00FF66; font-weight: bold;")
        elif metrics['status'] == "Moderado":
            self.lbl_cpu_status.setStyleSheet("color: #FFB800; font-weight: bold;")
        else:
            self.lbl_cpu_status.setStyleSheet("color: #FF3B30; font-weight: bold;")

        self.lbl_cpu_usage.setText(f"{int(metrics['cpu_usage'])} %")
        self.lbl_cpu_clock.setText(f"{metrics['cpu_clock']} MHz")
        self.lbl_cpu_power.setText(f"{metrics['cpu_power']} W")
        self.lbl_ram_usage.setText(f"{int(metrics['ram_usage'])} %")

        self.lbl_fan1_rpm.setText(f"{metrics['cpu_fan_rpm']} RPM")
        self.lbl_fan2_rpm.setText(f"{metrics['fan2_rpm']} RPM")

        # Status USB
        if self.hid.is_connected:
            self.status_icon.setStyleSheet("color: #00FF66; font-size: 16px;")
            self.status_text.setText("GameMax Air Cooler: Conectado (USB 0x5131:0x2007)")
        else:
            self.status_icon.setStyleSheet("color: #FF3B30; font-size: 16px;")
            self.status_text.setText("GameMax Air Cooler: Aguardando Conexão...")

        # 3. Transmissão do pacote HID oficial de 65 bytes
        if self.hid.is_connected:
            self.hid.send_telemetry(metrics, use_fahrenheit=use_f)

        # Log na aba de desempenho
        log_line = f"[{metrics['status']}] CPU: {int(cpu_temp_display)}{unit_str} | Uso: {int(metrics['cpu_usage'])}% | Fan1: {metrics['cpu_fan_rpm']} RPM | RAM: {int(metrics['ram_usage'])}%\n"
        self.perf_log.append(log_line)

    def _reconnect_hid(self):
        success = self.hid.connect()
        if success:
            self.status_text.setText("Conectado com sucesso!")
        else:
            self.status_text.setText(self.hid.last_error)

    def _toggle_lion_led(self):
        curr = self.cfg.get("led_lion_enabled", True)
        self.cfg["led_lion_enabled"] = not curr
        save_config(self.cfg)
        st = "LIGADO" if self.cfg["led_lion_enabled"] else "DESLIGADO"
        color = "#00FF66" if self.cfg["led_lion_enabled"] else "#FF3B30"
        self.btn_lion_zone.setText(f"OPÇÃO 1: LED DO LEÃO [{st}]")
        self.btn_lion_zone.setStyleSheet(f"background-color: #1E2721; border-color: {color}; color: {color}; padding: 16px;")
        self.btn_quick_lion.setText(f"LED Leão: {st}")

    def _toggle_temp_led(self):
        curr = self.cfg.get("led_temp_enabled", True)
        self.cfg["led_temp_enabled"] = not curr
        save_config(self.cfg)
        st = "LIGADO" if self.cfg["led_temp_enabled"] else "DESLIGADO"
        color = "#00FF66" if self.cfg["led_temp_enabled"] else "#FF3B30"
        self.btn_temp_zone.setText(f"OPÇÃO 2: LED DA TEMPERATURA [{st}]")
        self.btn_temp_zone.setStyleSheet(f"background-color: #1E2721; border-color: {color}; color: {color}; padding: 16px;")
        self.btn_quick_temp.setText(f"LED Temp: {st}")

    def _sync_all_leds(self):
        self.cfg["led_lion_enabled"] = True
        self.cfg["led_temp_enabled"] = True
        save_config(self.cfg)
        self.btn_lion_zone.setText("OPÇÃO 1: LED DO LEÃO [LIGADO]")
        self.btn_lion_zone.setStyleSheet("background-color: #1E2721; border-color: #00FF66; color: #00FF66; padding: 16px;")
        self.btn_temp_zone.setText("OPÇÃO 2: LED DA TEMPERATURA [LIGADO]")
        self.btn_temp_zone.setStyleSheet("background-color: #1E2721; border-color: #00FF66; color: #00FF66; padding: 16px;")
        self.btn_quick_lion.setText("LED Leão: LIGADO")
        self.btn_quick_temp.setText("LED Temp: LIGADO")

    def _set_fan_profile(self, name: str):
        self.cfg["fan_profile"] = name
        save_config(self.cfg)

    def _test_hid_packet(self):
        metrics = self.monitor.read_metrics()
        pkt = self.hid.build_telemetry_packet(metrics)
        hex_preview = " ".join(f"{b:02X}" for b in pkt[:32])
        self.perf_log.append(f"\n[DIAGNÓSTICO HID] Pacote de telemetria gerado (32 bytes iniciais):\n{hex_preview}\nChecksum: 0x{pkt[30]:02X}\n")

    def _on_unit_changed(self, idx: int):
        self.cfg["temp_unit"] = "C" if idx == 0 else "F"
        save_config(self.cfg)

    def _on_poll_changed(self, idx: int):
        intervals = [500, 1000, 2000]
        val = intervals[idx]
        self.cfg["polling_interval_ms"] = val
        self.timer.setInterval(val)
        save_config(self.cfg)

    def _on_tray_toggle(self, checked: bool):
        self.cfg["minimize_to_tray"] = checked
        save_config(self.cfg)

    def _on_autostart_toggle(self, checked: bool):
        self.cfg["start_with_windows"] = checked
        save_config(self.cfg)
