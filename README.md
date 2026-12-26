# MLSecOps Course 2026

# MLSecOps Labs: from unit tests to a scanned container image

Four coursework labs (MLSecOps, HSE MIEM, 2026) that take a small FastAPI service from unit tests to a hardened container image. The image is published only after a vulnerability scan passes.

The CI pipeline ran on a private university GitLab with a self-hosted runner. The pipeline files are included for reference but do not run on GitHub.

```
pytest + Bandit -> docker build -> Trivy scan -> publish gate -> docker push
```

## Labs

| Lab | Focus | Outcome |
|---|---|---|
| 1 | FastAPI service, pytest, first CI job | Endpoints `/`, `/health`, `/info`, `/about`, `/greet/{name}`; 5 tests passing; `pip check` clean |
| 2 | Docker | Four Dockerfiles compared; final multi-stage image runs as non-root (UID/GID 10001) with a `HEALTHCHECK`; `ci/verify_docker.py` checks HTTP, UID and health |
| 3 | Self-hosted runner, SAST, publishing | Fixed failing tests and two Bandit findings; image built with Docker-in-Docker and pushed to the registry tagged with the commit SHA |
| 4 | Vulnerability scan as a publish gate | Trivy gate blocks `docker push` on HIGH/CRITICAL findings |

## Lab 2: image size comparison

| Dockerfile | Size (bytes) | Notes |
|---|---|---|
| `Dockerfile.bad` | 1,047,937,292 | Full `python:3.12-bookworm`, copies the whole build context |
| `Dockerfile.improved` | 148,077,342 | Slim base, only the dependencies from `requirements.txt` |
| `Dockerfile.multistage` | 151,087,460 | Dependencies installed in a builder stage, `/opt/venv` copied over |
| `Dockerfile` (final) | 151,091,837 | Adds a non-root user, environment variables and a `HEALTHCHECK` |

The bad image is about 7x larger. Multi-stage did not shrink the image here because all dependencies install from prebuilt wheels, so there was nothing to discard. Its value is control over what ends up in the runtime image.

## Lab 3: defects found and fixed

- Failing tests: `square` returned `number * 2` instead of `number * number`.
- Bandit B105 (hard-coded password string): removed the constant.
- Bandit B306 (insecure `tempfile.mktemp`): replaced with `tempfile.NamedTemporaryFile`.

After the fixes: 12 tests passing and no Bandit issues.

## Lab 4: Trivy publish gate

Full before/after comparison: [docs/trivy-before-after.md](docs/trivy-before-after.md)

`scripts/trivy_gate.sh` reads the Trivy JSON report and decides:

- **Block** (exit 1): at least one HIGH or CRITICAL finding.
- **Stop** (exit 2): report missing, unreadable, or without OS and Python results.
- **Allow**: no HIGH or CRITICAL findings (MEDIUM and below do not block).

The image ID is recorded before the scan and again before `docker push`, so the scanned image is the one that is published. The scanner is Trivy 0.76.2 and the scan is run on the saved image archive.

| Run | Base image | HIGH / CRITICAL | Outcome |
|---|---|---|---|
| Before | `python:3.12-slim-bookworm` (Debian 12.15), pinned by digest | 95 / 2 (97 blocking, all OS packages) | Blocked before `docker push` |
| After | `python:3.12-alpine`, pinned by digest, `apk upgrade` | 0 / 0 | Allowed, published, `/health` returned 200 `healthy` |

Why the base image was switched: many Debian 12 findings had no fixed version available, so package updates could not clear the gate. Debian 13 (trixie) still had 51 HIGH findings in a local preview scan. The user-creation commands changed from `groupadd` and `useradd` to `addgroup` and `adduser`.

## Repository layout

```
app/                  FastAPI application
tests/                pytest tests
Dockerfile            Final multi-stage image (Alpine, non-root, healthcheck)
Dockerfile.bad|improved|multistage   Lab 2 comparison images
ci/                   Lab 2 verification script and CI include
scripts/trivy_gate.sh Lab 4 publish gate
.gitlab-ci.yml        Pipeline (smoke, bandit, publish with Trivy gate)
requirements*.txt     Pinned dependencies
```

## Run locally

```bash
pip install -r requirements-dev.txt
pytest

docker build -t mlsecops-app .
docker run -d --name mlsecops-app -p 127.0.0.1:8000:8000 mlsecops-app
curl http://127.0.0.1:8000/health
```

## Notes

- Lab specifications and instructor materials are not included.
- Container images were published to a private GitLab Container Registry.
