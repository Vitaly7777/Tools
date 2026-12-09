"""
Главное окно приложения справочника номеров операторов связи.
PySide6 GUI - аналог Excel-формы из VBA.
"""

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QStatusBar, QGroupBox, QGridLayout, QMessageBox, QHeaderView,
)
from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QFont

from data_loader import DataLoader, PhoneRecord


class MainWindow(QMainWindow):
    """Главное окно приложения."""

    COLUMN_HEADERS = [
        'АВС/DEF', 'От', 'До', 'Емкость', 'Оператор', 'Регион', 'Территория ГАР', 'ИНН'
    ]

    def __init__(self, data_loader: DataLoader):
        super().__init__()
        self.data_loader = data_loader
        self.setWindowTitle('Справочник номеров операторов связи')
        self.resize(1000, 150)
        self._init_ui()
        self._load_stats()

    def _init_ui(self):
        """Инициализация интерфейса."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)

        # --- Группа поиска ---
        search_group = QGroupBox('Поиск по номеру телефона')
        search_layout = QGridLayout()

        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText('Введите номер, например: 9051234567')
        self.phone_input.setFont(QFont('Consolas', 12))
        self.phone_input.returnPressed.connect(self._on_search)

        search_btn = QPushButton('Найти')
        search_btn.setFont(QFont('Arial', 11, QFont.Weight.Bold))
        search_btn.clicked.connect(self._on_search)

        clear_btn = QPushButton('Очистить')
        clear_btn.setFont(QFont('Arial', 11))
        clear_btn.clicked.connect(self._on_clear)

        search_layout.addWidget(QLabel('Номер:'), 0, 0)
        search_layout.addWidget(self.phone_input, 0, 1, 1, 2)
        search_layout.addWidget(search_btn, 0, 3)
        search_layout.addWidget(clear_btn, 0, 4)

        search_group.setLayout(search_layout)
        main_layout.addWidget(search_group)

        # --- Таблица результатов ---
        self.table = QTableWidget()
        self.table.setColumnCount(len(self.COLUMN_HEADERS))
        self.table.setHorizontalHeaderLabels(self.COLUMN_HEADERS)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)

        main_layout.addWidget(self.table)

        # --- Статус бар ---
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_label = QLabel()
        self.status_bar.addPermanentWidget(self.status_label)

    def _load_stats(self):
        """Загружает статистику в статус-бар."""
        stats = self.data_loader.get_stats()
        total = sum(s['count'] for s in stats.values())
        operators = self.data_loader.get_all_operators()
        self.status_label.setText(
            f'Записей: {total} | Операторов: {len(operators)} | '
            f'Файлов: {len(stats)}'
        )

    @Slot()
    def _on_search(self):
        """Обработка поиска."""
        phone = self.phone_input.text().strip()
        if not phone:
            QMessageBox.warning(self, 'Внимание', 'Введите номер телефона')
            return

        results = self.data_loader.lookup(phone)
        self._display_results(results, phone)

    @Slot()
    def _on_clear(self):
        """Очистка результатов."""
        self.phone_input.clear()
        self._display_results([], '')
        self.status_label.setText('')

    def _display_results(self, results: list[PhoneRecord], phone: str):
        """Отображает результаты в таблице."""
        self.table.setRowCount(0)

        if not results:
            self.table.setRowCount(1)
            for col, header in enumerate(self.COLUMN_HEADERS):
                self.table.setItem(0, col, QTableWidgetItem('—'))
            self.status_label.setText(f'По номеру "{phone}" ничего не найдено')
            return

        self.table.setRowCount(len(results))
        for row_idx, record in enumerate(results):
            items = [
                record.abc_def,
                str(record.start_num),
                str(record.end_num),
                str(record.capacity),
                record.operator,
                record.region,
                record.territory_gar,
                record.inn,
            ]
            for col_idx, text in enumerate(items):
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if col_idx < 4 else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row_idx, col_idx, item)

        self.status_label.setText(
            f'По номеру "{phone}" найдено записей: {len(results)}'
        )
