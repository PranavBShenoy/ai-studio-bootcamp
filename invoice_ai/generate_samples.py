import json
from pathlib import Path

SAMPLES_DIR = Path("invoice_ai/samples")
GT_FILE = SAMPLES_DIR / "ground_truth.json"


def _make(idx: int, taxable: float, rate: float, inter: bool = False, conf: float = 0.96, corrupt: str | None = None):
    inv_no = f"INV-2026-{idx:03d}"
    half = round(taxable * (rate / 200), 2)
    full = round(taxable * (rate / 100), 2)
    cgst, sgst, igst = (0.0, 0.0, full) if inter else (half, half, 0.0)
    grand = round(taxable + cgst + sgst + igst, 2)

    gt = {
        "invoice_number": inv_no,
        "date": f"2026-12-{min(idx, 28):02d}",
        "vendor_name": f"Shenoy Tech Suppliers #{idx}" if idx % 2 else f"Apex Components #{idx}",
        "vendor_gstin": f"29ABCDE{1000 + idx}F1Z5",
        "place_of_supply": "Maharashtra" if inter else "Karnataka",
        "items": [{"description": "IT Hardware Bundle", "qty": 2, "unit_price": round(taxable / 2, 2), "line_total": taxable}],
        "taxable_value": taxable,
        "gst_rate": rate,
        "cgst": cgst,
        "sgst": sgst,
        "igst": igst,
        "grand_total": grand,
        "tax_type": "INTER" if inter else "INTRA",
        "model_confidence": conf,
        "note": "",
    }

    extracted = json.loads(json.dumps(gt))
    if corrupt == "line_total":
        extracted["items"][0]["line_total"] = round(taxable + 250.0, 2)
        extracted["model_confidence"] = 0.94  # high confidence, still wrong!
        extracted["note"] = "OCR misread line total digit"
    elif corrupt == "gst_math":
        if inter:
            extracted["igst"] = round(full + 100.0, 2)
        else:
            extracted["cgst"] = round(half + 100.0, 2)
        extracted["model_confidence"] = 0.91  # high confidence, still wrong!
        extracted["note"] = "Model miscalculated GST amount"
    elif corrupt == "grand_total":
        extracted["grand_total"] = round(grand + 500.0, 2)
        extracted["model_confidence"] = 0.89
        extracted["note"] = "Grand total rounding/OCR error"
    elif corrupt == "handwritten":
        extracted["taxable_value"] = round(taxable - 100.0, 2)
        extracted["model_confidence"] = 0.58  # low confidence -> approval queue
        extracted["note"] = "Handwritten invoice — smudged subtotal"

    return gt, extracted


def main():
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    configs = [
        (1, 10000, 18, False, 0.98, None),
        (2, 25000, 18, True, 0.97, None),
        (3, 8500, 12, False, 0.96, None),
        (4, 42000, 18, False, 0.94, "line_total"),
        (5, 15000, 5, True, 0.96, None),
        (6, 30000, 18, False, 0.91, "gst_math"),
        (7, 12400, 12, True, 0.95, None),
        (8, 50000, 18, False, 0.97, None),
        (9, 18000, 18, True, 0.58, "handwritten"),
        (10, 22000, 18, False, 0.96, None),
        (11, 9000, 5, False, 0.95, None),
        (12, 60000, 28, True, 0.89, "grand_total"),
        (13, 14500, 12, False, 0.97, None),
        (14, 33000, 18, True, 0.98, None),
        (15, 7500, 18, False, 0.96, None),
    ]

    ground_truth = {}
    for cfg in configs:
        gt, extracted = _make(*cfg)
        inv_no = gt["invoice_number"]
        ground_truth[inv_no] = gt
        (SAMPLES_DIR / f"{inv_no}_raw.json").write_text(json.dumps(extracted, indent=2), encoding="utf-8")

    GT_FILE.write_text(json.dumps(ground_truth, indent=2), encoding="utf-8")
    print(f"Generated {len(configs)} sample invoices in {SAMPLES_DIR}/")


if __name__ == "__main__":
    main()
