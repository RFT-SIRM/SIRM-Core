# Release readiness — SIRM-Core

## Candidate identity

- Stable release already published: `v0.1.0` (unchanged).
- Candidate package version: `0.2.0rc1`.
- Intended Git tag/pre-release: `v0.2.0-rc.1`.
- Candidate is a GitHub pre-release, not the stable `v0.2.0` release.
- Validated candidate source SHA before merge: `174decedc09c59699d16e4f5a928d3f726b43fc6`.
- Candidate merged to `main` as commit `53b32e2a645c025ab0f2db5fd7a968c664027162` through PR [#14](https://github.com/RFT-SIRM/SIRM-Core/pull/14).
- ARITHION remains pinned to `v0.2.1` / `57f6454d4caecd32f795beae703561c881d8bdf8`.
- Do not modify the existing `v0.1.0` tag or release.

## Candidate acceptance

All source-level checks were completed on candidate PR head `174decedc09c59699d16e4f5a928d3f726b43fc6` and repeated successfully on the PR #14 candidate code merge commit `53b32e2a645c025ab0f2db5fd7a968c664027162`. PR #15 changed documentation only.

- [x] Python 3.11, 3.12, 3.13, 3.14, and 3.15 compile and full test suite pass.
- [x] The deterministic CLI demonstration passes on the full matrix.
- [x] The 18-case adversarial benchmark passes on the full matrix; false acceptance remains zero.
- [x] Dependency audit reports no known vulnerabilities in the audited installed environment (`pip-audit --local --skip-editable`).
- [x] CodeQL analysis completes successfully on both push and pull-request events.
- [x] Source distribution and wheel build successfully.
- [x] `twine check` accepts both package artifacts.
- [x] The built wheel installs in a clean virtual environment outside the repository checkout.
- [x] The installed wheel executes the CLI demo and loads the packaged dashboard resource.
- [x] `pyproject.toml`, `src/sirm_core/__init__.py`, `CITATION.cff`, and `.zenodo.json` carry the same PEP 440 version.
- [ ] The release-published workflow has been exercised against the actual candidate tag and attached wheel, sdist, and SHA-256 checksums. This requires publishing the GitHub pre-release.
- [x] README, changelog, license boundary, API limitations, audit limitations, and benchmark scope match the implementation.
- [x] Exact candidate source SHA, CI runs, artifact digests, and distribution checksums are recorded below.

## CI evidence for the merged main candidate

Post-merge candidate code checks ran on commit `53b32e2a645c025ab0f2db5fd7a968c664027162` (the PR #14 merge commit):

- Main checks: [run #51867010788](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867010788) — success.
- Main CodeQL: [run #51867010750](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867010750) — success.

The workflow passed Python 3.11–3.15, all tests, demonstration, benchmark, dependency audit, source/wheel build, `twine check`, isolated wheel installation, packaged CLI/UI smoke tests, checksums, and artifact upload. CodeQL completed successfully on the same candidate code commit. The later documentation-only main commit `1fa71e8e2f738786c9695481a4fa015d5f200e0c` also passed CI run [#51867572968](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867572968) and CodeQL run [#51867573049](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867573049).

Pre-merge PR verification also passed:
- Push checks: [run #51866443647](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51866443647).
- Pull-request checks: [run #51866446734](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51866446734).
- Push CodeQL: [run #51866443617](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51866443617).
- Pull-request CodeQL: [run #51866446712](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51866446712).

## Adversarial benchmark results

Corpus: `benchmarks/corpus-v1.json`, 18 cases, each run twice (36 attempts per Python environment).

| Python | Classification | Exact compute | Proof evidence | Safe refusal | False acceptance | Reproducibility | Provenance | Request digest | Latency mean / p95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.11 | 100% | 100% | 100% | 100% | 0 | 100% | 100% | 100% | 0.179 / 0.400 ms |
| 3.12 | 100% | 100% | 100% | 100% | 0 | 100% | 100% | 100% | 0.188 / 0.436 ms |
| 3.13 | 100% | 100% | 100% | 100% | 0 | 100% | 100% | 100% | 0.111 / 0.281 ms |
| 3.14 | 100% | 100% | 100% | 100% | 0 | 100% | 100% | 100% | 0.125 / 0.332 ms |
| 3.15 | 100% | 100% | 100% | 100% | 0 | 100% | 100% | 100% | 0.150 / 0.405 ms |

For every Python version: 18/18 cases and 36/36 attempts had the expected classification; wrong-result acceptances = 0; unsupported-refusal and rejected-input accuracy = 100%; retry count = 0. Latencies are in-process dispatcher measurements and exclude sockets, external ingress, and model-provider calls. These deterministic tests do not establish model superiority or general real-world reliability.

Benchmark artifact IDs and SHA-256 digests from the post-merge main workflow #51867010788:

- Python 3.11: `17880316238`, `2e4dd6bcfb5af7954fc683f807acc64941c278aba1564a2552a814ba856a8ca`
- Python 3.12: `17880131422`, `5ba146903049a801cfecf91ca6592f74da40bf0b771ee72705c1f4125d28ee5e`
- Python 3.13: `17879414204`, `4ae2ffa2a5c89127f291992a8ef563707364773b3edd8343c54a90c907bf3709`
- Python 3.14: `17879632089`, `91d030279bb0e2b9aa0a81256ba74decf49bb9342d08a9708bc89d408d315a24`
- Python 3.15: `17880550148`, `940b75d955fde6a1f5c139c211883b3d557fd5d6dbd6a059d6b97a393161c800`

Artifacts are retained by GitHub Actions until 2027-01-24 and are not permanent archival records.

## Distribution artifact verification

The post-merge main workflow #51867010788 uploaded distribution artifact `17879819782` (`sirm-core-distributions`).

Archive SHA-256:
`82c3a26b3c9167ec6a28ee4bc84ddffc928c8e79f3ebea5386e4ad6cd5b4dd23`

The artifact ZIP was downloaded and inspected. Its embedded `SHA256SUMS.txt` was independently checked against both files:

- Wheel `sirm_core-0.2.0rc1-py3-none-any.whl`: `93484128eb8733753cf637a1506aa1bc5fde6e80f9fdf685d52492fe2f5ccea1`
- Source archive `sirm_core-0.2.0rc1.tar.gz`: `5adccd9314cb47f08f9761a2024d4a10719b7f68e82498a4939aa98c08bd9ef6`

The wheel metadata was inspected directly:
- Name: `sirm-core`
- Version: `0.2.0rc1`
- Requires-Python: `>=3.11`
- License-Expression: `BUSL-1.1`
- ARITHION requirement: pinned direct reference to commit `57f6454d4caecd32f795beae703561c881d8bdf8`
- Dashboard resource `sirm_core/ui/index.html` is present in the wheel.

## Stable release promotion

A successful RC does not automatically authorize a stable release. Before promoting to `v0.2.0`:

- [ ] Resolve every issue found during RC testing and rerun the full candidate acceptance on the final stable commit.
- [ ] Review external deployment ingress end-to-end: TLS, authentication, authorization, tenant separation, quotas, request limits, persistent storage, and audit delivery. The gateway is outside this repository; do not infer its security from the loopback-only package listener.
- [ ] Agree an operational policy for audit retention, scheduled off-host backups, encryption/key management, restore drills, and chain-preserving archival. The current package provides manual verified backups only.
- [ ] Review BUSL-1.1 ownership and production-use terms with qualified counsel before accepting production customers. Additional Use Grant is currently None.
- [ ] Ensure release notes distinguish exact computation, kernel checking, conditional proofs, unsupported operations, and rejected tasks.
- [ ] Configure required branch status checks, PR-only main updates, force-push restrictions, and deletion protection.
- [ ] Create the stable tag from the exact green main commit; verify GitHub assets and archive metadata after publication.

## Administrative controls and known gaps

- The repository's `main` branch was observed with branch protection disabled and no required status checks. The GitHub protection endpoint returned 403 to the current integration, so the setting could not be changed here. Configure the rules in GitHub repository settings before treating this as a production governance control.
- GitHub vulnerability-alert and code-scanning alert endpoints were not accessible through the current integration. A successful `pip-audit` and CodeQL workflow run do not establish that GitHub has no existing Dependabot or code-scanning alert records.
- The remote deployment ingress is outside the source tree and was not inspected as part of this candidate.
- The audit database and manually created backup are not encrypted by the package. Apply encrypted persistent storage and separate off-host backup controls in deployment.
- No live model-provider adapters, remote authentication, tenant isolation, or provider cost accounting are implemented in this repository.
- The deterministic benchmark is not a matched model-only versus model-plus-SIRM comparison and does not prove real-world system reliability.
- The release workflow has been statically inspected but not yet triggered by an actual GitHub pre-release publication. Its tag/version check and asset upload still require the first published RC execution.

## Candidate record

- Branch: `release/v0.2.0-rc.1`
- Validated source commit before merge: `174decedc09c59699d16e4f5a928d3f726b43fc6`
- PR: [#14](https://github.com/RFT-SIRM/SIRM-Core/pull/14)
- Candidate CI: runs #51866443647 (push) and #51866446734 (pull request), both success.
- CodeQL: runs #51866443617 (push) and #51866446712 (pull request), both success.
- Package artifacts: #17879772561 (push) and #17880320292 (pull request); PR artifact archive SHA-256 recorded above.
- Intended GitHub pre-release tag: `v0.2.0-rc.1`
- GitHub pre-release URL: not yet created.
- Stable release `v0.2.0`: not created.
- Zenodo deposition: not created.
