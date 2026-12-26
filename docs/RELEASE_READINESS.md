# Release readiness — SIRM-Core v0.2.0

## Stable release identity

- Previous stable release: `v0.1.0` (preserve its tag, GitHub release, and Zenodo record).
- Target stable package version: `0.2.0`.
- Intended Git tag and GitHub release: `v0.2.0` (stable; not a pre-release).
- `0.2.0rc1` was an internal validation build only; no RC tag or GitHub pre-release was published.
- Stable-version branch: `release/v0.2.0`, based on main commit `559e681eb1c773226bc7fc0a08841f839d711a09`.
- Candidate implementation merged through PR [#14](https://github.com/RFT-SIRM/SIRM-Core/pull/14), code merge commit `53b32e2a645c025ab0f2db5fd7a968c664027162`.
- ARITHION remains pinned to `v0.2.1` / `57f6454d4caecd32f795beae703561c881d8bdf8`.
- Do not modify the existing `v0.1.0` tag, GitHub release, or Zenodo record.

## Previously completed implementation acceptance

The implementation acceptance was completed on PR #14 head `174decedc09c59699d16e4f5a928d3f726b43fc6` and code merge commit `53b32e2a645c025ab0f2db5fd7a968c664027162`. PRs #15 and #16 changed documentation only. The stable-version branch must pass the same acceptance checks with package version `0.2.0`.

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
- [ ] The stable-version branch passes the full five-version matrix, package build, dependency audit, isolated wheel install, and CodeQL with package version `0.2.0`.
- [ ] After stable tag `v0.2.0` is published, the release workflow attaches the stable wheel, sdist, and SHA-256 checksums.
- [x] README, changelog, license boundary, API limitations, audit limitations, and benchmark scope match the implementation.
- [x] Exact candidate source SHA, CI runs, artifact digests, and distribution checksums are recorded below.

## CI evidence for implementation and release base

Implementation checks ran on commit `53b32e2a645c025ab0f2db5fd7a968c664027162` (PR #14 merge). The release-base main commit `559e681eb1c773226bc7fc0a08841f839d711a09` also passed the complete existing checks:

- Main checks: [run #51867010788](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867010788) — success.
- Main CodeQL: [run #51867010750](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867010750) — success.

The implementation workflow passed Python 3.11–3.15, all tests, demonstration, benchmark, dependency audit, source/wheel build, `twine check`, isolated wheel installation, packaged CLI/UI smoke tests, checksums, and artifact upload. CodeQL completed successfully. The latest main run [#51867949841](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867949841) and CodeQL run [#51867949820](https://github.com/RFT-SIRM/SIRM-Core/actions/runs/51867949820) also passed on release-base commit `559e681eb1c773226bc7fc0a08841f839d711a09`.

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

## Previously verified RC build artifact (not the stable 0.2.0 distribution)

The implementation validation workflow #51867010788 uploaded artifact `17879819782` (`sirm-core-distributions`) for `0.2.0rc1`. This validates the implementation only; it is not the stable `0.2.0` distribution.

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

## Stable release publication

Before publishing stable tag `v0.2.0`, complete these release actions:

- [ ] Pass all five Python matrix jobs and package/CodeQL jobs on the `release/v0.2.0` branch with package version `0.2.0`.
- [ ] Review external deployment ingress end-to-end: TLS, authentication, authorization, tenant separation, quotas, request limits, persistent storage, and audit delivery. The gateway is outside this repository; do not infer its security from the loopback-only package listener.
- [ ] Agree an operational policy for audit retention, scheduled off-host backups, encryption/key management, restore drills, and chain-preserving archival. The current package provides manual verified backups only.
- [ ] Review BUSL-1.1 ownership and production-use terms with qualified counsel before accepting production customers. Additional Use Grant is currently None.
- [ ] Ensure release notes distinguish exact computation, kernel checking, conditional proofs, unsupported operations, and rejected tasks.
- [ ] Configure required branch status checks, PR-only main updates, force-push restrictions, and deletion protection.
- [ ] Merge the green stable-version PR into `main`; create tag `v0.2.0` from that exact merge commit.
- [ ] Publish a non-pre-release GitHub Release `v0.2.0`; verify that the release workflow attaches the stable wheel, sdist, and SHA-256 checksums.
- [ ] Upload the exact `v0.2.0` source archive to Zenodo as a new version of the existing software record; preserve the previous `v0.1.0` version/DOI and verify the new version DOI and concept DOI relationship.

## Administrative controls and known gaps

- The repository's `main` branch was observed with branch protection disabled and no required status checks. The GitHub protection endpoint returned 403 to the current integration, so the setting could not be changed here. Configure the rules in GitHub repository settings before treating this as a production governance control.
- GitHub vulnerability-alert and code-scanning alert endpoints were not accessible through the current integration. A successful `pip-audit` and CodeQL workflow run do not establish that GitHub has no existing Dependabot or code-scanning alert records.
- The remote deployment ingress is outside the source tree and was not inspected as part of this candidate.
- The audit database and manually created backup are not encrypted by the package. Apply encrypted persistent storage and separate off-host backup controls in deployment.
- No live model-provider adapters, remote authentication, tenant isolation, or provider cost accounting are implemented in this repository.
- The deterministic benchmark is not a matched model-only versus model-plus-SIRM comparison and does not prove real-world system reliability.
- The release workflow is configured for published GitHub releases. Stable `v0.2.0` asset attachment remains unverified until the stable release is published.

## Stable release record

- Stable-version branch: `release/v0.2.0`
- Stable metadata branch commit: pending
- Stable PR: pending
- Stable main merge commit: pending
- Stable CI and CodeQL: pending
- Intended stable Git tag: `v0.2.0`
- GitHub stable release URL: pending
- Stable wheel/sdist/checksum assets: pending
- Zenodo version DOI: pending
- Previous `v0.1.0` release and DOI: preserve unchanged.
