# M0 — Workspace onboarding and environment verification

**Checkpoint: 2026-12-05 · Complete**

M0 establishes the native Windows workspace and verifies local tooling before
experiments begin. A local MySQL 9.3.0 handshake succeeded, and the user
provided a passing authenticated smoke test. Workbench confirmed InnoDB
availability and the server settings. The user subsequently confirmed the
exact-schema grant correction and follow-up checks were done.

## Workspace audit

The workspace is `C:\Users\User\Documents\GitHub\ADB2026_Final`.
It started on `main` at `3cbbb1e` (Initial commit), tracking `origin/main`.
The fetch and push remote is `https://github.com/Akilis18/ADB2026_Final.git`.
The sole tracked file was the one-line README. The existing `.gitignore`
and `requirements.txt` were untracked, and the top-level directory layout,
SQL subdirectories, `.venv`, ignored vendor package, and reference PDFs were
already present. No root `AGENTS.md` or conflicting instructions were found.

The layout and original extraction were retained. Added `docs/milestones/`,
the dotenv example, Python smoke test, unit tests, and M0 documentation.
Extended the existing ignore rules and pinned the two locally verified
dependencies. Empty workspace directories are local until they contain
trackable project files. During onboarding, no files were staged or committed.

## Environment

| Component | Verification |
| --- | --- |
| Windows | Build 26300, edition Core, display version 26H2 |
| PowerShell | Windows PowerShell 5.1.26100.9818 |
| Git | 2.56.1.windows.1 on PATH |
| Python | Python and `py` report 3.15.2 on PATH. Existing `.venv` uses Python 3.15.2, AMD64 |
| Python packages | `mysql-connector-python` 26.10.0 and `python-dotenv` 1.2.4 installed in `.venv` |
| VS Code | 1.148.0 x64 via `code` on PATH. A Crashpad access-denied diagnostic accompanied the version output |
| MySQL Server | Service `MySQL93` running. Installed `mysqld.exe` and TCP handshake both report 9.3.0 |
| MySQL client | `C:/Program Files/MySQL/MySQL Server 9.3/bin/mysql.exe` reports 9.3.0. Outside PATH |
| MySQL Workbench | 8.0.42 from executable metadata, installed outside PATH. The user confirmed authenticated operation |
| Native compiler and build tool | Visual Studio Build Tools x64 MSVC 19.52.37029 and NMAKE 14.52.37029.0 answered help commands by absolute path. Visual Studio 2022 Community also contains MSVC tools |
| GNU alternatives | GCC, GNU Make, MinGW-w64, and MSYS2 were not detected on PATH or in the checked default locations |

The user initially reported Workbench installation, VS Code use, and toolkit
extraction. Each is now supported by local file or version evidence. See the
[artifact manifest](../tpch_artifact_manifest.md) for the version distinction,
file hashes, license terms, and proposed MSVC build route. Toolkit compilation
and experiment work are outside M0.

### Authenticated Workbench results

The environment audit directly verified installed software, local toolkit
files, and the unauthenticated MySQL greeting. The authenticated results below
come from the user's Workbench output and Python smoke-test transcript. The
user reported running the read-only checks as `tpch_dev@127.0.0.1` on MySQL
9.3.0 with `tpch_m0` selected.

