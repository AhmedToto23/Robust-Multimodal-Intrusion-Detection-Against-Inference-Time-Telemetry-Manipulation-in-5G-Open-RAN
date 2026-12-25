# Integrity manifests and checksums

> **Note for this repository:** archives and folders under `mamba/` that are described below as present locally are on the original machine only. They are not in Git; see [known gaps](../docs/KNOWN_GAPS.md).

This directory collects the historical checksum and verification manifests in one browsable place. Every historical manifest file here is a **byte-identical copy** of a manifest stored in an original archive or under `mamba/files/`; the originals are preserved unchanged. This `README.md` is an index, not a historical manifest. Where two releases share a filename, the copies are disambiguated by `RC1_` / `RC2_` prefixes. No historical manifest has been overwritten or edited.

| Copy in `manifests/` | Original location | Scope |
|---|---|---|
| `RC1_SHA256SUMS.txt` | `mamba/files/SHA256SUMS.txt` (and `mamba/files/mamba_research_release_candidate.zip`) | 122 hashes for RC1 release candidate |
| `RC2_SHA256SUMS.txt` | `SHA256SUMS.txt` inside `mamba_research_release_candidate_2.zip` (present at `../mamba/mamba_research_release_candidate_2.zip`; historically nested in `mamba/result.zip`) | 938 hashes for RC2 release candidate |
| `RC1_RELEASE_TEST_RESULTS.txt` | `mamba/files/RELEASE_TEST_RESULTS.txt` | RC1 test results (95 tests, mode 1: 95 passed) |
| `RC2_RELEASE_TEST_RESULTS.txt` | `RELEASE_TEST_RESULTS.txt` inside `mamba_research_release_candidate_2.zip` (and historically `mamba/result.zip`) | RC2 test results (100 tests, mode 1: 100 passed; 937/937 hashes unchanged after tests) |
| `RC1_ZIP_ROUNDTRIP_CHECK.txt` | `mamba/files/ZIP_ROUNDTRIP_CHECK.txt` | RC1 archive round-trip verification |
| `POST_RC2_ADDITIONS_SHA256SUMS.txt` | `mamba/report.zip` | Hashes of `experiment_8_closure_record.md` and `experiment_1_proposal.md` |
| `POST_RC2_ADDITIONS_2_SHA256SUMS.txt` | `mamba/result2.zip` | Hash of `experiment_1_review_brief.md` |
| `POST_RC2_ADDITIONS_4_SHA256SUMS.txt` | `mamba/result3.zip` | Hashes of `experiment_8_paper_draft.md` and `erratum_post_rc2_documents.md` |

## Archive inventory (original paths preserved)

Paths marked "present locally" exist in this workspace; paths marked "historical path, not present locally" are preserved here as provenance records from the original manifests and were not found in any local directory, backup, archive or `.git` object.

| Archive | SHA-256 | Contents |
|---|---|---|
| `mamba/files/mamba_research_release_candidate.zip` (RC1, present locally) | `a0e800624bc17fde64c4ed3d4120f4fcf4d9bdadc50f07f9f8c6a6a3ea6d31be` | 123 entries = 121 project files + `SHA256SUMS.txt` + `RELEASE_TEST_RESULTS.txt` |
| `mamba/result.zip` (RC2 outer, historical path, not present locally) → `mamba_research_release_candidate_2.zip` (RC2 inner, present locally at `../mamba/mamba_research_release_candidate_2.zip`) | `682dad761814e71aa774a6dfce2e31771466aad617bd1cb80393c948da780c08` (outer); `7a76f054a085f28e02fd804e6389d90dda5f3bb02a3144baac263e49b6d86136` (inner) | Outer: 13 entries including RC2, Experiment 8 results/records, `SHA256SUMS.txt` (938), `RELEASE_TEST_RESULTS.txt`; RC2 inner: 939 entries = 937 `mamba_research/` project files + 2 root manifests |
| `mamba/report.zip` (historical path, not present locally) | `4853f7b97253c9b27aab88b72381484da91d7776de5c6fd42546eed6fcef1eb2` | `experiment_8_closure_record.md`, `experiment_1_proposal.md`, `POST_RC2_ADDITIONS_SHA256SUMS.txt` |
| `mamba/result2.zip` (historical path, not present locally) | `d183f3d23994279cf27632388b5c7e07c38c77f20b8d926f5e78a3fae53ed649` | `experiment_1_review_brief.md`, `POST_RC2_ADDITIONS_2_SHA256SUMS.txt` |
| `mamba/result3.zip` (historical path, not present locally) | `e112a1e67ed4a0cc22d3894996de0554405bfdc74a683498e8afca06916cad73` | `experiment_8_paper_draft.md`, `POST_RC2_ADDITIONS_4_SHA256SUMS.txt` |
| `mamba.zip` (present locally) | `052934bcef2fee63bbcabdc1016c84a64ea0e84b3e3e3fdacef4bc974fda17f2` | 27 files byte-identical to loose `mamba/` files (redundant snapshot; retained for traceability) |

