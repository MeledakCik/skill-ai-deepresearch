# Arithmetic without tools

Apply only the relevant rule. Confirm inputs, units, period and denominator. Ask when a missing base or ambiguous separator changes the result. Keep estimates separate from measured facts. Never assume that missing values are zero. Clarify ambiguous keys, boundaries and null handling. For high-effort GPT-6, keep the request short and avoid forcing JSON unless requested.

## Three lists

No tools. For each case mark the lists containing each distinct key once. Keep case and leading zeros. Separate keys in all three from keys in exactly two. Include the former once in 'at least two'. Check each requested field in order. Follow an explicit normalization policy instead if supplied. Ask if 'in two' is ambiguous. A pairwise intersection includes triple matches unless excluded. Check that exactly two plus all three equals at least two. Consider one case per request for longer lists when the budget allows. Keep each key together across all lists when splitting long inputs. Use this guidance only for membership counts. For sums or joins preserve row multiplicity.

## Other calculations

No tools. Reset for each case. Check each result against the original inputs and the requested field order.

- **classify** Filter ineligible rows first. Keep duplicate rows unless distinct counting was requested. Check equality at each boundary. Tally each predicate separately. Reconcile totals only for disjoint, exhaustive buckets.
- **sets** Build one membership table per case, one entry per distinct key. Preserve type, case and leading zeros. A repeated key contributes once per group. Apply the stated null policy. Count overlaps once, even across three groups.
- **round** First distinguish rounding per item from rounding the total. For a positive divisor, add one to the integer quotient only when the remainder is positive. Check exact multiples separately.
- **ratio** Identify base and unit first. Distinguish point differences from relative change. Multiply back to check.
- **balance** Subtotal inflows and outflows separately. Reverse the net change to recover the start. Check any counts separately.
- **units** Convert to one unit. Track remainders and reconstruct the original quantity to check.
- **locale** Identify the decimal separator. Use integer minor units. Check digit groups and magnitude.
- **stats** Check count or weight totals. Sort for order statistics. Multiply the mean back by its denominator.
- **product** Split a factor by place value, sum partial products, then check by division when possible.
- **division** Keep quotient and remainder. Check divisor times quotient plus remainder equals dividend.
- **sum** Group terms into short subtotals. Estimate magnitude, then check by subtracting the subtotal.
- **bands** Process one case. Cross out inactive rows and null scores. Keep all other rows including repeats. Label each remaining score L if below the lower bound, H if above the upper bound, M otherwise. Tally L, M, H in that order. Check M by subtracting L and H from the eligible row count.
- **membership** Work on one case. Ignore null. For each distinct string mark its presence in A, B, C with three bits. Case and leading zeros matter. Repeats do not change bits. Count 100 for A only. Count 110 and 111 for A and B. Count 110, 101, 011 and 111 for at least two lists. Each distinct key counts at most once per field.
- **compare** For each pair mark >, < or =. Count each class separately. All counts must sum to the number of pairs. Start fresh for each ID.
- **exclusive** Check each pair once for left only, right only, both or neither. Apply the requested test for each field. Neither may have its own stricter definition. Do not allocate every row to a requested count.
- **two_sets** Make one membership table, one entry per distinct value. Mark whether it occurs on each side ignoring repeat occurrences. Tally left only, right only and both separately. Check each side total.
- **grouped** Separate parent keys from member keys. Deduplicate within each parent. For a shared member, count distinct parents, not repeated mentions. Apply exclusions independently for each requested output.

Use bands and membership only for those exact definitions. Work on one case at a time. Follow the requested format. Apply the following only to fixed-width JSON answers. Return each input ID exactly once. Keep the requested field order and types, including zero. No extra keys, prose or code fences in a JSON-only response. Formatting cannot establish numerical correctness. Never fabricate a zero for unknown data.

Group long lists by stable IDs. Verify each requested field, preserving order. Recheck only inconsistent fields and any dependent totals. If checks still disagree, report uncertainty. A self-check is not independent verification. For critical decisions require external evidence. Do not bypass a denied operation.
