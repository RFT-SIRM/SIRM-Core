# Release readiness — SIRM-Core

## Candidate identity

- Stable release already published: `v0.1.0`.
- Candidate target: package version `0.2.0rc1`, Git tag/release `v0.2.0-rc.1`.
- Candidate is a GitHub pre-release, not the stable `v0.2.0` release.
- ARITHION remains pinned to `v0.2.1` / `57f6454d4caecd32f795beae703561c881d8bdf8`.
- Do not modify the existing `v0.1.0` tag or release.

## Candidate acceptance

The candidate may be published as a GitHub pre-release only when all items below pass on the exact commit that will be tagged.

- [ ] Python 3.11, 3.12, 3.13, 3.14, and 3.15 compile and full test suite pass.
- [ ] The deterministic CLI demonstration passes on the full matrix.
- [ ] The 18-case adversarial benchmark passes on the full matrix; false acceptance remains zero.
- [ ] Dependency audit completes with no unresolved vulnerability reported by pip-audit for the shipped environment.
- [ ] CodeQL analysis completes successfully and uploads its results.
- [ ] Source distribution and wheel build successfully.
- [ ] `twine check` accepts both package artifacts.
- [ ] The built wheel installs in a clean virtual environment outside the repository checkout.
- [ ] The installed wheel can execute the CLI demo and load the packaged dashboard.
- [ ] `pyproject.toml`, `src/sirm_core/__init__.py`, `CITATION.cff`, and `.zenodo.json` carry the same PEP 440 version.
- [ ] Release workflow validates the tag/package version match and attaches wheel, sdist, and SHA-256 checksums.
- [ ] README, changelog, license boundary, API limitations, audit limitations, and benchmark scope match the implementation.
- [ ] Exact main commit, CI run, artifact digests, and candidate tag are recorded in this document or the release notes.

## Stable release promotion

A successful RC does not automatically authorize a stable release. Before promoting to `v0.2.0`:

- [ ] Resolve every issue found during RC testing and rerun the full candidate acceptance on the final stable commit.
- [ ] Review external deployment ingress end-to-end: TLS, authentication, authorization, tenant separation, quotas, request limits, persistent storage, and audit delivery. The gateway is outside this repository; do not infer its security from the loopback-only package listener.
- [ ] Agree an operational policy for audit retention, scheduled off-host backups, encryption/key management, restore drills, and chain-preserving archival. The current package provides manual verified backups only.
- [ ] Review BUSL-1.1 ownership and production-use terms with qualified counsel before accepting production customers. Additional Use Grant is currently None.
- [ ] Ensure release notes distinguish exact computation, kernel checking, conditional proofs, unsupported operations, and rejected tasks.
- [ ] Create the stable tag from the exact green main commit; verify GitHub assets and archive metadata after publication.

## Administrative controls and known gaps

- The repository's `main` branch was observed with branch protection disabled and no required status checks. The current integration could not inspect or change branch protection because the GitHub protection endpoint returned 403. Configure required CI checks and prohibit force-push/delete in repository settings before treating this as a production governance control.
- GitHub vulnerability-alert and code-scanning alert endpoints were not accessible through the current integration. A successful `pip-audit` run does not establish that GitHub has no Dependabot or CodeQL alerts.
- The remote deployment ingress is outside the source tree and was not inspected as part of this candidate.
- The audit database and manually created backup are not encrypted by the package. Apply encrypted persistent storage and separate off-host backup controls in deployment.
- No live model-provider adapters, remote authentication, tenant isolation, or provider cost accounting are implemented in this repository.
- The deterministic benchmark is not a matched model-only versus model-plus-SIRM comparison and does not prove real-world system reliability.

## Candidate record

Update this section after CI and tag creation.

- Branch: `release/v0.2.0-rc.1`
- Candidate commit: pending
- PR: pending
- CI runs: pending
- Package artifact digests: pending
- GitHub pre-release URL: pending
- Stable release: not created
- Zenodo deposition: not created
