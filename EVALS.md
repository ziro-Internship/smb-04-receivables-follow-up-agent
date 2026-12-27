# Day 14 - Evaluation Report

## Overview

The Receivables Follow-up Agent was evaluated using 22 scripted test conversations.

- Total test cases: 22
- Passed: 22
- Failed: 0
- Pass rate: 100%

## Test Coverage

- Customer and city lookup
- Invoice lookup by invoice ID and customer ID
- Invoice document retrieval
- Payment lookup and payment promise searches
- Payment reminder drafting
- Human approval before sending reminders
- Paid, unpaid, and overdue invoice searches
- Small-talk and unknown request handling

## Test Results

All 22 scripted conversations passed using OfflineLLM for deterministic local evaluation.

Detailed results are available in `evals/report.md`.

## How to Run

Run this command from the project root:

    python evals/run_evals.py

## Conclusion

All 22 evaluation cases passed successfully, achieving a 100% pass rate in the local scripted evaluation.
