import pickle
import csv
import json
import uuid
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import List

BASE_DIR = Path(__file__).parent


# 1. Перелічуваний тип
class ListingType(Enum):
    RENT = "Оренда"
    SALE = "Продаж"


# 2. Структура даних
@dataclass
class Client:
    name: str
    phone: str
    email: str


# 3. Базовий клас
class Property:
    def __init__(self, title: str, price: float, area: float, client: Client, listing_type: ListingType):
        self._id = str(uuid.uuid4())[:8]  
        self.title = title
        self._price = price
        self.area = area
        self.client = client
        self.listing_type = listing_type

    @property
    def price(self) -> float:
        return self._price

    def __str__(self) -> str:
        return f"[{self._id}] {self.title} | {self.listing_type.value} | Ціна: {self._price:,.0f} грн"


# 4. Класи нащадки (Наслідування та Поліморфізм)
class Apartment(Property):
    def __init__(self, title: str, price: float, area: float, client: Client, listing_type: ListingType, floor: int):
        super().__init__(title, price, area, client, listing_type)
        self.floor = floor

    def __str__(self) -> str:
        return f"[{self._id}] {self.title} | Квартира (Поверх: {self.floor}) | {self.listing_type.value} | Ціна: {self._price:,.0f} грн"


class CommercialSpace(Property):
    def __init__(self, title: str, price: float, area: float, client: Client, listing_type: ListingType, business_type: str):
        super().__init__(title, price, area, client, listing_type)
        self.business_type = business_type

    def __str__(self) -> str:
        return f"[{self._id}] {self.title} | Комерція ({self.business_type}) | {self.listing_type.value} | Ціна: {self._price:,.0f} грн"


class House(Property):
    def __init__(self, title: str, price: float, area: float, client: Client, listing_type: ListingType, floors: int):
        super().__init__(title, price, area, client, listing_type)
        self.floors = floors

    def __str__(self) -> str:
        return f"[{self._id}] {self.title} | Будинок (Поверхів: {self.floors}) | {self.listing_type.value} | Ціна: {self._price:,.0f} грн"


# 5. Функтор (Збереження внутрішнього стану)
class CommissionCalculator:
    def __init__(self, sale_rate: float = 0.05, rent_rate: float = 0.5):
        self.sale_rate = sale_rate
        self.rent_rate = rent_rate
        self.calculations_count = 0
        self.total_commission = 0.0

    # Перевантаження оператора виклику об'єкта як функції
    def __call__(self, prop: Property) -> float:
        self.calculations_count += 1
        rate = self.sale_rate if prop.listing_type == ListingType.SALE else self.rent_rate
        commission = prop.price * rate
        self.total_commission += commission
        return commission


# 6. Ітератор (Фільтрація за ціною та типом)
class PropertyFilterIterator:
    def __init__(self, properties: list, min_price: float, max_price: float, target_type: ListingType):
        self.properties = properties
        self.min_price = min_price
        self.max_price = max_price
        self.target_type = target_type
        self.index = 0

    def __iter__(self):
        return self

    def __next__(self):
        while self.index < len(self.properties):
            p = self.properties[self.index]
            self.index += 1
            if self.min_price <= p.price <= self.max_price and p.listing_type == self.target_type:
                return p
        raise StopIteration


