import sys
from pathlib import Path

from PySide6.QtCore import (
    Qt, QObject, Signal, Slot, QThread, QTimer, QElapsedTimer
)
from PySide6.QtWidgets import (
    QApplication, QDialog, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QListWidget, QWidget,
    QTextBrowser, QMessageBox, QSizePolicy
)
from PySide6.QtGui import QFont, QGuiApplication, QKeySequence, QShortcut


README_FILE = Path(__file__).with_name("readme.md")


class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("О программе")
        self.resize(780, 560)
        self.setWindowFlags(
            Qt.Window
            | Qt.WindowStaysOnTopHint
            | Qt.WindowCloseButtonHint
            | Qt.WindowMaximizeButtonHint
        )

        layout = QVBoxLayout(self)

        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(True)
        self.browser.setFont(QFont("Segoe UI", 10))
        self.browser.document().setDefaultStyleSheet("""
            h1 { font-size: 22px; color: #1f4e79; margin-top: 12px; }
            h2 { font-size: 18px; color: #2e75b6; margin-top: 10px; }
            h3 { font-size: 15px; color: #2e75b6; }
            p  { line-height: 1.4; }
            code { background-color: #f3f3f3; font-family: Consolas, monospace; }
            pre  { background-color: #f3f3f3; padding: 8px; }
            a { color: #0563c1; }
        """)
        layout.addWidget(self.browser)

        close_btn = QPushButton("Закрыть")
        close_btn.setAutoDefault(False)
        close_btn.setDefault(False)
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn, alignment=Qt.AlignRight)

        self._load_readme()

    def _load_readme(self):
        if not README_FILE.exists():
            self.browser.setPlainText(f"Файл справки не найден:\n{README_FILE}")
            return
        try:
            text = README_FILE.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = README_FILE.read_text(encoding="cp1251")
        except Exception as exc:
            self.browser.setPlainText(f"Не удалось прочитать справку:\n{exc}")
            return
        self.browser.setMarkdown(text)


