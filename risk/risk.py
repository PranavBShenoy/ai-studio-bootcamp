from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def generate_payments(seed: int = 42, n_normal: int = 190) -> pd.DataFrame:
    """Create synthetic payments with 12 seeded fraud cases across 3+ patterns."""
    rng = np.random.default_rng(seed)
    rows = []

    # Normal payments
    for i in range(1, n_normal + 1):
        rows.append(
            {
                "payment_id": f"PAY-{i:04d}",
                "vendor_id": f"V-{rng.integers(1, 25):03d}",
                "amount": round(float(rng.normal(18000, 5500)), 2),
                "hour_of_day": int(rng.integers(9, 19)),
                "bank_changed_days_ago": int(rng.integers(90, 900)),
                "is_duplicate": 0,
                "is_seeded_fraud": 0,
                "fraud_pattern": "none",
            }
        )

    # Seeded fraud cases (12 total)
    seeded = [
        # Duplicate payments
        ("PAY-9001", "V-004", 42500.00, 14, 300, 1, "duplicate"),
        ("PAY-9002", "V-009", 31800.00, 11, 210, 1, "duplicate"),
        ("PAY-9003", "V-012", 55000.00, 16, 400, 1, "duplicate"),
        # Recent bank account change + high amount
        ("PAY-9004", "V-002", 89500.00, 22, 2, 0, "bank_change"),
        ("PAY-9005", "V-007", 94200.00, 2, 1, 0, "bank_change"),
        ("PAY-9006", "V-015", 76000.00, 23, 3, 0, "bank_change"),
        # Large exact round amounts after hours
        ("PAY-9007", "V-018", 100000.00, 23, 5, 0, "round+bank_change"),
        ("PAY-9008", "V-005", 50000.00, 3, 450, 0, "round_after_hours"),
        ("PAY-9009", "V-011", 75000.00, 21, 180, 0, "round_after_hours"),
        # Combined red flags
        ("PAY-9010", "V-003", 120000.00, 1, 2, 1, "duplicate+bank+round"),
        ("PAY-9011", "V-020", 60000.00, 0, 150, 1, "duplicate+round"),
        ("PAY-9012", "V-008", 85000.00, 22, 4, 0, "bank+high_amount"),
    ]
    for pid, vid, amt, hr, bank_days, dup, pattern in seeded:
        rows.append(
            {
                "payment_id": pid,
                "vendor_id": vid,
                "amount": amt,
                "hour_of_day": hr,
                "bank_changed_days_ago": bank_days,
                "is_duplicate": dup,
                "is_seeded_fraud": 1,
                "fraud_pattern": pattern,
            }
        )

    df = pd.DataFrame(rows)
    df["amount"] = df["amount"].clip(lower=1500.0)
    return df


def apply_rules(df: pd.DataFrame) -> pd.DataFrame:
    """Compute explainable rule score (0..1) and one-line reasons."""
    scores = []
    reasons_list = []

    for row in df.itertuples(index=False):
        pts = 0.0
        reasons = []

        if row.is_duplicate == 1:
            pts += 0.45
            reasons.append("duplicate payment")
        if row.bank_changed_days_ago <= 7:
            pts += 0.40
            reasons.append(f"bank changed {row.bank_changed_days_ago}d ago")
        if row.amount >= 50000 and row.amount % 5000 == 0:
            pts += 0.25
            reasons.append(f"large round amount ({int(row.amount)})")
        if row.hour_of_day < 7 or row.hour_of_day >= 21:
            pts += 0.15
            reasons.append(f"off-hours ({row.hour_of_day:02d}:00)")

        scores.append(min(pts, 1.0))
        reasons_list.append("; ".join(reasons) if reasons else "no rule triggered")

    df = df.copy()
    df["rule_score"] = np.round(scores, 3)
    df["reason"] = reasons_list
    return df


def add_isolation_forest_score(df: pd.DataFrame) -> pd.DataFrame:
    """Fit Isolation Forest and normalize anomaly score to [0, 1] (higher = riskier)."""
    features = df[["amount", "hour_of_day", "bank_changed_days_ago", "is_duplicate"]].copy()
    iso = IsolationForest(n_estimators=200, contamination=0.06, random_state=42)
    iso.fit(features)

    # decision_function: lower = more anomalous -> invert and min-max scale to [0, 1]
    raw = -iso.decision_function(features)
    norm = (raw - raw.min()) / (raw.max() - raw.min() + 1e-9)

    df = df.copy()
    df["iforest_score"] = np.round(norm, 3)
    return df


def main():
    df = generate_payments()
    df = apply_rules(df)
    df = add_isolation_forest_score(df)

    # Combined risk score: 60% rules (explainable) + 40% Isolation Forest (anomaly)
    df["combined_score"] = np.round(0.6 * df["rule_score"] + 0.4 * df["iforest_score"], 3)
    ranked = df.sort_values("combined_score", ascending=False).reset_index(drop=True)

    # Append ML note if Isolation Forest was high
    final_reasons = []
    for row in ranked.itertuples(index=False):
        if row.iforest_score >= 0.70 and "no rule triggered" in row.reason:
            final_reasons.append(f"ML anomaly outlier (iforest={row.iforest_score})")
        elif row.iforest_score >= 0.70:
            final_reasons.append(f"{row.reason}; ML outlier")
        else:
            final_reasons.append(row.reason)
    ranked["reason"] = final_reasons

    # Save full scored CSV
    Path("risk/scored_payments.csv").write_text(ranked.to_csv(index=False), encoding="utf-8")

    # Top 10 & precision@10
    top10 = ranked.head(10)
    precision_at_10 = top10["is_seeded_fraud"].sum() / 10.0

    print("=== Top 10 Highest-Risk Payments ===")
    for i, row in enumerate(top10.itertuples(index=False), start=1):
        flag = "FRAUD" if row.is_seeded_fraud else "FP"
        print(
            f"{i:2d}. {row.payment_id} | score={row.combined_score:.3f} "
            f"(rule={row.rule_score:.2f}, iso={row.iforest_score:.2f}) | [{flag}] | {row.reason}"
        )
    print(f"\nprecision@10 = {precision_at_10:.2f}")

    # Save markdown report
    lines = [
        "# Day 17 Risk Scoring & Anomaly Detection Report",
        "",
        f"**precision@10 = {precision_at_10:.2f}** ({int(top10['is_seeded_fraud'].sum())}/10 seeded fraud caught)",
        "",
        "| Rank | Payment ID | Combined | Rule | IForest | Seeded Fraud | Reason |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for i, row in enumerate(top10.itertuples(index=False), start=1):
        lines.append(
            f"| {i} | {row.payment_id} | {row.combined_score:.3f} | {row.rule_score:.2f} | "
            f"{row.iforest_score:.2f} | {'Yes' if row.is_seeded_fraud else 'No'} | {row.reason} |"
        )
    Path("risk_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
