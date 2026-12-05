# M1 — TPC-H toolkit and pilot

**Checkpoint: 2026-12-05 · Implementation and verification complete**

M1 built native Windows x64 DBGEN and QGEN, generated an SF 0.01
pilot, and validated the local data and raw SQL artifacts. The milestone
authorized generator work and M2 load planning. Database construction,
privilege changes, executing workload SQL in MySQL, and benchmark
measurements remain outside its scope.

## Repository baseline and toolkit inventory

The initial tree was clean on `main` at
`d419916193c48b79ccc2f45c4be80433e8d0662e`, with M0 commit
`b23f70d725528be22a08458625b92eba9c86b395` immediately before it.
This work is on `feat/m1-tpch-toolkit` at the same HEAD. The accepted M0
files and `AGENTS.md` were preserved.

The package and specification are revision **3.0.1**. The supplied generator
code reports **3.0.0 build 0**. The [artifact manifest](../tpch_artifact_manifest.md)
lists original toolkit paths and selected hashes. The build records a
126-file DBGEN directory inventory in `build/tpch/source-inventory.json`,
including C sources, headers, distributions, and query templates. The
inventory is captured before copying and compared with a fresh SHA-256
inventory of the original after compilation.

## Windows build and compatibility

The build script discovers an installed Visual Studio C++ toolchain with
`vswhere`. Use `-VisualStudioPath` to select a compatible installation
explicitly. In a child command process it calls
`VsDevCmd.bat -arch=x64 -host_arch=x64`, then checks `nmake /?`.
The installed compiler is MSVC x64 **19.52.37029** (VC tools directory
`14.52.37025`), with NMAKE **14.52.37029.0**.

The toolkit provides a legacy Visual Studio solution and version 8
`.vcproj` files, Windows support in `config.h`, and several UNIX targets in
`makefile.suite`. Its GNU flags and recipe conventions are incompatible
with a direct NMAKE invocation. The build script invokes `cl` directly
using the complete source lists in the makefile and the native Windows and
TPC-H definitions from the toolkit. The Windows QGEN project sets
`SQLSERVER`, and the sources do not define a MySQL dialect. No third-party
file required a patch. The build keeps warnings enabled.

The exact compiler commands, from `build/tpch/source/`, are:

```text
cl /nologo /TC /DWIN32 /DTPCH /DRNG_TEST /Fedbgen.exe driver.c print.c load_stub.c build.c bm_utils.c rnd.c text.c bcd2.c permute.c speed_seed.c rng64.c
cl /nologo /TC /DWIN32 /DTPCH /DSQLSERVER /Feqgen.exe qgen.c varsub.c build.c bm_utils.c rnd.c text.c bcd2.c permute.c speed_seed.c rng64.c
```

| Output in `build/tpch/source/` | Build result | SHA-256 |
| --- | --- | --- |
| `dbgen.exe` | PASS, eight warnings, no errors | `1ef139a20f6c0e44caae241c96460210863aa1fc498a473a7867a610e10ce37c` |
| `qgen.exe` | PASS, two warnings, no errors | `5a9c645b352cf6cdd182cfd37135aa99f4fd2750c611fb8a78500ae7360a334a` |

`dumpbin /headers /dependents` confirmed x64 PE machine type and
`KERNEL32.dll` as the listed dependency of both executables.
`build/tpch/build.log` retains the compiler transcript and
`build/tpch/nmake.log` retains the NMAKE version. C4477 flags legacy
32-bit diagnostic format strings receiving 64-bit values in `driver.c`
and `rnd.c`. DBGEN also reports C4311/C4312 for legacy integer-to-pointer
round trips in `print.c`. The checks below validate pilot outputs. The
warnings still merit review before relying on larger scales or other
generator modes.

## Reproduce the pipeline

