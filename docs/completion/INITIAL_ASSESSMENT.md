# Initial assessment (state of the repository on 2026-12-25, before changes)

## A. Repository and branches

| Branch | Commit | Relation to `main` |
|---|---|---|
| `main` (default) | `535dd3f` | - |
| `add-datasets` | `4656114` | fully merged |
| `member-2-radio-alignment` | `de4f244` | fully merged |
| `member-3-baseline-models` | `526dd25` | fully merged |
| `member-4-trust-aware-fusion` | `1bee7ad` | 1 commit ahead; pull request 7 open |

There were no tags or releases. Pull requests 1 to 6 and 8 were merged. `main` tracked 399 files.

## B. Inventory

Ten current notebooks plus the earlier network, radio and alignment notebooks; processed network, radio and aligned tables; three classical and 90 deep checkpoints; result folders for the baselines, deep comparison, manipulation study, trust fusion, three diagnostics and an unfinished bounded-attack framework; Mamba documents and Experiment 8 results. See [EXPERIMENT_STATUS.md](../EXPERIMENT_STATUS.md).

## C. Contributions by commit author

Merge commits are left out. Commit authorship does not show who did work outside Git, so the team should confirm this before using it for author order.

| Author | Commits | Work |
|---|---:|---|
| MediaFlow Developer | 6 | radio processing, alignment V2, baselines, deep comparison, manipulation study, audits, bounded framework, documentation |
| Mariam Elkholey | 3 | notebooks 08, 09 and 10 |
| Hesham Kamh | 1 | trust-aware fusion core and notebook 07 |
| marc-wassim | 1 | configuration file, architecture diagram, methodology (pull request 7) |
| OmarAhmedElwekeil | 1 | datasets |
| Omar Mahmoud | 1 | title |

Ahmed Toto merged the pull requests.

## D. Critical findings

1. One feature, `tcp_payload_mean`, separates the classes perfectly on the test split.
2. Capture date and label are fully confounded, and the test set has one benign scenario.
3. The gain of trust-aware fusion under radio and joint manipulation was described more favourably than the records support.
4. On a Windows checkout, 73 of 131 recorded checksums failed because line endings were converted.
5. The bounded-attack tests did not run: two collection errors and seven failures.
6. `requirements.txt` listed a single package that no committed code uses.
7. The README had another title, described folders that do not exist and left out notebooks 07 to 10.
8. A team member's Windows user name was visible in notebook output.
9. Source files cited by reports, and the whole Mamba code base, are missing.
10. There was no manuscript.

## E. Roadmap

Merge pull request 7 locally; fix checksums, tests, requirements and paths; add a verifier; correct the documentation; write the manuscript; check everything in a fresh clone; then ask about new experiments and publishing.

## F. Compute

Everything above needs minutes on a laptop CPU and no training. The one recommended new experiment ([P1](../PROPOSED_EXPERIMENTS.md)) is also estimated at minutes on a CPU.
