"""Deterministic validation engine per TDD Section 9.

Applies rules by document type — no AI involved.

Tally sheet rules:
  TS-001: net_weight = gross_weight - tare_weight (±0.5 kg)
  TS-002: all weights positive (gross > 0, tare >= 0, net > 0)
  TS-003: gross_weight > tare_weight

Invoice rules:
  INV-001: SUM(line_items.amount) == subtotal (±1 JPY)
  INV-002: each line_item.amount == quantity * unit_price (±1 JPY)
  INV-003: tax_amount == subtotal * tax_rate (±1 JPY)
  INV-004: total == subtotal + tax_amount (±1 JPY)
"""
from dataclasses import dataclass, field

import structlog

logger = structlog.get_logger()


@dataclass
class ValidationResult:
    passed: bool
    errors: list[dict] = field(default_factory=list)


class ValidationService:
    @staticmethod
    def validate(document_type: str, extracted_data: dict) -> ValidationResult:
        if document_type == "tally_sheet":
            return _validate_tally_sheet(extracted_data)
        elif document_type == "invoice":
            return _validate_invoice(extracted_data)
        elif document_type == "delivery_slip":
            # Delivery slips have no deterministic validation rules in v1
            return ValidationResult(passed=True)
        else:
            raise ValueError(f"Unknown document type: {document_type}")


# --- Tally Sheet ---


def _validate_tally_sheet(data: dict) -> ValidationResult:
    errors: list[dict] = []
    gross = data.get("gross_weight_kg")
    tare = data.get("tare_weight_kg")
    net = data.get("net_weight_kg")

    # Null check — can't validate if fields are missing
    if gross is None or tare is None or net is None:
        errors.append({
            "rule_id": "TS-002",
            "description": "Weight fields must not be null",
            "expected": "non-null values",
            "actual": f"gross={gross}, tare={tare}, net={net}",
        })
        return ValidationResult(passed=False, errors=errors)

    # TS-002: positive weights (gross > 0, tare >= 0, net > 0)
    if gross <= 0:
        errors.append({
            "rule_id": "TS-002",
            "description": "Gross weight must be positive",
            "expected": "> 0",
            "actual": str(gross),
        })
    if tare < 0:
        errors.append({
            "rule_id": "TS-002",
            "description": "Tare weight must be non-negative",
            "expected": ">= 0",
            "actual": str(tare),
        })
    if net <= 0:
        errors.append({
            "rule_id": "TS-002",
            "description": "Net weight must be positive",
            "expected": "> 0",
            "actual": str(net),
        })

    # TS-003: gross > tare
    if gross <= tare:
        errors.append({
            "rule_id": "TS-003",
            "description": "Gross weight must be greater than tare weight",
            "expected": f"gross ({gross}) > tare ({tare})",
            "actual": f"gross ({gross}) <= tare ({tare})",
        })

    # TS-001: net = gross - tare (±0.5 kg)
    expected_net = gross - tare
    if abs(net - expected_net) > 0.5:
        errors.append({
            "rule_id": "TS-001",
            "description": "Net weight must equal gross minus tare (±0.5 kg)",
            "expected": round(expected_net, 2),
            "actual": net,
            "tolerance": 0.5,
        })

    result = ValidationResult(passed=len(errors) == 0, errors=errors)
    logger.info("tally_validation", passed=result.passed, error_count=len(errors))
    return result


# --- Invoice ---


def _validate_invoice(data: dict) -> ValidationResult:
    errors: list[dict] = []
    line_items = data.get("line_items", [])
    subtotal = data.get("subtotal_jpy")
    tax_rate = data.get("tax_rate")
    tax_amount = data.get("tax_amount_jpy")
    total = data.get("total_jpy")

    if not line_items:
        errors.append({
            "rule_id": "INV-001",
            "description": "Invoice must have at least one line item",
            "expected": ">= 1 line item",
            "actual": "0 line items",
        })
        return ValidationResult(passed=False, errors=errors)

    # INV-002: each line_item.amount == quantity * unit_price (±1 JPY)
    for i, item in enumerate(line_items):
        qty = item.get("quantity_kg")
        price = item.get("unit_price_jpy")
        amount = item.get("amount_jpy")
        if qty is not None and price is not None and amount is not None:
            expected_amount = qty * price
            if abs(amount - expected_amount) > 1:
                errors.append({
                    "rule_id": "INV-002",
                    "description": f"Line item {i + 1}: amount must equal quantity × unit_price (±1 JPY)",
                    "expected": round(expected_amount, 2),
                    "actual": amount,
                    "tolerance": 1,
                })

    # INV-001: SUM(line_items.amount) == subtotal (±1 JPY)
    if subtotal is not None:
        items_sum = sum(
            item.get("amount_jpy", 0) for item in line_items
            if item.get("amount_jpy") is not None
        )
        if abs(items_sum - subtotal) > 1:
            errors.append({
                "rule_id": "INV-001",
                "description": "Sum of line item amounts must equal subtotal (±1 JPY)",
                "expected": subtotal,
                "actual": round(items_sum, 2),
                "tolerance": 1,
            })

    # INV-003: tax_amount == subtotal * tax_rate (±1 JPY)
    if subtotal is not None and tax_rate is not None and tax_amount is not None:
        expected_tax = subtotal * tax_rate
        if abs(tax_amount - expected_tax) > 1:
            errors.append({
                "rule_id": "INV-003",
                "description": "Tax amount must equal subtotal × tax_rate (±1 JPY)",
                "expected": round(expected_tax, 2),
                "actual": tax_amount,
                "tolerance": 1,
            })

    # INV-004: total == subtotal + tax_amount (±1 JPY)
    if subtotal is not None and tax_amount is not None and total is not None:
        expected_total = subtotal + tax_amount
        if abs(total - expected_total) > 1:
            errors.append({
                "rule_id": "INV-004",
                "description": "Total must equal subtotal + tax amount (±1 JPY)",
                "expected": round(expected_total, 2),
                "actual": total,
                "tolerance": 1,
            })

    result = ValidationResult(passed=len(errors) == 0, errors=errors)
    logger.info("invoice_validation", passed=result.passed, error_count=len(errors))
    return result
