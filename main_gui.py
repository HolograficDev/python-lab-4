"""
GUI лабораторной работы №4 (вариант 6) на PySide6.
Вкладки (QTabWidget): Задание 1, Задание 2, Задание 3, Well-done.

Запуск: python main_gui.py
"""

from __future__ import annotations

import sys

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from generators import (
    HEAVY_ROUNDS,
    benchmark,
    circle_areas,
    first_n,
    only_two_digit,
    parse_int_line,
    random_emails,
)


def make_output() -> QTextEdit:
    out = QTextEdit()
    out.setReadOnly(True)
    return out


class Task1Tab(QWidget):
    """Задание 1: площади кругов."""

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Генератор площадей кругов S = π·r² для радиусов r от R мин. "
            "до R макс. (шаг 1).\nВыводятся первые N значений с точностью "
            "до сотых."))

        row = QHBoxLayout()
        self.r_min = QSpinBox(); self.r_min.setRange(-1000, 100000); self.r_min.setValue(10)
        self.r_max = QSpinBox(); self.r_max.setRange(-1000, 100000); self.r_max.setValue(100)
        self.count = QSpinBox(); self.count.setRange(1, 10000); self.count.setValue(5)
        for text, widget in (("R мин.:", self.r_min), ("R макс.:", self.r_max),
                             ("Первых N:", self.count)):
            row.addWidget(QLabel(text))
            row.addWidget(widget)
        button = QPushButton("Вычислить")
        button.clicked.connect(self.run)
        row.addWidget(button)
        row.addStretch()
        layout.addLayout(row)

        self.out = make_output()
        layout.addWidget(self.out)

    def run(self) -> None:
        try:
            r0 = self.r_min.value()
            areas = first_n(circle_areas(r0, self.r_max.value()), self.count.value())
            self.out.setPlainText(
                "\n".join(f"r = {r0 + i}:  S = {s:.2f}" for i, s in enumerate(areas)))
        except (ValueError, TypeError) as err:
            QMessageBox.warning(self, "Ошибка", str(err))


class Task2Tab(QWidget):
    """Задание 2: случайные e-mail адреса."""

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Бесконечный генератор адресов вида xxxxxxxx@mail.ru.\n"
            "Выводятся первые N адресов."))

        row = QHBoxLayout()
        self.count = QSpinBox(); self.count.setRange(1, 10000); self.count.setValue(7)
        row.addWidget(QLabel("Первых N:"))
        row.addWidget(self.count)
        button = QPushButton("Сгенерировать")
        button.clicked.connect(self.run)
        row.addWidget(button)
        row.addStretch()
        layout.addLayout(row)

        self.out = make_output()
        layout.addWidget(self.out)

    def run(self) -> None:
        try:
            self.out.setPlainText("\n".join(first_n(random_emails(), self.count.value())))
        except (ValueError, TypeError) as err:
            QMessageBox.warning(self, "Ошибка", str(err))


class Task3Tab(QWidget):
    """Задание 3: двузначные числа через filter."""

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Введите целые числа через пробел. Останутся только двузначные "
            "(функция filter)."))

        self.line = QLineEdit("5 12 -45 100 99 7 0 10 345")
        layout.addWidget(self.line)
        button = QPushButton("Отфильтровать")
        button.clicked.connect(self.run)
        layout.addWidget(button)

        self.out = make_output()
        layout.addWidget(self.out)

    def run(self) -> None:
        try:
            result = list(only_two_digit(parse_int_line(self.line.text())))
        except (ValueError, TypeError) as err:
            QMessageBox.warning(self, "Ошибка ввода", str(err))
            return
        self.out.setPlainText(
            " ".join(map(str, result)) if result else "Двузначных чисел нет")


class BenchmarkWorker(QThread):
    """Бенчмарк в отдельном потоке, чтобы окно не «зависало»."""

    finished_ok = Signal(dict)
    failed = Signal(str)

    def __init__(self, total: int, workers: int, rounds: int) -> None:
        super().__init__()
        self.total = total
        self.workers = workers
        self.rounds = rounds

    def run(self) -> None:
        try:
            self.finished_ok.emit(benchmark(self.total, self.workers, self.rounds))
        except Exception as err:  # noqa: BLE001 - показываем любую ошибку в окне
            self.failed.emit(str(err))


class BenchmarkTab(QWidget):
    """Well-done: последовательная и параллельная генерация."""

    def __init__(self) -> None:
        super().__init__()
        self.worker: BenchmarkWorker | None = None
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Сравнение времени генерации адресов: последовательно, "
            "потоками и процессами (медиана трёх замеров).\n"
            f"Раундов SHA-256 = 0 - обычная генерация; для сценария с нагрузкой "
            f"попробуйте {HEAVY_ROUNDS} и меньше адресов."))

        row = QHBoxLayout()
        self.total = QSpinBox(); self.total.setRange(1000, 5_000_000)
        self.total.setSingleStep(100_000); self.total.setValue(1_000_000)
        self.workers = QSpinBox(); self.workers.setRange(1, 64); self.workers.setValue(2)
        self.rounds = QSpinBox(); self.rounds.setRange(0, 256); self.rounds.setValue(0)
        row.addWidget(QLabel("Адресов:"))
        row.addWidget(self.total)
        row.addWidget(QLabel("Исполнителей:"))
        row.addWidget(self.workers)
        row.addWidget(QLabel("Раундов SHA-256:"))
        row.addWidget(self.rounds)
        self.button = QPushButton("Запустить тест")
        self.button.clicked.connect(self.run)
        row.addWidget(self.button)
        row.addStretch()
        layout.addLayout(row)

        self.out = make_output()
        layout.addWidget(self.out)

    def run(self) -> None:
        self.button.setEnabled(False)
        self.out.setPlainText("Выполняется…")
        self.worker = BenchmarkWorker(self.total.value(), self.workers.value(), self.rounds.value())
        self.worker.finished_ok.connect(self.show_result)
        self.worker.failed.connect(self.show_error)
        self.worker.start()

    def show_result(self, s: dict) -> None:
        self.button.setEnabled(True)
        self.out.setPlainText(
            f"Адресов: {s['total']}, раундов SHA-256: {s['rounds']}, "
            f"исполнителей: {s['workers']}\n\n"
            f"Последовательно: {s['sequential_sec']} с\n"
            f"Потоки:          {s['threads_sec']} с (ускорение {s['threads_speedup']}x)\n"
            f"Процессы:        {s['processes_sec']} с (ускорение {s['processes_speedup']}x)\n\n"
            f"Результаты режимов совпадают: {'да' if s['consistent'] else 'НЕТ'}")

    def show_error(self, message: str) -> None:
        self.button.setEnabled(True)
        self.out.clear()
        QMessageBox.critical(self, "Ошибка", message)


class MainWindow(QTabWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Лабораторная работа №4. Вариант 6")
        self.resize(720, 480)
        self.addTab(Task1Tab(), "Задание 1")
        self.addTab(Task2Tab(), "Задание 2")
        self.addTab(Task3Tab(), "Задание 3")
        self.addTab(BenchmarkTab(), "Well-done")


def main() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
