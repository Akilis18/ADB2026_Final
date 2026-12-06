# M4 result-equivalence contract

## Direct cross-schema comparisons

Run accepted S2 SQL first and use its typed result as the reference.
Require the same ordered column names, compatible MySQL datatype
families, the same row count, and the same values with their multiplicities.
Record result column metadata even for empty outputs. Compare text exactly
without case folding or trimming, dates by ISO value, integers as integers,
and NULL as a separate value. Character and variable-character metadata
share a family because JSON_TABLE uses VARCHAR for original CHAR fields
and preserves the approved binary collation.

Decimal comparison uses the exact coefficient and exponent after removing
insignificant trailing zeros. Decimal zero has one representation.
There is no tolerance or rounding rule. Preserve results and sequence
hashes in the ignored run directory, allowing inspection before any
within-tie comparison or decimal scale normalization.

For unordered queries use a multiset. For ordered queries compare the
sequence of ordering-key groups and the multiset inside each group.
Group positions use the original outer ORDER BY keys, with direction
inherited from S2. Tests cover duplicate attempts, swapped groups, NULL,
incorrect case, date differences and exact decimal differences.

For ordered LIMIT (Q2, Q3, Q10, Q18 and Q21), retain a separate diagnostic
execution of the unchanged statement with only the outer LIMIT removed.
First require exact equivalence across the complete ordered candidates.
Check each limited result against its complete ordered prefix and allow
different rows only among eligible members of the final tie. Enforce
the original limit, group sequence and duplicate multiplicities. Do not
append a new tie-breaker to the primary comparison workload.

Q15 uses the accepted SQL SECURITY INVOKER view, query, and drop lifecycle
on every schema. Reserve the name before creation and remove only the
view created by the current operation, including on SELECT failure.
The runner holds advisory locks through preflight, workload and cleanup.
See the [administrator provisioning SQL](q15_provisioning.md).

## Supplied qualification answers

M2's qualification comparator and its published-answer precision rules
remain unchanged in `scripts/tpch_qualification.py`. Those rules account
for the representation and precision of supplied reference outputs and
apply to the default-parameter SF 1 qualification task. The M4 direct
comparisons use the shared SF 0.01 seed 1729 population and do not apply
qualification tolerances.

At Stage C each SF 1 execution produces two independent outcomes where
applicable. Contract A uses the live S2 common result, exact typed
values, and complete ordered-LIMIT candidates as in Stage A. Contract B
checks each of the three outputs against the same pinned toolkit answer
using M2's type, order and tolerance rules. Contract B records the
largest absolute deviation by tolerant column across the pairs matched
by the existing comparator. These observations do not affect matching.
An execution timeout, missing view grant, or failed query has no
qualification-answer pass. Preserve the result and candidate artifacts
before comparison, and preserve distinct status for missing execution
and failed correctness.
