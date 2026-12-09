"""
Точка входа приложения справочника номеров операторов связи.
Аналог VBA-макросов: Module1.bas (importBD, getInfo)
"""

import sys
import os
from pathlib import Path

from PySide6.QtWidgets import QApplication

from data_loader import DataLoader
from main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # Кроссплатформенный стиль

    # Определяем путь к папке с CSV
    script_dir = Path(__file__).parent.resolve()
    cods_dir = script_dir / 'cods'

    if not cods_dir.exists():
        print(f'Ошибка: папка с справочником не найдена: {cods_dir}')
        sys.exit(1)

    # Загружаем данные
    loader = DataLoader(str(cods_dir))
    stats = loader.get_stats()
    print(f'Загружено файлов: {len(stats)}')
    for prefix, info in stats.items():
        print(f'  {info["file"]}: {info["count"]} записей, '
              f'операторы: {", ".join(info["operators"][:3])}...')

    # Создаём и показываем окно
    window = MainWindow(loader)
    window.show()

    sys.exit(app.exec())


if __name__ == '__main__':
    main()
