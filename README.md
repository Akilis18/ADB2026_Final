# ADB2026_Final

**The Impact of Database Normalization on Storage Efficiency and Data Redundancy**

This Advanced Database course project studies how normalization affects storage,
data redundancy, schema complexity, query complexity, and query execution
performance. It draws on Toni Taipalus (2025), *On the effects of logical
database design on database size, query complexity, query performance, and
energy consumption*. [Research preprint](https://arxiv.org/abs/2501.07449)

The study uses TPC-H 3.0.1 data and read-only analytical queries to compare the
original schema with normalization variants on local MySQL. DBGEN supplies
benchmark input data and QGEN supplies query parameters and templates. The
course study does not claim official TPC-H compliance. Refresh functions, energy
measurements, and new normalization algorithms are outside the project scope.

The approved formal scales are **SF 0.01** and **SF 1**. SF 0.01
also served as the development pilot, and SF 1 supports supplied-answer
qualification. SF 10 is deferred to future work because of conservative
capacity and transaction-recovery uncertainty. SF 100 and larger scales
are outside the project scope. The [formal experiment matrix](docs/design/m5/two_scale_experiment_matrix.md)
describes the six existing targets and the measurement approval boundary.

M5 is complete within the approved single-client scope: allocated storage,
targeted logical redundancy, native JSON representation, logical and physical
query complexity, formal query latency, and equal-work throughput. Four-client
throughput and optimizer sensitivity are deferred. The experimental execution
gates are closed. The [M5 results](docs/design/m5/final_experimental_results.md)
link to the evidence registry, figure-ready data, and M6 handoff.

## Native Windows setup

Use PowerShell, Git, VS Code, Python, and a local MySQL Server. MySQL Workbench
provides the administrative setup interface. From the repository root, create
the virtual environment if needed and install project-local requirements.

```powershell
if (-not (Test-Path .venv/Scripts/python.exe)) { python -m venv .venv }
& .venv/Scripts/python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Follow the [Workbench setup and verification steps](docs/milestones/M0_environment_setup.md#manual-mysql-setup)
to provision or verify the project account. Open `.env` locally and fill in
`MYSQL_PASSWORD` for that account. The smoke test uses the repository's
`.env` file and expects a loopback host. Keep the password out of Git and
command arguments. For passwords containing spaces or dotenv syntax, use
dotenv quotes as needed.

```powershell
& .venv/Scripts/python.exe -m unittest discover -s tests -v
& .venv/Scripts/python.exe scripts/test_connection.py
```

## Workspace

| Directory | Purpose |
| --- | --- |
| `references/` | Local paper and benchmark specification |
| `vendor/` | Original TPC-H package in its supplied layout |
| `data/`, `results/` | Generated datasets and run output |
| `config/`, `scripts/`, `tests/` | Project configuration, automation, and checks |
| `sql/original/`, `sql/variant_a/`, `sql/variant_b/` | Reserved for project schema definitions |
| `queries/`, `benchmark/`, `analysis/` | Reserved for later workload and analysis work |
| `docs/` | Artifact manifest and milestone reports |

The current milestone is [M0 environment verification](docs/milestones/M0_environment_setup.md).
Local MySQL responds on TCP, and the project-account smoke test passed.
Workbench confirmed InnoDB and the server settings. The project account's
schema grant was narrowed to the exact database during M0.
See the [artifact manifest](docs/tpch_artifact_manifest.md) for toolkit provenance
and native build readiness.
