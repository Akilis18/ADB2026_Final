# TPC-H artifact manifest

The original package is at `vendor/TPC-H V3.0.1/TPC-H V3.0.1/`.
Paths below are relative to that directory unless specified. The parent also
contains archive metadata under `__MACOSX/`. The existing nested paths were
retained to preserve the supplied extraction.

The bundled `specification.docx` identifies itself as TPC-H Revision 3.0.1.
The supplied ZIP and extracted package are labeled 3.0.1. The generator's
`dbgen/release.h` declares version 3, release 0, patch 0, build 0. The
header, DBGEN and QGEN entry points, and makefile template match their entries
in the Downloads ZIP by SHA-256. The specification package and generator code
therefore have distinct version identifiers.

| Artifact | Confirmed local paths |
| --- | --- |
| DBGEN source | `dbgen/driver.c`, `build.c`, `print.c`, and supporting C files and headers in `dbgen/` |
| QGEN source | `dbgen/qgen.c`, `varsub.c`, `tpcd.h`, and shared sources in `dbgen/` |
| Build and porting notes | `dbgen/README`, `PORTING.NOTES`, `HISTORY` |
| Build template and legacy IDE projects | `dbgen/makefile.suite`, `tpch.sln`, `tpch.vcproj`, `qgen.vcproj`, `tpch.dsw`, `dbgen.dsp` |
| Schema and referential integrity | `dbgen/dss.ddl` and `dbgen/dss.ri` |
| Query templates | `dbgen/queries/`, 22 SQL files |
| Toolkit query variants | `dbgen/variants/`, five SQL files for queries 8, 12, 13, 14 and 15 |
| Reference query answers | `dbgen/answers/`, 22 outputs, with check utilities in `dbgen/check_answers/` |
| Reference inputs | `dbgen/dists.dss`, `dbgen/reference/` with 27 command and support files, and `ref_data/` with 8,623 files across eight scale directories |
| License | `EULA.txt` |
| Benchmark specification | `specification.pdf` and `specification.docx` |
| Separate reference copies | `references/TPC-H_v3.0.1.pdf` (same SHA-256 as the bundled PDF) and `references/2501.07449v1.pdf` |

The package includes the requested artifact categories. Windows DBGEN and QGEN
executables and a supported MySQL QGEN dialect setting were not found. The supplied
`qgen.vcproj` uses the SQL Server dialect for its legacy debug build.

## SHA-256

| File | SHA-256 |
| --- | --- |
| `EULA.txt` | `1171fea59c4472ebd04cdb87d77d6652949fe8bc77d2601248e3c3e68bcdb6b9` |
| `specification.pdf` | `9274d6ee5cbb2071bbb8a2cf71716e212db01c237e3d6fd2b2e9e9014a1fa3b3` |
| `dbgen/release.h` | `c44582a90a77b0818d313174f9f0763021f14dd0e2eaa83a6f2a926e28da6519` |
| `dbgen/driver.c` | `38840ad57d7e73a0996aafd6b3eb7102339444d69a8bf84029682b9597bc0201` |
| `dbgen/qgen.c` | `4a8e6ed50702bcbc718d54b0985148567bbc437dc2bbdbeef362c3110ba80dc6` |
| `dbgen/makefile.suite` | `109c00ac19b66b90411d6667706df7c05ad6a41679f5c517072f1a11c7a82a87` |

## Windows build readiness

Start with the existing native x64 MSVC toolchain in a Developer PowerShell
or x64 Native Tools Command Prompt. For a future build, use a separate working
copy and retarget the legacy Visual Studio projects or define an MSVC build
using their source lists. The GNU-oriented template expects compiler, machine,
database dialect, and workload settings, plus Windows-specific output and
library settings. Some maintenance targets use POSIX utilities. MSYS2 UCRT64
with native GCC and GNU Make is an alternative if the project selects that
route. Verify the `WIN32` branches, 64-bit types and file behavior, and QGEN's
MySQL SQL compatibility as part of the later build. No generator build was
attempted in M0.

## Redistribution

Keep the original package local pending review of the bundled EULA. Its limited
sublicense clauses address the terms accompanying originals and modifications,
required notices, and restrictions on fees. Review those terms before sharing
the toolkit or derivatives. The ignore rules exclude the original package and
local reference PDFs. This audit only read and hashed vendor files.
