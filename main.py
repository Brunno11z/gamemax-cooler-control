"""
GameMax Air Cooler Control — Ponto de Entrada da Aplicação
Suporta inicialização limpa, ícone de bandeja (System Tray) e encerramento seguro.
"""

import sys
import os
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor
from PySide6.QtCore import Qt

from main_window import MainWindow


def create_tray_icon() -> QIcon:
    """Cria um ícone vetorial nítido de bandeja com o verde neon GameMax."""
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    
    # Círculo externo
    painter.setBrush(QColor("#121519"))
    painter.setPen(QColor("#00FF66"))
    painter.drawEllipse(2, 2, 28, 28)
    
    # Ponto central verde neon
    painter.setBrush(QColor("#00FF66"))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(10, 10, 12, 12)
    painter.end()
    
    return QIcon(pixmap)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("GameMax Air Cooler Control")
    app.setOrganizationName("GameMax")
    app.setQuitOnLastWindowClosed(False)

    window = MainWindow()
    icon = create_tray_icon()
    window.setWindowIcon(icon)

    # Configuração do Tray Icon
    tray = QSystemTrayIcon(icon, app)
    tray.setToolTip("GameMax Air Cooler Control")

    menu = QMenu()
    act_show = menu.addAction("Abrir Painel")
    act_show.triggered.connect(window.showNormal)
    menu.addSeparator()
    act_quit = menu.addAction("Sair")
    
    def on_quit():
        window.hid.disconnect()
        app.quit()

    act_quit.triggered.connect(on_quit)
    tray.setContextMenu(menu)
    tray.activated.connect(lambda reason: window.showNormal() if reason == QSystemTrayIcon.Trigger else None)
    tray.show()

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
