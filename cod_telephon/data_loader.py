"""
Загрузчик справочных данных операторов связи из CSV файлов.
Аналог VBA-модулей: libModule.bas, Module1.bas, Public_sub.bas
"""

import csv
import os
from dataclasses import dataclass
# from typing import Optional


@dataclass
class PhoneRecord:
    """Запись справочника номеров."""
    abc_def: str          # АВС/DEF (301, 401, 800, 900, 901)
    start_num: int        # От
    end_num: int          # До
    capacity: int         # Емкость
    operator: str         # Оператор
    region: str           # Регион
    territory_gar: str    # Территория ГАР
    inn: str              # ИНН

    @property
    def start_full(self) -> int:
        """Полный 10-значный номер начала диапазона: АВС/DEF * 10^7 + От."""
        return int(self.abc_def) * 10_000_000 + self.start_num

    @property
    def end_full(self) -> int:
        """Полный 10-значный номер конца диапазона: АВС/DEF * 10^7 + До."""
        return int(self.abc_def) * 10_000_000 + self.end_num
    
class DataLoader:
    """Загрузка и поиск по CSV-справочникам номеров."""

    # Маппинг первой цифры номера -> файл
    FILE_MAP = {
        '3': 'ABC-3xx.csv',
        '4': 'ABC-4xx.csv',
        '8': 'ABC-8xx.csv',
        '9': 'DEF-9xx.csv',
    }

    def __init__(self, cods_dir: str):
        self.cods_dir = cods_dir
        self.records: dict[str, list[PhoneRecord]] = {}
        self._load_all()

    def _load_all(self):
        """Загружает все CSV файлы."""
        for prefix, filename in self.FILE_MAP.items():
            filepath = os.path.join(self.cods_dir, filename)
            if os.path.exists(filepath):
                self.records[prefix] = self._load_csv(filepath)

    def _load_csv(self, filepath: str) -> list[PhoneRecord]:
        """Парсит CSV файл с кодировкой UTF-8 (с BOM)."""
        records = []
        with open(filepath, 'r', encoding='utf-8-sig', newline='') as f:
            reader = csv.reader(f, delimiter=';')
            header = next(reader)  # пропускаем заголовок
            for row in reader:
                if len(row) < 8:
                    continue
                try:
                    record = PhoneRecord(
                        abc_def=row[0].strip(),
                        start_num=int(row[1].strip()),
                        end_num=int(row[2].strip()),
                        capacity=int(row[3].strip()),
                        operator=row[4].strip(),
                        region=row[5].strip(),
                        territory_gar=row[6].strip(),
                        inn=row[7].strip(),
                    )
                    records.append(record)
                except (ValueError, IndexError):
                    continue
        return records

    def lookup(self, phone: str) -> list[PhoneRecord]:
        """
        Ищет информацию по номеру телефона.
        phone - номер в виде строки (например '9051234567' или '8(905)123-45-67')
        Возвращает список найденных записей.
        """
        # Извлекаем только цифры
        digits = ''.join(c for c in phone if c.isdigit())

        if len(digits) == 0:
            return []

    # Нормализуем к 10-значному национальному номеру (без кода страны 7/8)
        if len(digits) == 11 and digits.startswith('8'):
            # 8XXXXXXXXXX -> 7XXXXXXXXXX -> XXXXXXXXXX
            national = digits[1:]
        elif len(digits) == 11 and digits.startswith('7'):
            # 7XXXXXXXXXX -> XXXXXXXXXX
            national = digits[1:]
        elif len(digits) == 10:
            national = digits
        else:
            return []

        number = int(national)

        # Определяем файл по первой цифре национального номера
        first_digit = national[0]
        if first_digit not in self.records:
            return []

        results = []
        for record in self.records[first_digit]:
            if record.start_full <= number <= record.end_full:
                results.append(record)
        return results        


    def get_all_operators(self) -> list[str]:
        """Возвращает список всех уникальных операторов."""
        operators = set()
        for records in self.records.values():
            for r in records:
                operators.add(r.operator)
        return sorted(operators)

    def get_stats(self) -> dict:
        """Возвращает статистику по справочнику."""
        stats = {}
        for prefix, records in self.records.items():
            stats[prefix] = {
                'file': self.FILE_MAP[prefix],
                'count': len(records),
                'operators': sorted(set(r.operator for r in records)),
            }
        return stats
