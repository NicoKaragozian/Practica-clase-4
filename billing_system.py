from dataclasses import dataclass
from abc import ABC, abstractmethod
from typing import List, Dict, Any
import json
from pathlib import Path

@dataclass(frozen=True)
class Item:
    id: int
    product_category: str
    price: float

@dataclass
class InvoiceInput:
    items: List[Item]
    discount: str  # "", "student", "black_friday"

class DiscountStrategy(ABC):
    @abstractmethod
    def rate(self) -> float:
        pass

class NoDiscount(DiscountStrategy):
    def rate(self) -> float:
        return 0.0

class StudentDiscount(DiscountStrategy):
    def rate(self) -> float:
        return 0.10

class BlackFridayDiscount(DiscountStrategy):
    def rate(self) -> float:
        return 0.30

def discount_strategy_factory(discount_name: str) -> DiscountStrategy:
    mapping = {
        "": NoDiscount(),
        "student": StudentDiscount(),
        "black_friday": BlackFridayDiscount(),
        None: NoDiscount(),
    }
    return mapping.get(discount_name, NoDiscount())

class TaxStrategy(ABC):
    @abstractmethod
    def applies_to(self, product_category: str) -> bool:
        pass

    @abstractmethod
    def compute(self, taxable_amount: float) -> float:
        pass

class IVATax(TaxStrategy):
    EXEMPT = {"food_item"}
    def applies_to(self, product_category: str) -> bool:
        return product_category not in self.EXEMPT
    def compute(self, taxable_amount: float) -> float:
        return round(taxable_amount * 0.20, 2)

class ImportDutyTax(TaxStrategy):
    IMPORTED = {"imported_car", "cellphone", "computer"}
    def applies_to(self, product_category: str) -> bool:
        return product_category in self.IMPORTED
    def compute(self, taxable_amount: float) -> float:
        return round(taxable_amount * 0.30, 2)

TAX_STRATEGIES: List[TaxStrategy] = [IVATax(), ImportDutyTax()]

def process_invoice(input_data: Dict[str, Any]) -> Dict[str, Any]:
    # Assumptions: discount BEFORE taxes; taxes per-item on discounted price.
    raw_items = input_data.get("items", [])
    items = [Item(int(it["id"]), it["product_category"], float(it["price"])) for it in raw_items]
    discount_name = input_data.get("discount") or ""

    subtotal = round(sum(it.price for it in items), 2)

    dstrategy = discount_strategy_factory(discount_name)
    disc_rate = dstrategy.rate()
    applied_discount = round(subtotal * disc_rate, 2)

    discounted_prices = {it.id: round(it.price * (1 - disc_rate), 2) for it in items}

    item_taxes_list = []
    total_taxes = 0.0
    for it in items:
        discounted_amount = discounted_prices[it.id]
        tax_sum = 0.0
        for t in TAX_STRATEGIES:
            if t.applies_to(it.product_category):
                tax_sum += t.compute(discounted_amount)
        tax_sum = round(tax_sum, 2)
        item_taxes_list.append({"id": it.id, "tax": tax_sum})
        total_taxes += tax_sum

    total_taxes = round(total_taxes, 2)
    final_total = round(subtotal - applied_discount + total_taxes, 2)

    return {
        "subtotal": subtotal,
        "applied_discount": applied_discount,
        "item_taxes": item_taxes_list,
        "total_taxes": total_taxes,
        "final_total": final_total,
    }

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Billing system with Strategy patterns for discounts and taxes.")
    parser.add_argument("input_json", type=str, help="Path to input JSON file.")
    parser.add_argument("--output", "-o", type=str, default="", help="Optional output path (writes JSON). If omitted, prints to stdout.")
    args = parser.parse_args()

    input_path = Path(args.input_json)
    if not input_path.exists():
        raise SystemExit(f"Input file not found: {input_path}")

    with input_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    result = process_invoice(data)

    if args.output:
        out_path = Path(args.output)
        out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Wrote {out_path}")
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