### RC2 structure and 937 / 938 / 939 / 13 reconciliation

- Historical outer `mamba/result.zip` (`682dad76…`) had **13 entries**, including the inner `mamba_research_release_candidate_2.zip`, `SHA256SUMS.txt` (938 lines) and `RELEASE_TEST_RESULTS.txt` alongside Experiment 8 files.
- Inner `mamba_research_release_candidate_2.zip` (`7a76f054…`, present locally) has **939 entries** = **937 `mamba_research/` project files** + `RELEASE_TEST_RESULTS.txt` + `SHA256SUMS.txt`.
- `RC2_SHA256SUMS.txt` has **938 hashes** = the **937 project files** + `RELEASE_TEST_RESULTS.txt`; all 938 verify, and the file is byte-identical to both the outer and inner `SHA256SUMS.txt`. Subtracting the manifest itself from the inner archive's 939 entries leaves the 938 hashed entries (`SHA256SUMS.txt` does not list itself).
- `RELEASE_TEST_RESULTS.txt` says "937 files" and "937/937 hashes" because it describes the `mamba_research` tree before the test report was appended to `SHA256SUMS.txt`; there is no count contradiction.

## Verification performed (read-only)

- RC1 manifest: 122/122 hashes match the extracted RC1 archive.
- RC2 manifest: 938/938 hashes match the extracted RC2 archive; the closure record's "938 entries" claim is confirmed.
- Post-RC2 manifests: all four document hashes whose files are present in the archives match their recorded SHA-256 (`experiment_8_closure_record.md`, `experiment_1_proposal.md`, `experiment_1_review_brief.md`, `experiment_8_paper_draft.md`). The fifth line of `POST_RC2_ADDITIONS_4_SHA256SUMS.txt` (the erratum) cannot be verified because the historical original is unavailable.
- Experiment 8 primary records (`experiment_8_results.md`, `experiment_8_executor_changes.md`, `experiment_8_analyst_notes.md`) in `mamba/result.zip` are byte-identical to their RC2 copies.
- `experiment_8/verification.json` records `all_pass: true`, 400 unique cells, 0 failed cells, 0 frozen-test scenarios in the results.
- The two `attack_predictions.csv` files are byte-identical (256,376,704 bytes; SHA-256 `0d3d449403cf1d21592523b3536aeb7f4941d9bb49cd9b87e777cbf5904dfcca`).

## Open integrity item: unavailable original erratum vs recovered transcription

- `POST_RC2_ADDITIONS_4_SHA256SUMS.txt` records SHA-256 `ec4de1d61253cc5d00ccf687d54e09f4f4235808326eb996fe1aad118182b88c` for the historical original `mamba_research/reports/erratum_post_rc2_documents.md`, referenced by `../reports/experiment_8/experiment_8_paper_draft.md`. That original remains **unavailable**: a read-only provenance search across all local project directories, backups, archives (including nested archives) and local `.git` objects found no matching file and no copy. Its recorded hash is preserved as historical evidence only.
- `../reports/experiment_8/erratum_post_rc2_documents.md` (5,654 bytes; SHA-256 `547d74eab5993ddd0c2a339258bfc710d1f6262a48a39a9c01acaa8c657ac2f5`) is an author-supplied **recovered transcription** of the erratum text. It is **not byte-identical to, and has not been hash-verified against, the historical original**, and must not be described or cited as the hash-verified original. No reconstruction or whitespace alteration was performed to force a hash match.
- Historical reports, closure records, proposals, review briefs and all historical checksum manifests remain byte-identical and were not edited; where their wording differs from the erratum, the erratum text governs as a recovered transcription. Exact authentication requires the original file matching `ec4de1d61253cc5d00ccf687d54e09f4f4235808326eb996fe1aad118182b88c`.

Note on manifest numbering: `POST_RC2_ADDITIONS_2` and `POST_RC2_ADDITIONS_4` exist; no `POST_RC2_ADDITIONS_3` file was supplied. The original numbering is preserved.
