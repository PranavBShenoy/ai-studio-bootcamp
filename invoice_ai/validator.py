from invoice_ai.schema import Invoice

TOL = 1.0  # Rs 1 tolerance for rounding
LOW_CONF_THRESHOLD = 0.85


def validate_invoice(inv: Invoice) -> tuple[list[str], float]:
    """Return (list_of_errors, effective_confidence)."""
    errors: list[str] = []

    # 1. Line totals check: qty * unit_price == line_total
    sum_lines = 0.0
    for i, item in enumerate(inv.items, start=1):
        expected_line = round(item.qty * item.unit_price, 2)
        if abs(item.line_total - expected_line) > TOL:
            errors.append(f"Line {i} total mismatch: got {item.line_total}, expected {expected_line}")
        sum_lines += item.line_total

    # 2. Taxable value check: sum(line_totals) == taxable_value
    if abs(sum_lines - inv.taxable_value) > TOL:
        errors.append(f"Taxable value mismatch: got {inv.taxable_value}, sum(lines)={round(sum_lines, 2)}")

    # 3. GST rule check: INTRA -> CGST+SGST, INTER -> IGST
    expected_tax = round(inv.taxable_value * (inv.gst_rate / 100.0), 2)
    actual_tax = round(inv.cgst + inv.sgst + inv.igst, 2)
    if abs(actual_tax - expected_tax) > TOL:
        errors.append(f"GST tax mismatch: got {actual_tax}, expected {expected_tax} ({inv.gst_rate}% of {inv.taxable_value})")

    if inv.tax_type == "INTRA" and inv.igst > TOL:
        errors.append("INTRA-state invoice should use CGST+SGST, not IGST")
    if inv.tax_type == "INTER" and (inv.cgst > TOL or inv.sgst > TOL):
        errors.append("INTER-state invoice should use IGST, not CGST/SGST")

    # 4. Grand total check: taxable_value + taxes == grand_total
    expected_grand = round(inv.taxable_value + actual_tax, 2)
    if abs(inv.grand_total - expected_grand) > TOL:
        errors.append(f"Grand total mismatch: got {inv.grand_total}, expected {expected_grand}")

    # Penalize confidence when math fails so high-confidence hallucinations get caught
    effective_conf = inv.model_confidence
    if errors:
        effective_conf = min(effective_conf, 0.50)

    return errors, round(effective_conf, 3)
