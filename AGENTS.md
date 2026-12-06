# AGENTS.md

## 1. Project Identity

Project: The Impact of Database Normalization on Storage Efficiency and Data Redundancy

Course: Advanced Database

Repository: ADB2026_Final

This project investigates the relationship between database normalization, storage efficiency, data redundancy, query complexity, and analytical query performance.

The research is inspired by Taipalus (2025) and uses TPC-H v3.0.1 as the standardized source of data and analytical workloads.

This is a TPC-H-based experimental study, not an official TPC-H-compliant benchmark.

## 2. Research Objectives

The project aims to evaluate:

- Storage requirements across different normalization levels.
- Redundancy introduced by partial and transitive dependencies.
- Changes in schema and query complexity.
- Effects of logical database design on query execution performance.

Prioritize faithful experimental methodology and reproducibility.

Do not introduce new normalization algorithms or expand the research scope without explicit approval.

Treat published findings as reference observations rather than outcomes that our experiments must reproduce.

## 3. Established Development Environment

The M0 environment checkpoint established:

- Platform: Native Windows.
- Editor: Visual Studio Code.
- Database server: MySQL 9.3.0.
- Database client: MySQL Workbench 8.0.42.
- Python: 3.15.2.
- Python environment: Project-local .venv.
- MySQL connector: mysql-connector-python 26.10.0.
- Environment configuration: python-dotenv 1.2.4.
- Available C compiler: MSVC x64 19.52.37029.
- Available build utility: NMAKE 14.52.37029.0.
- Version control: Git.

The existing MSVC toolchain is the first candidate for compiling DBGEN and QGEN. M0 verified the compiler and build utility by absolute path. Verify that they are available in the current shell before building.

DBGEN and QGEN compilation and QGEN output compatibility with the MySQL dialect remain unverified. See the [TPC-H artifact manifest](docs/tpch_artifact_manifest.md) for the existing build files and dialect evidence.

Do not introduce WSL, Docker, remote database servers, or additional system-level dependencies without explicit approval.

Verify environment assumptions before relying on them.

## 4. Research Scope

### Included

- TPC-H data generation using DBGEN.
- TPC-H analytical query generation using QGEN.
- Original eight-table TPC-H schema.
- Formally justified normalization variants.
- Data and query correctness verification.
- Storage and index measurements.
- Redundancy measurements.
- Query complexity analysis.
- Query execution latency.
- Complete query-suite execution time.
- Concurrent read-only throughput, subject to feasibility and approval.

### Outside Current Scope

- New normalization algorithms.
- Mixed read/write workloads.
- TPC-H refresh functions RF1 and RF2.
- Energy consumption measurements.
- Official TPC-H performance certification.
- Uncontrolled comparisons between database management systems.

Do not silently expand the scope.

## 5. Source and Artifact Preservation

Treat the original TPC-H toolkit under vendor/ as immutable third-party material.

The supplied package and specification identify revision 3.0.1. The generator release header identifies version 3.0.0.0.

Preserve both version identifiers.

Do not modify version headers to force consistency.

Perform compilation, compatibility patches, and generated outputs in a separate working directory.

For any required source modification:

1. Explain the compatibility problem.
2. Preserve the original source.
3. Record the exact patch.
4. Justify why the modification is necessary.
5. Verify that it does not unintentionally alter data or query semantics.

Respect the toolkit's redistribution license.

Do not commit third-party source materials unless redistribution has been explicitly reviewed and approved.

## 6. Repository Organization

Preserve the existing repository structure.

Use directories according to their established purposes:

- references/: Reference papers and specifications.
- vendor/: Original third-party materials.
- data/: Generated datasets.
- config/: Shareable experimental configuration.
- sql/: Schema and data population scripts.
- scripts/: Development and automation scripts.
- queries/: Original and adapted query implementations.
- benchmark/: Benchmark execution framework.
- analysis/: Statistical analysis and visualization.
- results/: Experimental outputs.
- tests/: Automated verification.
- docs/: Research and development documentation.
- docs/milestones/: Milestone reports.

Do not create speculative implementation files for future milestones.

Avoid restructuring existing directories without a demonstrated need.

## 7. Database Access and Security

Use the existing project-local connection configuration.

The M0 development configuration uses:

