# Related work -- PROVISIONAL (incomplete; do not cite as verified)

Verification level: items were found with web search and checked only at abstract/snippet level. Authors, venues, dates and DOIs must still be verified against the publisher record before use.
Not yet searched: MambaAD, Mamba time-series anomaly detection, robust multimodal fusion, O-RAN telemetry security surveys. A paper called "CAT-Mamba" was **not found**; it is not cited.

| Work | Problem / modality | What it shows | Difference from this project | Status |
|---|---|---|---|---|
| NetMamba (arXiv 2405.11449) | traffic classification from raw packet bytes, pretrained unidirectional Mamba | accuracy and efficiency of Mamba on traffic classification | no multimodal telemetry, no inference-time manipulation | abstract-level |
| Exploring Adversarial Robustness of Deep SSMs (arXiv 2406.05532, NeurIPS 2024) | image classification | Mamba shows no clear robustness advantage under adversarial training | not NIDS, not time-series telemetry | snippet-level |
| Hidden State Poisoning Attacks against Mamba-based LMs (arXiv 2601.01972) | language models | few tokens can overwrite Mamba hidden state | different domain; motivates (not supports) the persistent-history hypothesis | snippet-level |
| MambaITD (arXiv 2508.05695) | insider-threat detection, cross-modal | multimodal Mamba with adaptive fusion in a security task | not 5G/O-RAN, no telemetry manipulation | snippet-level |
| Few-shot NIDS with modified Mamba encoder (DOI 10.1371/journal.pone.0327161) | NIDS | Mamba-style temporal encoder for intrusion detection | different data; no robustness protocol | snippet-level |
| FedMamba-IoMT (PLOS ONE 2026) | federated IDS, IoMT | Mamba on pseudo-sequential tabular tokens, Byzantine resilience | training-time attacks, not inference-time telemetry | snippet-level |
| Cross-Layer Intrusion Detection in 5G O-RAN (arXiv 2606.22450) | NetsLab-5GORAN-IDD radio + flow fusion | closest overlap: fusion of the same two modalities, run-disjoint evaluation | to be read in full: does it study temporal Mamba or manipulation? | snippet-level, **priority to read** |
| Lightweight IDS baselines for Open RAN xApps; TCN-based E2SM-KPM detector; DiffuVader | same dataset family | baselines and adversarial flow generation | check overlap | snippet-level |

Provisional gap statement (unverified novelty): no work found so far combines synchronized network + radio O-RAN telemetry, causal Mamba modelling and per-modality, temporally structured inference-time manipulation with recovery analysis. The search so far is shallow; this is **not** a novelty claim.