| Check | Observed value |
| --- | --- |
| InnoDB support | `DEFAULT` |
| `innodb_buffer_pool_size` | 134,217,728 bytes (128 MiB) |
| `transaction_isolation` | `REPEATABLE-READ` |
| `local_infile` | `0` |
| `secure_file_priv` | `C:\ProgramData\MySQL\MySQL Server 9.3\Uploads\` |
| `partial_revokes` | `0` |

The initial `SHOW GRANTS` output showed `USAGE ON *.*` and
`` SELECT ON `tpch_m0`.* ``. With `partial_revokes = 0`, the underscore was
a wildcard. The user confirmed completion of the administrator grant
correction to `` `tpch\_m0`.* ``, the grant check, and the smoke-test rerun.
The user confirmed completion without supplying a post-change transcript.

## Commands and results

| Commands or probes | Result |
| --- | --- |
| `Get-Location`, `git status --short --branch`, `git log -1 --oneline`, `git remote -v`, `git ls-files`, `Get-ChildItem`, `rg --files`, `Get-Content` | PASS. Repository, initial files, and layout inspected |
| `[Environment]::OSVersion.VersionString`, `$PSVersionTable.PSVersion`, `git --version`, `python --version`, `py --version`, `code --version`, `Get-Command` | PASS. Versions and PATH availability recorded |
| `Get-FileHash` and ZIP entry SHA-256 comparison | PASS. Reference PDF matches bundled specification. Four generator files match the original ZIP |
| `Get-Service *mysql*`, installed `mysql.exe --version` and `mysqld.exe --version`, PowerShell TCP connect and Python protocol greeting read on `127.0.0.1:3306` | PASS. Connection opened and the live MySQL greeting reported 9.3.0. Greeting probe exit 0 |
| Visual Studio `vswhere.exe` with `-requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64`, then `cl.exe /?` and `nmake.exe /?` by absolute path | PASS. Both tool commands exited 0 |
| `& .venv/Scripts/python.exe -VV`, `& .venv/Scripts/python.exe -m pip show mysql-connector-python python-dotenv`, `& .venv/Scripts/python.exe -m pip check` | PASS. Dependencies already installed, pip check exit 0 |
| `git check-ignore -v -- <ignored path>` and `git check-ignore -q -- <trackable path>` | PASS. Exit 0 for ignored examples and 1 for trackable examples, including `.env.example`, authored SQL, scripts, tests, and docs |
| `& .venv/Scripts/python.exe -m unittest discover -s tests -v` | PASS. Four offline tests, exit 0 |
| `& "$root/.venv/Scripts/python.exe" "$root/scripts/test_connection.py"` from the parent directory, with `$root` set to the repository path | PASS for missing-configuration handling, expected exit 1. At the time of this initial probe, `.env` was absent |
| User-run `& .\.venv\Scripts\python.exe .\scripts\test_connection.py` from the repository root | PASS, exit 0. MySQL 9.3.0 authenticated `tpch_dev@127.0.0.1`, selected `tpch_m0`, and completed read-only SQL on port 3306 |
| `git diff --check`, `git status --short --branch --untracked-files=all` | PASS. Diff check exit 0, branch and local changes recorded |

## Manual MySQL setup

1. In MySQL Workbench, open a **Standard (TCP/IP)** connection to
   `127.0.0.1:3306` with your local administrative account. Enter its
   credentials in Workbench.
2. Run the following preflight. If either object already exists, inspect it
   and reuse it if appropriate. Apply only statements needed for new objects,
   and leave existing accounts and permissions as they are until reviewed.

   ```sql
   SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA
   WHERE SCHEMA_NAME = 'tpch_m0';
   SELECT User, Host FROM mysql.user WHERE User = 'tpch_dev';
   SELECT @@GLOBAL.partial_revokes;
   ```

3. For new objects, execute the following in Workbench. Replace the password
   placeholder locally using a properly quoted SQL string. Keep the
   password-bearing SQL out of project files.

   ```sql
   CREATE DATABASE `tpch_m0` CHARACTER SET utf8mb4;
   CREATE USER 'tpch_dev'@'127.0.0.1' IDENTIFIED BY '<LOCAL_PASSWORD>';
   GRANT SELECT ON `tpch\_m0`.* TO 'tpch_dev'@'127.0.0.1';
   SHOW GRANTS FOR 'tpch_dev'@'127.0.0.1';
   ```

   The backslash makes the underscore literal under wildcard grant matching.
   If `partial_revokes` is ON, use the literal identifier `tpch_m0` in the
   GRANT. Verify only the project schema carries an effective privilege.
   [MySQL schema privilege matching](https://dev.mysql.com/doc/refman/8.0/en/grant.html)

4. From the repository root, create the dotenv file if it is absent and open
   it locally. Set the password and adapt the other fields if reusing an
   approved local configuration.

   ```powershell
   if (-not (Test-Path .env)) { Copy-Item .env.example .env }
   notepad.exe .env
   & .venv/Scripts/python.exe scripts/test_connection.py
   $LASTEXITCODE
   ```

5. Open a second Workbench TCP connection as `tpch_dev`, with default schema
   `tpch_m0`. Run the read-only checks below. Record the InnoDB support status,
   effective grants, and configuration values locally.

   ```sql
   SELECT VERSION();
   SELECT @@hostname, @@port, CURRENT_USER(), DATABASE();
   SHOW GRANTS;
   SHOW ENGINES;
   SELECT @@innodb_buffer_pool_size, @@transaction_isolation,
          @@local_infile, @@secure_file_priv;
   ```

## Acceptance checklist

- [x] Existing Git repository inspected and work preserved.
- [x] Workspace structure established and authored files verified trackable.
- [x] Git exclusions verified for credentials, generated data, local dependencies, toolkit files, binaries, and raw logs.
- [x] Original toolkit located. Specification revision verified and generator version recorded separately.
- [x] Artifact manifest and license considerations documented. Vendor files were read only and sampled files match the original ZIP.
- [x] Git, Python, project-local environment, and both dependencies verified.
- [x] Native compiler and build utility verified by executable version banners.
- [x] Local MySQL Server availability and TCP connectivity verified using the protocol greeting.
- [x] Project authentication and development database verified by the user-run smoke test.
- [x] InnoDB availability and server settings recorded from authenticated Workbench results.
- [x] Project-account SELECT scoped to the exact schema, confirmed by the user after correcting the grant.
- [x] Dotenv example provided and credential paths excluded from Git.
- [x] Read-only Python smoke test implemented and its four offline tests pass.
- [x] Live Python connection smoke test passes with exit 0.
- [x] README, manifest, and M0 checkpoint report completed.

## Open decisions and M1

The smoke test confirmed the local connection and account. The user completed
the remaining authenticated checks and grant correction in Workbench.

After M0 acceptance and separate authorization, M1 should validate a native
DBGEN and QGEN build in a separate working copy, select and document a small
baseline scale factor, verify MySQL dialect compatibility, and establish a
reproducible original-schema data load and validation procedure.
