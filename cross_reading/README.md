# Cross-reading of the manual trace review

This folder documents the reliability check of the manual trace review (paper, Section 3.4).

## Design
- Sample: 10 randomly drawn flagged cases for each accepted rule (R2a, R3, R6, R7b), 40 cases in total, drawn from the 20 flagged cases per rule that were read in the first reading.
- Second reading: a large language model (Claude Opus 5.5, Anthropic) classified the 40 cases on 24 November 2026 from `reader2_input.txt` only (the review protocol and the traces of the 40 cases), without the first reading. A colleague not involved in rule design then checked each case against its trace and made the final decision (review on 24 November 2026, as confirmed by the reader). The model was also instructed not to open any other file and not to write a classification script. It is a human-reviewed reading, not an independent one: the reader saw the model's classes, which may have influenced the decisions, so the agreement below may be overstated. An earlier version of this file did not mention the language model; this was corrected for release `v1.1-camera-ready`.
- Classes: true signal / false alarm caused by the data / undetermined.

## Files
- `cross_reading_40_cases.csv`: first reading, second reading and agreed class for each case.
- `reader2_input.txt`: the exact input of the second reading (in Vietnamese).
- `agreement.py`: computes percent agreement, Cohen's kappa and the list of disagreements.

## Result
`python agreement.py cross_reading_40_cases.csv`

- Agreement: 39 of 40 (97.5%); R3, R6, R7b 10/10, R2a 9/10.
- Cohen's kappa: 0.66. Kappa is low relative to agreement because 38 of the 40 cases are true signals, so chance agreement is high (0.927).
- One disagreement, C11 (R2a): first reading "undetermined", second reading "true signal". Agreed: true signal, because the item removes the payment block and never receives goods and is not a cancellation-only item; the protocol does not consider the business reason. This is a difference in the use of the "undetermined" class and changes no decision.
- Table 2 of the paper reports the first reading against the pre-specified criterion and is not changed (R2a 16/2/2). The file of the first reading, `kiem_chung_cuoi_nhan_xet.csv`, is not modified.

## Third reader (added 27/11/2026)
At the supervisor's request, a third reader, not involved in rule design and working without AI tools, classified the same 40 cases from the same input (`reader2_input.txt`), without seeing the first or second reading. The third reader was added after the second reading and its result (above) were already available; the planned reliability check is readers 1–2, and the paper reports it as the main figure.

Files: `cross_reading_40_cases_3_readers.csv` (the file above plus `reader3_class`, `reader3_note`; `agreed_class` unchanged) and `agreement_3_readers.py`. `cross_reading_40_cases.csv` and `agreement.py` are kept as they were.

`python agreement_3_readers.py cross_reading_40_cases_3_readers.csv`

- The third reader classified all 40 cases as true signals.
- All three readers agree: 38 of 40 (95.0%); R3, R6, R7b 10/10, R2a 8/10.
- Pairwise agreement: readers 1–2 39/40 (97.5%, kappa 0.66); readers 1–3 38/40 (95.0%, kappa 0.00); readers 2–3 39/40 (97.5%, kappa 0.00).
- Fleiss' kappa (three readers): 0.32.
- Kappa for the pairs with reader 3 is exactly 0 because reader 3 used one class only, so chance agreement equals observed agreement. It does not mean the readers disagree. Percent agreement is the main figure.
- Disagreements: C11 (R2a): reader 1 undetermined, readers 2 and 3 true signal; agreed true signal (unchanged). C17 (R2a): readers 1 and 2 false alarm (data), reader 3 true signal because the item has no Record Goods Receipt; the trace has only cancellations (Cancel Goods Receipt, Cancel Invoice Receipt), which the protocol lists as a false alarm caused by the data; agreed false alarm (data) (unchanged).
- C17 is the only case the third reader classified differently from both other readers. Classifying a cancellation-only item as a true signal means the third reader did not apply the protocol's exclusion of data artefacts; telling a data artefact from a real signal requires knowing what SAP events mean.
- No decision changes. Table 2 of the paper is not changed.
