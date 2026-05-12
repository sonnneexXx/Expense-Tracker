#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import os
from datetime import datetime
from typing import List, Dict, Optional
from collections import deque
import sys

class Expense:
    """Модель данных расхода"""

    def __init__(self, expense_id: int, amount: float, category: str, date: str):
        self.id = expense_id
        self.amount = amount
        self.category = category
        self.date = date  # Формат: YYYY-MM-DD
        self.created_at = datetime.now().isoformat()

    def to_dict(self) -> dict:
        """Конвертация в словарь для JSON"""
        return {
            "id": self.id,
            "amount": self.amount,
            "category": self.category,
            "date": self.date,
            "created_at": self.created_at
        }

    @classmethod
    def from_dict(cls, data: dict):
        """Создание объекта из словаря"""
        expense = cls(
            data["id"],
            data["amount"],
            data["category"],
            data["date"]
        )
        expense.created_at = data.get("created_at", datetime.now().isoformat())
        return expense

    def __str__(self) -> str:
        return f"ID: {self.id:3} | {self.date} | {self.category:12} | {self.amount:8.2f} ₽"


class ExpenseTracker:
    """Основной класс приложения"""

    def __init__(self, data_file: str = "data/expenses.json"):
        self.data_file = data_file
        self.expenses: List[Expense] = []  # Список для хранения всех расходов
        self.last_added: deque = deque(maxlen=10)  # Очередь последних добавленных
        self.deleted_stack: List[Expense] = []  # Стек для отмены удаления
        self.next_id = 1
        self.load_data()

    def load_data(self):
        """Загрузка данных из JSON файла"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.expenses = [Expense.from_dict(item) for item in data]
                    if self.expenses:
                        self.next_id = max(e.id for e in self.expenses) + 1
                    print(f"✅ Загружено {len(self.expenses)} записей")
            except Exception as e:
                print(f"⚠️ Ошибка загрузки данных: {e}")
                self.expenses = []
        else:
            print("📭 Файл данных не найден, создан новый")
            self.expenses = []

    def save_data(self):
        """Сохранение данных в JSON файл"""
        try:
            # Создаём директорию если её нет
            os.makedirs(os.path.dirname(self.data_file), exist_ok=True)

            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump([exp.to_dict() for exp in self.expenses], f,
                         indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"⚠️ Ошибка сохранения данных: {e}")
            return False

    def validate_amount(self, amount_str: str) -> Optional[float]:
        """Проверка корректности суммы"""
        try:
            amount = float(amount_str)
            if amount <= 0:
                print("❌ Ошибка: Сумма должна быть положительной!")
                return None
            if amount > 1_000_000:
                print("❌ Ошибка: Слишком большая сумма (максимум 1,000,000)!")
                return None
            return round(amount, 2)
        except ValueError:
            print("❌ Ошибка: Введите корректное число!")
            return None

    def validate_date(self, date_str: str) -> Optional[str]:
        """Проверка корректности даты"""
        # Если пустая строка, используем сегодняшнюю дату
        if not date_str.strip():
            return datetime.now().strftime("%Y-%m-%d")

        try:
            date_obj = datetime.strptime(date_str, "%Y-%m-%d")
            if date_obj > datetime.now():
                print("⚠️ Предупреждение: Дата в будущем!")
            return date_str
        except ValueError:
            print("❌ Ошибка: Неверный формат даты! Используйте ГГГГ-ММ-ДД")
            return None

    def add_expense(self, amount: float, category: str, date: str):
        """Добавление нового расхода"""
        expense = Expense(self.next_id, amount, category, date)
        self.expenses.append(expense)
        self.last_added.append(expense)
        self.next_id += 1

        if self.save_data():
            print(f"✅ Расход успешно добавлен! (ID: {expense.id})")
            return True
        return False

    def view_all(self):
        """Просмотр всех расходов"""
        if not self.expenses:
            print("\n📭 Нет записей о расходах.")
            return

        print("\n" + "="*60)
        print("📊 ВСЕ РАСХОДЫ")
        print("="*60)
        print(f"{'ID':3} | {'Дата':10} | {'Категория':12} | {'Сумма':>8}")
        print("-"*60)

        total = 0
        for expense in sorted(self.expenses, key=lambda x: x.date, reverse=True):
            print(expense)
            total += expense.amount

        print("-"*60)
        print(f"💰 ОБЩАЯ СУММА: {total:>8.2f} ₽")
        print(f"📊 КОЛИЧЕСТВО: {len(self.expenses)}")

    def delete_expense(self, expense_id: int) -> bool:
        """Удаление расхода по ID"""
        for i, expense in enumerate(self.expenses):
            if expense.id == expense_id:
                self.deleted_stack.append(expense)  # Сохраняем в стек для отмены
                del self.expenses[i]
                if self.save_data():
                    print(f"🗑️ Расход ID {expense_id} удалён")
                    return True
                return False
        print(f"❌ Расход с ID {expense_id} не найден!")
        return False

    def undo_delete(self) -> bool:
        """Отмена последнего удаления"""
        if not self.deleted_stack:
            print("❌ Нет операций для отмены!")
            return False

        restored = self.deleted_stack.pop()
        self.expenses.append(restored)
        self.expenses.sort(key=lambda x: x.id)
        if self.save_data():
            print(f"✅ Восстановлен расход ID {restored.id}")
            return True
        return False

    def filter_by_category(self, category: str):
        """Фильтрация по категории"""
        filtered = [e for e in self.expenses
                   if e.category.lower() == category.lower()]

        if not filtered:
            print(f"❌ Не найдено расходов в категории '{category}'")
            return

        print(f"\n🔍 РАСХОДЫ В КАТЕГОРИИ: {category}")
        print("-"*50)
        total = sum(e.amount for e in filtered)
        for expense in filtered:
            print(expense)
        print("-"*50)
        print(f"💰 Сумма: {total:.2f} ₽")

    def filter_by_date_range(self, start_date: str, end_date: str):
        """Фильтрация по диапазону дат"""
        filtered = [e for e in self.expenses
                   if start_date <= e.date <= end_date]

        if not filtered:
            print(f"❌ Не найдено расходов за период {start_date} - {end_date}")
            return

        print(f"\n🔍 РАСХОДЫ ЗА ПЕРИОД: {start_date} - {end_date}")
        print("-"*50)
        total = sum(e.amount for e in filtered)
        for expense in filtered:
            print(expense)
        print("-"*50)
        print(f"💰 Сумма: {total:.2f} ₽")

    def total_for_period(self, start_date: str, end_date: str):
        """Подсчёт суммы расходов за период"""
        total = sum(e.amount for e in self.expenses
                   if start_date <= e.date <= end_date)
        print(f"\n💰 Сумма расходов за период {start_date} - {end_date}: {total:.2f} ₽")
        return total

    def get_categories(self) -> List[str]:
        """Получение списка уникальных категорий"""
        return list(set(e.category for e in self.expenses))

    def show_summary(self):
        """Показать сводку по категориям"""
        if not self.expenses:
            print("\n📭 Нет данных для анализа")
            return

        from collections import defaultdict
        summary = defaultdict(float)
        counts = defaultdict(int)

        for expense in self.expenses:
            summary[expense.category] += expense.amount
            counts[expense.category] += 1

        print("\n" + "="*50)
        print("📊 СВОДКА РАСХОДОВ ПО КАТЕГОРИЯМ")
        print("="*50)
        print(f"{'Категория':15} | {'Сумма':>10} | {'Кол-во':>6}")
        print("-"*50)

        for category, total in sorted(summary.items(), key=lambda x: x[1], reverse=True):
            print(f"{category:15} | {total:10.2f} ₽ | {counts[category]:6}")

        print("-"*50)
        print(f"{'ИТОГО:':15} | {sum(summary.values()):10.2f} ₽ | {len(self.expenses):6}")


class ConsoleUI:
    """Консольный интерфейс пользователя"""

    def __init__(self):
        self.tracker = ExpenseTracker()
        self.categories = ["Еда", "Транспорт", "Развлечения",
                          "Коммунальные", "Здоровье", "Другое"]

    def clear_screen(self):
        """Очистка экрана"""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_menu(self):
        """Вывод главного меню"""
        print("\n" + "="*40)
        print("💰 EXPENSE TRACKER")
        print("="*40)
        print("1. ➕ Добавить расход")
        print("2. 👁️ Просмотреть все расходы")
        print("3. 🗑️ Удалить расход")
        print("4. 🔍 Фильтрация")
        print("5. 📊 Статистика")
        print("6. ↩️ Отменить удаление")
        print("0. 🚪 Выход")
        print("-"*40)

    def add_expense_ui(self):
        """UI для добавления расхода"""
        print("\n➕ ДОБАВЛЕНИЕ РАСХОДА")
        print("-"*30)

        # Ввод суммы
        while True:
            amount_str = input("💰 Сумма (в рублях): ").strip()
            amount = self.tracker.validate_amount(amount_str)
            if amount is not None:
                break

        # Выбор категории
        print("\n📂 Категории:")
        for i, cat in enumerate(self.categories, 1):
            print(f"   {i}. {cat}")
        print(f"   0. Своя категория")

        while True:
            choice = input("\nВыберите категорию (1-6 или 0): ").strip()
            if choice == "0":
                category = input("Введите название категории: ").strip()
                if category:
                    break
                else:
                    print("❌ Категория не может быть пустой!")
            elif choice.isdigit() and 1 <= int(choice) <= len(self.categories):
                category = self.categories[int(choice)-1]
                break
            else:
                print("❌ Неверный выбор!")

        # Ввод даты
        date_input = input(f"📅 Дата (ГГГГ-ММ-ДД, Enter = сегодня): ").strip()
        date = self.tracker.validate_date(date_input)
        if date is None:
            return

        self.tracker.add_expense(amount, category, date)

    def delete_expense_ui(self):
        """UI для удаления расхода"""
        if not self.tracker.expenses:
            print("\n📭 Нет записей для удаления")
            return

        self.tracker.view_all()
        try:
            expense_id = int(input("\nВведите ID расхода для удаления: ").strip())
            self.tracker.delete_expense(expense_id)
        except ValueError:
            print("❌ Введите корректный ID!")

    def filter_menu(self):
        """Меню фильтрации"""
        if not self.tracker.expenses:
            print("\n📭 Нет данных для фильтрации")
            return

        print("\n🔍 ФИЛЬТРАЦИЯ")
        print("-"*30)
        print("1. По категории")
        print("2. По диапазону дат")
        print("3. Подсчёт суммы за период")
        print("0. Назад")

        choice = input("\nВыберите действие: ").strip()

        if choice == "1":
            categories = self.tracker.get_categories()
            if not categories:
                print("❌ Нет категорий для фильтрации")
                return

            print("\nДоступные категории:")
            for cat in categories:
                print(f"   • {cat}")

            category = input("\nВведите категорию: ").strip()
            if category:
                self.tracker.filter_by_category(category)

        elif choice == "2":
            print("\nВведите диапазон дат (формат: ГГГГ-ММ-ДД):")
            start = input("Начальная дата: ").strip()
            end = input("Конечная дата: ").strip()

            if self.tracker.validate_date(start) and self.tracker.validate_date(end):
                self.tracker.filter_by_date_range(start, end)

        elif choice == "3":
            print("\nВведите диапазон дат (формат: ГГГГ-ММ-ДД):")
            start = input("Начальная дата: ").strip()
            end = input("Конечная дата: ").strip()

            if self.tracker.validate_date(start) and self.tracker.validate_date(end):
                self.tracker.total_for_period(start, end)

    def statistics_menu(self):
        """Меню статистики"""
        if not self.tracker.expenses:
            print("\n📭 Нет данных для статистики")
            return

        print("\n📊 СТАТИСТИКА")
        print("-"*30)
        print("1. Сводка по категориям")
        print("2. Общая информация")
        print("0. Назад")

        choice = input("\nВыберите действие: ").strip()

        if choice == "1":
            self.tracker.show_summary()
        elif choice == "2":
            self.tracker.view_all()

    def run(self):
        """Запуск приложения"""
        while True:
            self.print_menu()
            choice = input("Ваш выбор: ").strip()

            if choice == "1":
                self.add_expense_ui()
            elif choice == "2":
                self.tracker.view_all()
            elif choice == "3":
                self.delete_expense_ui()
            elif choice == "4":
                self.filter_menu()
            elif choice == "5":
                self.statistics_menu()
            elif choice == "6":
                self.tracker.undo_delete()
            elif choice == "0":
                print("\n👋 До свидания!")
                sys.exit(0)
            else:
                print("❌ Неверный выбор!")

            input("\nНажмите Enter для продолжения...")
            self.clear_screen()


def main():
    """Точка входа"""
    try:
        app = ConsoleUI()
        app.run()
    except KeyboardInterrupt:
        print("\n\n👋 Программа прервана пользователем")
        sys.exit(0)
    except Exception as e:
        print(f"\n⚠️ Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
