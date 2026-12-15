# PS5_PT_A1 verification addendum

**All 499 distinct expected file hashes verified.** [Main report and gates](../REPORT.md) · [A1 ledger](../ITERATIONS.md) · [Uniform manifest](uniform.sha256) · [Strict check](uniform.log)

## Deviations

After sealing A1, I passed three manifests with different field separators to one GNU coreutils 9.4 sha256sum invocation. The A1 delivery used one space after the digest. The originals and input lists used two spaces. In that invocation the extra space became part of the following filenames. The combined check exited 1. [Reproduction](mixed.log) · [Exit](mixed.exit)

```text
sha256sum: ' artifacts/ps5/BASELINE.sha256': No such file or directory
sha256sum: WARNING: 211 listed files could not be read
sha256sum: WARNING: 122 listed files could not be read
```

I repeated the checks in this fresh directory, one manifest per invocation. All three returned 0 with [210/210 delivery entries](DELIVERY.sha256.log), [211/211 original entries](originals.sha256.log) and [122/122 inputs](inputs.sha256.log). The earlier quiet success logs (*.check) are empty. They remain on disk with the failed mixed-format reproduction. The [originals list](../originals.sha256) uses the two archived r1 tool paths as specified in the main report. There were no data changes, training retries or test reruns. The nonzero mixed command was a reporting slip.

## Ledger continuation · 16 · 2026-12-15 UTC

After step 15, inspected all separators, reproduced the failure with timeout 180s sha256sum --check --quiet and saved the mixed log. Used timeout 180s sha256sum --check separately on each manifest, verified every output line against the expected path and required every repeated path to have identical expected hashes. Used the existing digests and exact filenames to create uniform.sha256 with two spaces throughout. timeout 180s sha256sum --strict --check verified 499/499. Preserved the sealed A1 ledger, report and manifests. DELIVERY_FINAL.sha256 in the parent directory binds these verified entries and the additional verification receipts.

## Prior art

SFF PS5_PT manifest checks (2026) and NIST FIPS 180-4 (2015) supply SHA-256 verification. GNU coreutils sha256sum 9.4 (2023) supplies the checksum format. This addendum reconciles the existing lists by exact path and expected digest. External sources unverified — lead to check “GNU coreutils 9.4 sha256sum untagged checksum format” and “FIPS 180-4 SHA-256”.

PS5_PT BLOCKED: three-hour training limit reached during ZONE. GRAB never started.
