# Clearing, status and tie rules (paper, Section 3.2)

Implemented in `src/r5_v2_phan_loai_clear.py` and `src/g5_kiem_tra.py`.

## Order of events with the same timestamp, within one item
Record Goods Receipt < Record Invoice Receipt = Vendor creates debit memo < Clear Invoice < Cancel Invoice Receipt = Cancel Goods Receipt < all other activities. Remaining ties keep the order of the log.

## Pairing cancellations with clears (default Delta = 60 minutes)
```
for each item:
    label every Clear Invoice as "payment"
    for each Cancel Invoice Receipt c, in time order:
        k = earliest Clear Invoice that is not yet paired and has time(k) >= time(c)
        if k exists and time(k) <= time(c) + Delta:
            label k as "reversal" and mark it as paired
```
Only clears labelled "payment" are used in the rules, the item status and the payment time.

## Item status at extraction time
```
P = number of distinct timestamps of payment clears
I = max(0, #Record Invoice Receipt - #Cancel Invoice Receipt)
completed: at least one payment clear, P >= I, and no Record Invoice Receipt after the last payment clear
deleted:   a Delete Purchase Order Item event, no payment clear, and the last deletion was not reactivated
open:      all other items (right-censored)
```