- Host: 127.0.0.1.
- Port: 3306.
- Account: tpch_dev.
- Database: tpch_m0.

The user confirmed that the M0 account has read-only access scoped to the M0 database. See the [accepted M0 report](docs/milestones/M0_environment_setup.md) for the authentication and grant evidence.

Do not assume that this account has permissions to create or populate future experimental schemas.

Request explicit authorization before additional database privileges or accounts are provisioned.

Use .env for local credentials and .env.example for shareable configuration.

Never:

- Commit credentials.
- Print passwords.
- Expose the contents of .env.
- Pass passwords through command-line arguments.
- Automatically reset database accounts.
- Modify unrelated databases.
- Modify global MySQL settings without approval.
- Execute destructive database operations without explicit authorization.

Use parameterized SQL for externally supplied data values where applicable.

Validate dynamic SQL identifiers separately.

## 8. Dataset Generation

Generate all normalization variants from the same verified source dataset for a given scale factor.

Record:

- TPC-H package and generator versions.
- Build configuration.
- Generator commands.
- Scale factor.
- Relevant random seeds or generation parameters.
- Generated filenames.
- File sizes.
- SHA-256 hashes.
- Exact row counts.

Use a small pilot dataset before attempting larger experimental datasets.

The approved development pilot is SF 0.01, conditional on generator support.
M1 verified this scale with the native Windows build.

Use SF 0.01 and SF 1 for the approved formal experiments. SF 1 also
supplies intermediate integration and supplied-answer qualification.
SF 10 construction and workload execution are deferred future work.
SF 100 and larger scales are outside the current scope. Generating,
loading, or formally measuring a dataset requires authorization for
the relevant milestone.

Do not mix results from different scale factors without explicitly labeling the distinction.

## 9. Database Normalization Requirements

The original TPC-H schema is the reference database.

Do not assume its highest normal form before conducting dependency analysis.

Before implementing alternative schemas:

1. Identify candidate keys.
2. Identify functional dependencies.
3. Identify relevant multivalued dependencies.
4. Determine the applicable normal forms.
5. Justify every decomposition or controlled denormalization.
6. Establish information preservation and lossless reconstruction.
7. Document constraints and dependency preservation.

Do not label schemas 1NF, 2NF, 3NF, BCNF, or 4NF unless the designation is supported by formal analysis.

Preserve all original business facts, including entities that do not participate in orders or line items.

Do not remove information merely to simplify joins or improve benchmark performance.

All experimental schemas must represent equivalent underlying information.

## 10. Query Implementation and Correctness

Use the 22 TPC-H analytical queries as the intended workload.

Preserve:

- Business semantics.
- Substitution parameters.
- Filtering conditions.
- Join semantics.
- Aggregation behavior.
- Result multiplicity.
- Ordering requirements.
- Result limits.
- NULL handling.
- Numeric precision requirements.

Document every MySQL-specific adaptation and schema-specific query rewrite.

Validate the original schema's queries against the appropriate TPC-H reference answers using the qualification dataset and default parameters.

Validate experimental schema variants against the original schema using identical data and substitution parameters.

Use an explicit result-comparison policy covering ordering, duplicate rows, ties, and numerical precision.

Do not benchmark queries whose correctness has not been established.

Never silently skip failing queries.

## 11. Experimental Methodology

The primary controlled comparison is between alternative logical schemas within the same MySQL environment.

Keep the following factors consistent or explicitly document differences:

- Underlying source data.
- Dataset scale.
- Query semantics.
- Query parameter sets.
- Hardware.
- MySQL version.
- Storage engine.
- Indexing policy.
- Database configuration.
- Session configuration.
- Cache and warm-up conditions.
- Concurrency.
- Repetition count.
- Measurement boundaries.

Do not arbitrarily add indexes to favor one schema.

Record schema-dependent indexing differences when they are necessary.

Use execution plans to explain performance differences, not merely to report execution times.

Do not treat repeated attribute values as redundant facts without an appropriate dependency-based justification.

## 12. Storage Measurement

Distinguish:

- Table count.
- Exact row count.
- Allocated table storage.
- Secondary-index storage.
- Total allocated storage.
- Logical redundancy.
- Physical storage overhead.

Account for InnoDB's clustered-index storage structure.

Do not present MySQL metadata estimates as exact physical byte measurements without qualification.