# 7. Клас-менеджер (Композиція)
class Agency:
    def __init__(self, name: str):
        self.name = name
        self._properties: List[Property] = []
        self.commission_calc = CommissionCalculator()
        self.config = {}

    # --- Робота з конфігурацією JSON ---
    def load_config(self, filepath: str = "config.json"):
        path = BASE_DIR / filepath
        with open(path, "r", encoding="utf-8") as f:
            self.config = json.load(f)
        print(f"[Config] Завантажено: агентство «{self.config.get('agency_name')}», ліміт оголошень: {self.config.get('max_listings')}")

    def add_property(self, prop: Property):
        limit = self.config.get("max_listings", 100)
        if len(self._properties) >= limit:
            print(f"[Agency] Досягнуто ліміт оголошень ({limit}). Додавання відхилено.")
            return
        self._properties.append(prop)
        # Автоматичний підрахунок комісії при додаванні
        self.commission_calc(prop)

    # Виклик кастомного ітератора
    def get_filtered_properties(self, min_price: float, max_price: float, target_type: ListingType) -> PropertyFilterIterator:
        return PropertyFilterIterator(self._properties, min_price, max_price, target_type)

    # --- Генератори та ліниві обчислення ---
    def export_to_csv_generator(self):
        yield "ID,Title,Category,ListingType,Price,Area,ClientName"  
        for p in self._properties:
            category = type(p).__name__
            yield f"{p._id},{p.title},{category},{p.listing_type.name},{p.price},{p.area},{p.client.name}"

    # --- Бінарна серіалізація (Pickle) ---
    def save_state(self, filepath: str = "agency.pkl"):
        path = BASE_DIR / filepath
        state = {
            "properties": self._properties,
            "commission_calc": self.commission_calc,
            "agency_name": self.name,
        }
        with open(path, "wb") as f:
            pickle.dump(state, f)
        print(f"[Pickle] Стан збережено: {len(self._properties)} об'єктів → «{filepath}»")

    def load_state(self, filepath: str = "agency.pkl"):
        path = BASE_DIR / filepath
        try:
            with open(path, "rb") as f:
                state = pickle.load(f)
            self._properties = state["properties"]
            self.commission_calc = state["commission_calc"]
            self.name = state["agency_name"]
            print(f"[Pickle] Відновлено {len(self._properties)} об'єктів з «{filepath}»")
        except FileNotFoundError:
            print(f"[Pickle] Файл «{filepath}» не знайдено. Починаємо з порожньої бази.")

    # --- Експорт звіту в CSV ---
    def export_csv(self, filepath: str = "properties.csv"):
        path = BASE_DIR / filepath
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=",")
            writer.writerow(["ID", "Назва", "Категорія", "Тип угоди", "Ціна (грн)", "Площа (м²)", "Клієнт"])
            for p in self._properties:
                writer.writerow([
                    p._id, p.title, type(p).__name__, p.listing_type.value, p.price, p.area, p.client.name
                ])
        print(f"[CSV] Звіт експортовано: {len(self._properties)} рядків → «{filepath}»")

    def __iter__(self):
        return iter(self._properties)

    def __len__(self):
        return len(self._properties)


# 8. Блок демонстрації роботи
if __name__ == "__main__":
    config_data = {
        "agency_name": "Elite House",
        "max_listings": 50
    }
    config_path = BASE_DIR / "config.json"
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config_data, f, ensure_ascii=False, indent=2)
    print(f"[Config] Файл конфігурації створено: «config.json»")

    agency = Agency("Elite House")
    agency.load_config("config.json")

    client1 = Client("Олена Коваль", "+380501234567", "olena@mail.com")
    client2 = Client("Максим Бондар", "+380671234567", "max@mail.com")

    # Створення та додавання об'єктів різних типів
    agency.add_property(Apartment("Квартира на Хрещатику", 25000, 60.0, client1, ListingType.RENT, floor=5))
    agency.add_property(Apartment("Студія на Подолі", 18000, 45.0, client2, ListingType.RENT, floor=2))
    agency.add_property(CommercialSpace("Офіс БЦ Parus", 2_000_000, 150.0, client1, ListingType.SALE, business_type="Офіс"))
    agency.add_property(House("Котедж в Ірпені", 4_500_000, 200.0, client2, ListingType.SALE, floors=2))
    agency.add_property(Apartment("Квартира на Оболоні", 22000, 55.0, client1, ListingType.RENT, floor=9))

    print(f"\n--- Поточна база: {len(agency)} об'єктів ---")
    for prop in agency:
        print(prop)

    print("\n--- Демонстрація функтора (Збереження внутрішнього стану) ---")
    print(f"Об'єктів проаналізовано: {agency.commission_calc.calculations_count}")
    print(f"Загальна очікувана комісія: {agency.commission_calc.total_commission:,.0f} грн")

    print("\n--- Pickle: збереження стану ---")
    agency.save_state()

    print("\n--- CSV: експорт звіту ---")
    agency.export_csv()

    print("\n--- Демонстрація кастомного ітератора (Фільтрація об'єктів) ---")
    print("Фільтр: ОРЕНДА, ціна від 20,000 до 26,000 грн")
    for prop in agency.get_filtered_properties(20_000, 26_000, ListingType.RENT):
        print(f"  {prop}")

    print("\n--- Демонстрація генератора (Лінивий експорт у CSV) ---")
    csv_gen = agency.export_to_csv_generator()
    print(next(csv_gen))  # Виведе заголовок CSV
    print(next(csv_gen))  # Виведе перший рядок даних
    print(next(csv_gen))  # Виведе другий рядок даних
    print("... (наступні рядки генеруватимуться за запитом)")

    print("\n--- Pickle: відновлення після перезапуску ---")
    agency2 = Agency("Elite House")
    agency2.load_config("config.json")
    agency2.load_state()
    print(f"Відновлено {len(agency2)} об'єктів. Типи:")
    for p in agency2:
        print(f"  {type(p).__name__}: {p}")