class Stopwatch(QDialog):
    def __init__(self, parent=None):
        if not isinstance(parent, QWidget):
            parent = None
        super().__init__(parent)

        self.setWindowTitle("Секундомер")
        self.setMinimumSize(340, 300)
        self.setWindowFlags(
            Qt.Window
            | Qt.WindowStaysOnTopHint
            | Qt.WindowCloseButtonHint
            | Qt.WindowMinimizeButtonHint
            | Qt.WindowMaximizeButtonHint
        )
        self.setWindowModality(Qt.NonModal)

        self.elapsed_ms = 0
        self.running = False
        self.lap_count = 0
        self.timer_interval = 100
        self._help_dialog = None

        self.clock = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.setInterval(self.timer_interval)
        self.timer.timeout.connect(self.update_time)

        self.init_ui()
        self._setup_shortcuts()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(4)
        layout.setContentsMargins(8, 4, 8, 8)

        header_layout = QHBoxLayout()
        header_layout.addStretch()
        self.help_button = QPushButton("?")
        self.help_button.setToolTip("О программе (F1)")
        self.help_button.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.help_button.setAutoDefault(False)
        self.help_button.setDefault(False)
        self.help_button.setFocusPolicy(Qt.NoFocus)
        self.help_button.setStyleSheet(
            "QPushButton { "
            "border-radius: 14px; "
            "min-width: 28px; "
            "min-height: 28px; "
            "max-width: 28px; "
            "max-height: 28px; "
            "font-size: 16px; "
            "font-weight: bold; "
            # "background-color: #2196F3; "
            "color: black; "
            "border: 2px solid white; "
            "}"
            # "QPushButton:hover { "
            # "background-color: #1976D2; "
            # "}"
            # "QPushButton:pressed { "
            # "background-color: #0D47A1; "
            "}"
        )
        self.help_button.clicked.connect(self.on_help_clicked)
        header_layout.addWidget(self.help_button)
        layout.addLayout(header_layout)

        self.time_label = QLabel("00:00:00.0")
        self.time_label.setAlignment(Qt.AlignCenter)
        self.time_label.setFont(QFont("Consolas", 24, QFont.Bold))
        layout.addWidget(self.time_label)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)

        self.start_button = QPushButton("Старт")
        self.start_button.setToolTip("Старт / Стоп (S)")
        self.start_button.setAutoDefault(False)
        self.start_button.setDefault(False)
        self.start_button.setStyleSheet(
            "QPushButton { padding: 4px 10px; font-size: 12px; min-width: 70px; }"
        )
        btn_layout.addWidget(self.start_button)

        self.lap_button = QPushButton("Этап")
        self.lap_button.setToolTip("Записать этап (L)")
        self.lap_button.setEnabled(False)
        self.lap_button.setAutoDefault(False)
        self.lap_button.setDefault(False)
        self.lap_button.setStyleSheet(
            "QPushButton { padding: 4px 10px; font-size: 12px; min-width: 70px; }"
        )
        btn_layout.addWidget(self.lap_button)

        self.reset_button = QPushButton("Сброс")
        self.reset_button.setToolTip("Сброс (R)")
        self.reset_button.setAutoDefault(False)
        self.reset_button.setDefault(False)
        self.reset_button.setStyleSheet(
            "QPushButton { padding: 4px 10px; font-size: 12px; min-width: 70px; }"
        )
        btn_layout.addWidget(self.reset_button)

        self.copy_button = QPushButton("Копировать")
        self.copy_button.setEnabled(False)
        self.copy_button.setAutoDefault(False)
        self.copy_button.setDefault(False)
        self.copy_button.setStyleSheet(
            "QPushButton { padding: 4px 10px; font-size: 12px; min-width: 70px; }"
        )
        btn_layout.addWidget(self.copy_button)

        self.start_button.clicked.connect(self.start_stop)
        self.lap_button.clicked.connect(self.lap)
        self.reset_button.clicked.connect(self.reset)
        self.copy_button.clicked.connect(self.copy_laps)

        layout.addLayout(btn_layout)

        self.lap_list = QListWidget()
        layout.addWidget(self.lap_list)

        self.start_button.setFocus()

    def _setup_shortcuts(self):
        # Горячие клавиши на окне, а не на кнопках:
        # иначе после первого нажатия фокус «съедает» повторный S / Пробел.
        self.shortcut_start = QShortcut(QKeySequence(Qt.Key_S), self)
        self.shortcut_start.setContext(Qt.WindowShortcut)
        self.shortcut_start.setAutoRepeat(False)
        self.shortcut_start.activated.connect(self.start_stop)

        self.shortcut_lap = QShortcut(QKeySequence(Qt.Key_L), self)
        self.shortcut_lap.setContext(Qt.WindowShortcut)
        self.shortcut_lap.setAutoRepeat(False)
        self.shortcut_lap.activated.connect(self.lap)

        self.shortcut_reset = QShortcut(QKeySequence(Qt.Key_R), self)
        self.shortcut_reset.setContext(Qt.WindowShortcut)
        self.shortcut_reset.setAutoRepeat(False)
        self.shortcut_reset.activated.connect(self.reset)

        self.shortcut_help = QShortcut(QKeySequence(Qt.Key_F1), self)
        self.shortcut_help.setContext(Qt.WindowShortcut)
        self.shortcut_help.activated.connect(self.on_help_clicked)

    def show_and_activate(self):
        self.show()
        self.setWindowState(self.windowState() & ~Qt.WindowMinimized)
        self.raise_()
        self.activateWindow()
        self.start_button.setFocus()

    def on_help_clicked(self):
        if not README_FILE.exists():
            QMessageBox.warning(
                self,
                "О программе",
                f"Файл не найден:\n{README_FILE}",
            )
            return
        if self._help_dialog is None:
            self._help_dialog = HelpDialog(self)
            self._help_dialog.finished.connect(
                lambda: setattr(self, "_help_dialog", None)
            )
        self._help_dialog.show()
        self._help_dialog.raise_()
        self._help_dialog.activateWindow()

    def current_elapsed_ms(self):
        if self.running:
            return self.elapsed_ms + self.clock.elapsed()
        return self.elapsed_ms

    def start_stop(self):
        if self.running:
            self.elapsed_ms += self.clock.elapsed()
            self.timer.stop()
            # Автоматически добавляем этап при остановке
            self.lap_count += 1
            lap_text = f"Этап {self.lap_count}: {self.format_time(self.elapsed_ms)}"
            self.lap_list.insertItem(0, lap_text)
            self.copy_button.setEnabled(True)
            self.start_button.setText("Старт")
            self.lap_button.setEnabled(False)
        else:
            self.clock.restart()
            self.timer.start()
            self.start_button.setText("Стоп")
            self.lap_button.setEnabled(True)
        self.running = not self.running
        self.time_label.setText(self.format_time(self.current_elapsed_ms()))

    def reset(self):
        self.timer.stop()
        self.elapsed_ms = 0
        self.lap_count = 0
        self.running = False
        self.time_label.setText("00:00:00.0")
        self.start_button.setText("Старт")
        self.lap_button.setEnabled(False)
        self.copy_button.setEnabled(False)
        self.lap_list.clear()

    def format_time(self, ms):
        hours = ms // 3600000
        minutes = (ms % 3600000) // 60000
        seconds = (ms % 60000) // 1000
        tenths = (ms // 100) % 10
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{tenths}"

    def update_time(self):
        self.time_label.setText(self.format_time(self.current_elapsed_ms()))

    def lap(self):
        elapsed = self.current_elapsed_ms()
        if elapsed <= 0:
            return
        self.lap_count += 1
        lap_text = f"Этап {self.lap_count}: {self.format_time(elapsed)}"
        self.lap_list.insertItem(0, lap_text)
        self.copy_button.setEnabled(True)

    def copy_laps(self):
        items = [
            self.lap_list.item(i).text()
            for i in range(self.lap_list.count())
        ]
        if not items:
            return
        QGuiApplication.clipboard().setText("\n".join(items))

    def closeEvent(self, event):
        self.timer.stop()
        if self.running:
            self.elapsed_ms += self.clock.elapsed()
            self.running = False
            self.start_button.setText("Старт")
            self.lap_button.setEnabled(False)
        super().closeEvent(event)


class StopWatchLauncher(QObject):
    _open_requested = Signal()

    def __init__(self):
        super().__init__()
        self._window = None
        self._open_requested.connect(self._open_on_gui_thread, Qt.QueuedConnection)

    def request_open(self):
        app = QApplication.instance()
        if app is None:
            raise RuntimeError("QApplication ещё не создан в основном UI")

        if self.thread() is not app.thread():
            self.moveToThread(app.thread())

        if QThread.currentThread() is app.thread():
            self._open_on_gui_thread()
        else:
            self._open_requested.emit()

    @Slot()
    def _open_on_gui_thread(self):
        if self._window is None:
            self._window = Stopwatch()
            self._window.finished.connect(self._on_closed)

        self._window.show_and_activate()
        QTimer.singleShot(0, self._window.show_and_activate)

    @Slot()
    def _on_closed(self):
        self._window = None


_launcher = None


def open_stopwatch():
    """Безопасно вызывать из GeneratedScript / другого потока."""
    global _launcher
    app = QApplication.instance()
    if app is None:
        raise RuntimeError("QApplication ещё не создан в основном UI")

    if _launcher is None:
        _launcher = StopWatchLauncher()
        _launcher.moveToThread(app.thread())

    _launcher.request_open()


if __name__ == "__main__":
    app = QApplication.instance() or QApplication(sys.argv)
    open_stopwatch()
    sys.exit(app.exec())