Document the measurement method and its limitations.

## 13. Performance Measurement

The proposed primary performance metrics are:

- Per-query execution latency.
- Complete query-suite execution time.
- Relative speedup.
- Variability across repeated executions.

Concurrent read-only query throughput is a secondary experimental metric.

Use a monotonic high-resolution clock for client-side timing.

Define and document whether measurements include result retrieval and processing.

Keep correctness checks and EXPLAIN ANALYZE instrumentation separate from primary timing runs.

Preserve raw measurements.

Report failures and timeouts explicitly.

Do not fabricate, selectively omit, or silently replace experimental results.

Do not report official QphH@Size scores unless the full TPC-H compliance requirements have been established.

## 14. Implementation Standards

Prefer simple, modular, maintainable implementations.

All scripts should:

- Resolve paths reliably.
- Avoid unnecessary machine-specific absolute paths.
- Validate input configuration.
- Handle failures explicitly.
- Return meaningful exit codes.
- Avoid exposing credentials.
- Produce reproducible outputs.

Use the existing project-local Python environment.

Do not introduce unnecessary dependencies.

Document dependency changes and their justification.

## 15. Verification Standards

Separate:

- Offline unit tests.
- Integration tests.
- Data integrity tests.
- Query correctness tests.
- Scientific performance experiments.

A script's existence does not prove that its functionality works.

A successful build does not prove numerical or semantic correctness.

A successful TCP connection does not prove successful database authentication.

Report verification status using:

- PASS
- FAIL
- NOT RUN
- BLOCKED

Distinguish directly verified evidence from user-reported or user-confirmed information.

Do not claim completion for unexecuted tests.

## 16. Development Milestones

M0 — Workspace onboarding and environment verification.

Status: Completed and accepted.

Accepted checkpoint:
b23f70d725528be22a08458625b92eba9c86b395

M1 — TPC-H toolkit compilation and pilot dataset generation.

M2 — Original eight-table TPC-H database implementation.

The M0 report recommends planning a reproducible load during M1. Schema creation, data loading, and baseline database validation belong to M2.

M3 — Dependency analysis and normalization variant design.

M4 — Query adaptation and correctness verification.

M5 — Formal experimental evaluation.

M6 — Analysis, interpretation, and final reporting.

Work only on the currently authorized milestone.

M0 is the latest accepted milestone. M1 and subsequent milestones require separate authorization.

Do not begin subsequent milestones without explicit approval.

The existence of a roadmap does not constitute authorization to implement all milestones.

## 17. Git Workflow

Inspect repository status before modifying files.

Preserve unrelated user changes.

Never automatically discard, reset, or overwrite existing work.

Prefer milestone-specific feature branches for substantial development after M0.

Do not stage unrelated files.

Before requesting commit approval:

1. Run relevant tests.
2. Run git diff --check.
3. Review intended changes.
4. Verify Git exclusions.
5. Review credentials and artifact hygiene.
6. Update the milestone report.

Commit and push only when explicitly authorized.

Do not force-push or rewrite shared Git history without separate approval.

## 18. Documentation and Reporting

Maintain a milestone report under docs/milestones/ for each development phase.

Each report should contain:

- Milestone objectives.
- Initial repository state.
- Approved scope.
- Implementation details.
- Files created and modified.
- Commands executed.
- Verification results.
- Research decisions.
- Deviations from reference methodology.
- Open issues and limitations.
- Acceptance checklist.
- Git status.
- Recommended next steps.

Clearly distinguish confirmed facts, proposed decisions, assumptions, and unresolved issues.

## 19. Agent Operating Procedure

For every authorized milestone:

1. Read AGENTS.md.
2. Inspect the current repository and relevant checkpoint reports.
3. Identify the authorized scope.
4. Review available artifacts and existing implementations.
5. Establish an implementation plan.
6. Resolve material methodological uncertainties before coding.
7. Implement only approved work.
8. Execute appropriate verification.
9. Update documentation.
10. Report readiness for milestone acceptance.

Continue independent, non-destructive tasks when another task is blocked.

Request approval before sensitive system changes, destructive operations, scientific scope changes, or milestone transitions.

Do not manufacture evidence to satisfy acceptance criteria.

Research correctness and reproducibility take priority over implementation speed.
