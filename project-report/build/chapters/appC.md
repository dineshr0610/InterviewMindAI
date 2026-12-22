# Appendix C: Additional Algorithm Pseudocode

This appendix gives pseudocode for three supporting algorithms that the main chapters only mention. Each block follows the source file named in its heading. Constants are the values found in the code.

## Coding Dataset Verification with Negative Control

Source: `verify` in `backend/app/data/coding_dataset.py`. Every reference solution is executed against every test, and the unsolved starter code must be rejected. An outage of the provider never counts as a pass or as a failure.

```text
ALGORITHM VerifyDataset
INPUT : problems P, verification records V (keyed by problem id)
OUTPUT: updated V with status verified / failed / pending_provider_outage / invalid
1. FOR each problem p in P:
2.     IF p has schema errors THEN V[p] <- invalid; save; CONTINUE
3.     IF V[p].hash = hash(p) AND V[p].status = verified
          AND negative control recorded THEN CONTINUE          // unchanged
4.     tests <- examples(p) + hidden tests(p)
5.     FOR each (language, reference solution) of p:
6.         report <- RunWithRetry(solution, tests)   // up to 4 attempts,
                                                     // backoff min(60, 5·3^k) s
7.         IF report missing because of infrastructure THEN mark language pending
8.         ELSE language passed iff every test passed
9.     IF all languages passed THEN
10.        starter <- starter code (or buggy starter for debugging exercises)
11.        r <- RunWithRetry(starter, tests)
12.        wrong_rejected <- (r.passed < r.total)               // negative control
13.    IF any language failed OR wrong_rejected = false THEN status <- failed
14.    ELSE IF any infrastructure pending THEN status <- pending_provider_outage
15.    ELSE IF some language passed THEN status <- verified
16.    ELSE status <- unverified
17.    V[p] <- (hash(p), status, per-language results, timestamp); save checkpoint
```

## Idempotent Dataset Import

Source: `_upsert` and `import_bundle` in `backend/app/data/importer.py`. All entities are imported in one transaction. With `commit = false`, the same transaction is rolled back, which gives a dry run that knows the state of the database.

```text
ALGORITHM UpsertTable
INPUT : table T, key columns K, hash column h (optional), incoming rows R
OUTPUT: statistics (inserted, updated, unchanged, skipped)
1. E <- map key(row) -> (hash, verification_status, compared columns) for rows in T
2. FOR each row r in R:
3.     k <- key(r)
4.     IF k not in E THEN queue r for insert; CONTINUE
5.     IF h is absent THEN                                  // link / test tables
6.         changed <- columns whose stored value differs from r
7.         IF changed is empty THEN unchanged++ ELSE UPDATE changed; updated++
8.     ELSE IF E[k].hash = r.h THEN unchanged++              // content identical
9.     ELSE IF rank(E[k].verification) > rank(r.verification) THEN skipped++
                                                         // never downgrade
10.    ELSE UPDATE all non-key columns; updated++
11. INSERT queued rows in chunks of 500
12. RETURN statistics      // a second run with the same R gives only "unchanged"
```

## Reference Complexity Ranking

Source: `reference_rank` in `backend/app/domain/coding_scoring.py`. It turns a problem's expected-complexity text into an ordinal rank on the scale O(1)=0, O(log n)=1, O(n)=2, O(n log n)=3, O(n^2)=4, O(n^3)=5, O(2^n)=6.

```text
ALGORITHM ReferenceRank
INPUT : text t (e.g. "O(V + E) per query, O(n log n) build")
OUTPUT: rank in 0..6
1. bodies <- contents of every "O(" ... matching ")" in lower-case t
2. IF bodies is empty THEN RETURN SingleRank(t)
3. FOR each body b:
4.     replace every identifier except log and sqrt by n   // one input size
5.     split b on top-level "+" into terms
6.     rank(b) <- max over terms of SingleRank("o(" + term + ")")
7.     IF b is followed by "per call / per operation / per query ..." THEN
8.         rank(b) <- TimesN(rank(b))     // cost applies to each of n operations
9. RETURN max over bodies of rank(b)                       // largest cost wins

SingleRank(r): 2^n or n! -> 6; n^3 -> 5; n^2, n*n, n*m -> 4; n log n -> 3;
               log n -> 1; O(1) -> 0; otherwise -> 2
TimesN(k):     0 -> 2; 1 -> 3; 2 -> 4; 3 -> 4; 4 -> 5; 5 -> 5; 6 -> 6
```