Run from the repository root with the existing project `.venv`. In this
workspace Windows PowerShell blocked direct script execution. The command
below permits this reviewed script in its child process.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/build_tpch.ps1
& .venv/Scripts/python.exe scripts/generate_tpch.py --scale-factor 0.01
& .venv/Scripts/python.exe scripts/generate_tpch.py --scale-factor 0.01 --repeat
& .venv/Scripts/python.exe scripts/validate_tpch.py --scale-factor 0.01 --compare-repeat
& .venv/Scripts/python.exe -m unittest discover -s tests -v
```

Generation requires empty or absent output directories. Preserve or move
previous outputs before rerunning a generation command into the same
locations. The repeat run uses a shared query scratch directory under
`build/tpch/repeat/` and records the selected scale there. No system PATH,
execution policy setting, or MySQL setting
was changed.

Both smoke commands printed their generator name, version, and options.
`dbgen.exe -h` returned **1** by design and wrote its usage to stderr.
`qgen.exe -h` returned **0** and wrote usage to stdout. Successful data
and query generation verified the runtime distribution and template paths.
The exact invocations, output destinations, and exit statuses are logged
in each query output directory's `generation.json`.

## Pilot dataset

DBGEN's fractional branch in `driver.c` multiplies SF by 1000, truncates
that multiplier to an integer, rescales base counts with integer division,
and clamps scaled bases to at least one. At SF 0.01, the multiplier is 10.
REGION and NATION retain their fixed lookup sizes. PARTSUPP emits four
rows per part. Each order generates one to seven LINEITEM rows, so the
rough expectation is 60,000 and the exact count comes from the output.
The workspace had about 190 GB free before generation, and automation
requires at least 32 MiB free for a pilot run.

Generation from `data/sf0.01/` used
`dbgen.exe -b <build/tpch/source/dists.dss> -s 0.01` with `DSS_PATH`
explicitly set to the output directory. No table selector or refresh option
was supplied. DBGEN exited **0**. The table contains observed sizes and
hashes of the unedited Windows CRLF files.

| Relation and file stem | Expected rows | Observed rows | Bytes | SHA-256 |
| --- | ---: | ---: | ---: | --- |
| `region` | 5 | 5 | 394 | `f03079aa338c83c784ca11957a1325f262d255ed6fb1e1775a9c2f1645265e9f` |
| `nation` | 25 | 25 | 2,249 | `44c72856538ea7f4aee55c1b164cf14441e64c40081db53005b530a7358f029b` |
| `supplier` | 100 | 100 | 13,895 | `3bf48aa8c3fcf7826a45fe9e60db037142b978df0afbd557744b80404af7a8ef` |
| `customer` | 1,500 | 1,500 | 242,490 | `b40411a7ed76fce610fc4b2cc9493f1a95cd02daa8bb4202dcb46f73f7fb66c9` |
| `part` | 2,000 | 2,000 | 239,134 | `7f3a39f0ccbd532b92ae426335d1552d5cbe93b6b47c208855b14a20e9fd6568` |
| `partsupp` | 8,000 | 8,000 | 1,169,705 | `3a24d8acb62a4cc7b79aad9bd4390ac0bfb0c2a9fb20f4ae80342dc5d5beab5a` |
| `orders` | 15,000 | 15,000 | 1,674,137 | `43bec6e1b4cb503596ad4192d4318cbd3d25b68a0bd3f138328fea5072cf0083` |
| `lineitem` | ≈60,000 | 60,175 | 7,324,425 | `bceea8f5edbc38096e3c6f832d7dfa7345d8c8881d6643f20855bb74080602ed` |

## Generated queries and dialect review

QGEN 3.0.0 build 0 used the untouched numbered toolkit templates with
`DSS_QUERY` set to the copied template directory. Each query runs in
its own QGEN invocation using SF 0.01 and fixed seed **1729**:

```text
qgen.exe -b <build/tpch/source/dists.dss> -s 0.01 -r 1729 -l qNN.parameters.tsv <query-id>
```

All 22 invocations exited **0**. Stdout was saved as `q01.sql` through
`q22.sql` under `build/tpch/queries/sf0.01/` without rewriting it. These
are seeded development substitutions. The qualification run will use
`-d` with SF 1 and a separate dataset. The local
`build/tpch/queries/sf0.01/artifact-manifest.json` records every SQL file, byte count,
SHA-256, template hash, parameter log hash, and logged substitution value.

Static review found `SET ROWCOUNT` and `GO` in all 22 files. A future
MySQL adaptation must preserve the effective ordered result limits for Q2
(100), Q3 (10), Q10 (20), Q18 (100), and Q21 (100). Q1's
`INTERVAL … DAY (3)` requires adapting its precision suffix while
preserving the date offset. Q15's raw SQL creates and drops a view.
Design and validate a read-only equivalent in the query adaptation
milestone. Native compilation and SQL generation passed. MySQL syntax
and result correctness are pending later authorized work.

## Validation and reproducibility

- All eight files are nonempty. Validation checked field counts, pipe
  delimiters, integer and decimal text, printable text, calendar dates,
  and cardinalities. A byte-level check confirmed one trailing pipe before
  each Windows CRLF across all files. LINEITEM quantity is integer text in
  DBGEN output, compatible with the schema's decimal quantity column.
- All primary keys were unique. All reference checks passed, including
  LINEITEM's composite PARTSUPP reference and ORDERS' CUSTOMER reference.
  Each part had four PARTSUPP entries and every order had one to seven
  contiguous line numbers. Validation allows customers without orders.
- The raw workload has exactly Q1–Q22, nonempty SQL, the recorded seed,
  all runtime templates, and one complete parameter log per query.
  No unresolved QGEN directives were found.
- An isolated run under `build/tpch/repeat/` reproduced all eight
  table files, 22 SQL files, and 22 parameter logs byte for byte.
- All ten offline tests passed, including the four M0 tests. The M1 tests
  cover malformed records, duplicate and orphaned keys, unresolved
  substitutions, scale input and cardinalities, scale forwarding, and
  Q11's scale-dependent threshold.

## Approved scale factors and SF 10 feasibility

| Use | Scale | Evidence at this checkpoint |
| --- | --- | --- |
| Development pilot | 0.01, conditional on generator support | Verified with the existing primary and repeat artifacts |
| Intermediate integration and qualification | 1 | Cardinality and Q11 threshold tested offline. Generation and loading remain future work |
| Formal experiments | 10 | Cardinality, argument forwarding to both generators, and Q11 threshold tested offline. Native generation, validation capacity, and database behavior remain unverified at this scale |
| Outside current scope | 100 and larger | No runs planned |

Generation and validation require an explicit `--scale-factor`. The generator
passes the same normalized value to DBGEN and to each seeded QGEN invocation.
Validation checks the recorded scale and seed, recalculates cardinalities
from the generator's fractional or integer scaling rule, and checks Q11's
`0.0001 / SF` threshold in both SQL and the parameter log. At SF 0.01 the
observed threshold is `0.0100000000`; the expected values for SF 1 and 10
are `0.0001000000` and `0.0000100000`. Manifest output is stored with
the corresponding scale's query directory.

The validator streams rows and stores only primary and foreign key columns
in a temporary SQLite database under `build/tpch/`, with a 32 MiB page
cache setting and file-backed temporary storage. SQLite enforces uniqueness
and references, including composite references. Grouped scans verify
PARTSUPP coverage and the LINEITEM sequence for each order. Scratch storage
is cleaned up after validation. The existing SF 0.01 outputs were
revalidated with this implementation and repeat hashes still match.
No generator rerun was needed for this decision update.

The workspace volume had **189,310,377,984 bytes free (176.3 GiB)** when
checked for this update. Windows reported **68,470,730,752 bytes
(63.8 GiB)** of usable physical memory and **32,094,318,592 bytes
(29.9 GiB)** available at that moment. Both availability figures are
point-in-time readings.

SF 10 is expected to produce approximately **86.6 million rows**, of which
about 60 million are LINEITEM. A simple extrapolation from pilot bytes is
about 10.7 GB for raw data. Measure actual sizes because larger keys and
different records affect bytes per row. The generation disk guard allows
30 GiB at SF 10. It covers neither SQLite scratch consumption nor MySQL
storage. Before formal execution, use the authorized SF 1 integration run
to measure validation wall time and peak RAM and scratch disk usage.
Reserve capacity separately for raw data, scratch indexes and journal,
optional repeat outputs, and InnoDB tables, indexes and logs.

At SF 10, per-row Python parsing, SQLite inserts and parent-key lookups,
grouped scans, and the extra file pass for hashing can dominate runtime
even with bounded key memory. If the SF 1 measurement warrants it, allow
a configurable scratch volume, benchmark batched key inserts or
set-based disk-backed FK checks, and combine hashing with the input pass.
Preserve exact duplicate and composite-reference checks under any
optimization. Reassess the Windows build warnings and confirm scale-specific
cardinality, key ranges, and the trial load before using SF 10 for formal
measurements.

## M2 loading plan

1. With M2 authorization, select a dedicated pilot schema and an authorized
   loader with schema-scoped DDL, INSERT, and verification privileges.
   Preserve the read-only M0 account. Use InnoDB. Translate `dss.ddl`
   to signed integer keys and counters at the approved scale, preserving
   widths and nullability for CHAR/VARCHAR, exact DECIMAL(15,2) for
   monetary, quantity and rate values, and DATE for dates. Check key range
   before selecting INT or BIGINT for larger scales.
2. Create and load in dependency order: REGION, NATION, SUPPLIER,
   CUSTOMER, PART, PARTSUPP, ORDERS, LINEITEM. Apply the natural primary
   keys, including `(PS_PARTKEY, PS_SUPPKEY)` and
   `(L_ORDERKEY, L_LINENUMBER)`, and foreign keys from `dss.ri`.
   Keep FK checks enabled and record the indexes used for constraints.
3. Start with a batched parameterized INSERT loader. Parse ASCII input by
   splitting on pipes, consuming exactly one trailing pipe, and preserving
   text spaces. Capture rejects and roll back a failed batch or table
   transaction according to the documented load strategy.
4. If bulk loading is needed, evaluate server-side `LOAD DATA INFILE` as an
   authorized administration operation. M0 observed `local_infile=0` and
   `secure_file_priv` pointing to the MySQL Uploads directory. Server-side
   loading requires `FILE` and placement in the allowed directory. Keep
   those privileges out of the project account. Use explicit field and
   CRLF terminators and account for the terminal pipe with an unused
   final input field or an independently validated import copy. Compare
   row counts and warnings even when the load reports success.
   [MySQL LOAD DATA reference](https://dev.mysql.com/doc/refman/8.4/en/load-data.html)
5. Compare exact counts to this manifest. Verify nullability, data types,
   ranges, uniqueness, FK joins and the composite LINEITEM relationship.
   Keep raw QGEN text available for reviewing future MySQL adaptations.
6. Once query correctness work and the qualification dataset are authorized,
   use the specification's SF 1 qualification population and QGEN
   default parameters. Compare all adapted baseline results with
   `dbgen/answers/` using a documented ordering, duplicates, ties and
   numeric precision policy. The SF 0.01 pilot is for loading and
   integrity checks.

## Acceptance and final Git state

- [x] Baseline checked, feature branch created, native build documented,
  isolated workspace used, and original source inventory unchanged.
- [x] DBGEN and QGEN built, executable hashes and warnings recorded,
  exact build commands preserved, generator smoke tests passed.
- [x] Fractional SF justified and eight table files generated with sizes,
  hashes, row counts, structure, primary keys and references verified.
- [x] Q1–Q22 generated with documented seed and substitutions, raw SQL
  preserved locally, coverage checked and dialect limitations documented.
- [x] Independent output repetition matched, automation and ten passing
  offline tests recorded, Git exclusions verified, and M2 loading plan
  prepared.

The untracked project-authored files are `scripts/build_tpch.ps1`,
`scripts/generate_tpch.py`, `scripts/validate_tpch.py`,
`tests/test_tpch_validation.py`, and this report. `AGENTS.md` and
`README.md` have tracked edits for the approved scale decision.
Generated data, copied toolkit sources,
binaries, logs and raw SQL are ignored. No files are staged. HEAD remains
at the Pre-M1 commit on `feat/m1-tpch-toolkit`.
