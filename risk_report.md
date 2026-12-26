# Day 17 Risk Scoring & Anomaly Detection Report

**precision@10 = 1.00** (10/10 seeded fraud caught)

| Rank | Payment ID | Combined | Rule | IForest | Seeded Fraud | Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | PAY-9010 | 1.000 | 1.00 | 1.00 | Yes | duplicate payment; bank changed 2d ago; large round amount (120000); off-hours (01:00); ML outlier |
| 2 | PAY-9011 | 0.866 | 0.85 | 0.89 | Yes | duplicate payment; large round amount (60000); off-hours (00:00); ML outlier |
| 3 | PAY-9007 | 0.789 | 0.80 | 0.77 | Yes | bank changed 5d ago; large round amount (100000); off-hours (23:00); ML outlier |
| 4 | PAY-9003 | 0.755 | 0.70 | 0.84 | Yes | duplicate payment; large round amount (55000); ML outlier |
| 5 | PAY-9012 | 0.718 | 0.80 | 0.59 | Yes | bank changed 4d ago; large round amount (85000); off-hours (22:00) |
| 6 | PAY-9005 | 0.664 | 0.55 | 0.84 | Yes | bank changed 1d ago; off-hours (02:00); ML outlier |
| 7 | PAY-9006 | 0.596 | 0.55 | 0.67 | Yes | bank changed 3d ago; off-hours (23:00) |
| 8 | PAY-9004 | 0.574 | 0.55 | 0.61 | Yes | bank changed 2d ago; off-hours (22:00) |
| 9 | PAY-9001 | 0.566 | 0.45 | 0.74 | Yes | duplicate payment; ML outlier |
| 10 | PAY-9002 | 0.562 | 0.45 | 0.73 | Yes | duplicate payment; ML outlier |
