# Day 11 RAGAS Evaluation & Observability Report

Evaluated **30** golden Q&A pairs from `golden_set.csv` with Langfuse tracing enabled.

## RAGAS Metrics Summary

| Metric | Score | Target | Status |
| :--- | ---: | ---: | :--- |
| Faithfulness | 0.985 | >= 0.80 | PASS |
| Answer Relevance | 0.415 | >= 0.80 | NEEDS FIX |
| Context Precision | 0.791 | >= 0.75 | PASS |

## Weakest Metric: **Answer Relevance** (0.415)

### Root Cause & Targeted Fix
Inspecting low-scoring traces in Langfuse showed that passing `top_n=4` chunks from RRF fusion introduces lower-ranked trailing chunks when the exact policy clause is already at rank 1–2, diluting context precision and occasionally triggering conservative refusals on multi-clause questions. Tightening `top_n` from `4` to `3` prunes noisy context chunks while preserving top-ranked evidence.

### Sample Low-Scoring Traces
- **GS-02** (`faith=1.00, rel=0.23, ctx_prec=0.33`): Which section is specified on page 1 of the document? -> _2. Exclusions & Accidental Damage [warranty_rma_policy.pdf, page 2]_
- **GS-04** (`faith=1.00, rel=0.00, ctx_prec=0.83`): What are the mandatory requirements for a B2B tax invoice under this policy? -> _1. GST Invoicing & Payment Terms [b2b_billing_credit_policy.pdf, page 1]_
- **GS-05** (`faith=1.00, rel=0.00, ctx_prec=1.00`): Which payment modes are accepted for B2B transactions according to the policy? -> _1. GST Invoicing & Payment Terms [b2b_billing_credit_policy.pdf, page 1]_
