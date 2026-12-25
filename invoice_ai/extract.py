import csv
import json
from pathlib import Path

from invoice_ai.schema import Invoice
from invoice_ai.validator import LOW_CONF_THRESHOLD, validate_invoice

SAMPLES_DIR = Path("invoice_ai/samples")
OUT_DIR = Path("invoice_ai/output")
FIELDS_TO_SCORE = [
    "invoice_number",
    "date",
    "vendor_gstin",
    "taxable_value",
    "gst_rate",
    "cgst",
    "sgst",
    "igst",
    "grand_total",
]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    gt_all = json.loads((SAMPLES_DIR / "ground_truth.json").read_text(encoding="utf-8"))

    field_hits = {f: 0 for f in FIELDS_TO_SCORE}
    total_invoices = 0
    approval_queue = []

    for raw_path in sorted(SAMPLES_DIR.glob("INV-*_raw.json")):
        total_invoices += 1
        data = json.loads(raw_path.read_text(encoding="utf-8"))
        inv = Invoice(**data)
        errors, effective_conf = validate_invoice(inv)
        needs_approval = bool(errors) or effective_conf < LOW_CONF_THRESHOLD

        # Save per-invoice structured JSON
        out_payload = inv.model_dump()
        out_payload["validation_errors"] = errors
        out_payload["effective_confidence"] = effective_conf
        out_payload["status"] = "NEEDS_APPROVAL" if needs_approval else "AUTO_APPROVED"
        (OUT_DIR / f"{inv.invoice_number}.json").write_text(json.dumps(out_payload, indent=2), encoding="utf-8")

        if needs_approval:
            approval_queue.append({
                "invoice_number": inv.invoice_number,
                "model_confidence": inv.model_confidence,
                "effective_confidence": effective_conf,
                "reasons": errors or ["Low model confidence"],
                "note": inv.note,
            })

        # Compare against ground truth for accuracy.csv
        gt = gt_all[inv.invoice_number]
        for f in FIELDS_TO_SCORE:
            if out_payload[f] == gt[f]:
                field_hits[f] += 1

    # Write accuracy.csv
    with Path("accuracy.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["field", "correct", "total", "accuracy_pct"])
        for f in FIELDS_TO_SCORE:
            pct = round((field_hits[f] / total_invoices) * 100, 1)
            writer.writerow([f, field_hits[f], total_invoices, pct])

    # Write approval_queue.json
    Path("approval_queue.json").write_text(json.dumps(approval_queue, indent=2), encoding="utf-8")

    overall_pct = round(sum(field_hits.values()) / (total_invoices * len(FIELDS_TO_SCORE)) * 100, 1)
    print(f"Processed {total_invoices} invoices | Overall field accuracy: {overall_pct}%")
    print(f"Sent to approval_queue.json: {len(approval_queue)}")
    for item in approval_queue:
        print(f"  - {item['invoice_number']} (model_conf={item['model_confidence']}, eff_conf={item['effective_confidence']}): {item['reasons']}")


if __name__ == "__main__":
    main()
