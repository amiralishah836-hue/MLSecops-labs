# Trivy before/after: 97 blocking findings to 0

This is the result of Lab 4: scanning a container image with Trivy before publishing it, blocking publication on HIGH/CRITICAL findings, then fixing the image until the gate passes.

## Publish rule

| Result | Condition | CI behaviour |
|---|---|---|
| Block | At least one HIGH or CRITICAL finding, even with no fix available | Job fails before `docker push` |
| Stop | Report missing, unreadable, or without OS and Python results | Job fails before `docker push` |
| Allow | No HIGH or CRITICAL findings (MEDIUM and below do not block) | Same image is pushed, no rebuild |

The image ID is recorded before the scan and again before `docker push`. If it changed, the job stops.

## Scan conditions (identical in both runs)

| | |
|---|---|
| Scanner | Trivy 0.76.2, `--scanners vuln --list-all-pkgs`, run on the saved image archive |
| Vulnerability DB | `UpdatedAt` 2026-12-19 13:11:26 UTC (same in both runs) |
| Platform | linux/amd64 |

## Results

| | Before | After |
|---|---|---|
| Base image | `python:3.12-slim-bookworm` (Debian 12.15), pinned by digest | `python:3.12-alpine` (Alpine 3.25.1), pinned by digest, plus `apk upgrade` |
| OS packages | 105 packages, 436 findings | 38 packages, **0 findings** |
| Python packages | 16 packages, 12 findings (none HIGH/CRITICAL) | 16 packages, 12 findings (10 MEDIUM, 2 LOW) |
| HIGH | 95 | 0 |
| CRITICAL | 2 | 0 |
| Blocking total | **97** (all in OS packages) | **0** |
| Gate output | `TRIVY GATE: BLOCK - 97 HIGH/CRITICAL findings, publication forbidden` | `TRIVY GATE: ALLOW - no HIGH/CRITICAL findings` |
| Published | No. `docker push` was never reached | Yes, with the commit SHA as tag |

No (vulnerability ID, package) pair with HIGH or CRITICAL severity appears in both reports.

## One finding, traced

- Finding: `CVE-2026-136270` (HIGH) in `libc6`, installed `2.36-9+deb12u14`, fixed in `2.36-9+deb12u15`.
- Source: not installed by the Dockerfile. It comes from the Debian base image, so no application change could remove it.
- After: the package is absent. Alpine uses musl (`musl 1.2.6-r7`) instead of glibc, so `libc6` is not in the 38-package list.

## Why the base image was replaced

1. Updating packages was not enough. Many Debian 12 findings (for example in the Kerberos libraries, SQLite and zlib) had no fixed version, and the rule blocks regardless of fix availability.
2. A local preview scan of `python:3.12-slim-trixie` (Debian 13.8) still reported 51 HIGH findings, so that option was rejected.
3. A preview scan of `python:3.12-alpine` found 4 HIGH findings, all with fixes available (`busybox`, `busybox-binsh`, `ssl_client`, `sqlite-libs`). Adding `apk upgrade --no-cache` to the runtime stage cleared them. The final image has `busybox 1.38.0-r13` and `sqlite-libs 3.54.1-r1`.
4. The Dockerfile needed Alpine-specific changes: `groupadd` and `useradd` became `addgroup` and `adduser`, with the same UID/GID 10001.

## Verification after publishing

The image was pulled from the registry by digest and started with `docker run`. `GET /health` returned HTTP 200 with `{"status":"healthy", ...}`.

## Limitations

- Results depend on the vulnerability database on the scan day. The same image can produce different findings later.
- A finding count says nothing about whether the vulnerable code is reachable in this application.
- Only one scanner was used, and only on linux/amd64.
- Alpine uses musl instead of glibc. Compiled Python dependencies could behave differently, so the `/health` check and the test suite matter after a base image change.
- The pipeline ran on a private GitLab, so reports and registry images are not linked here.