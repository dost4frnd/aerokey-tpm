# AeroKey-TPM: Early-Terminated Nonbinary Neural Group Key Agreement for Post-Quantum UAV Swarms

> A research-grade simulation of Tree Parity Machine (TPM)-based cryptographic key agreement in multi-node UAV swarm topologies, with post-quantum bootstrapping, attack resilience analysis, and privacy-preserving reconciliation.

---

## Overview

This repository contains the full simulation codebase and experimental results accompanying the paper:

**"AeroKey-TPM: Early-Terminated Nonbinary Neural Group Key Agreement for Post-Quantum UAV Swarms"**

The simulation models a decentralized group key agreement protocol for UAV swarms using nonbinary Tree Parity Machines (TPMs). Early termination limits transcript exposure, and deterministic key extraction is treated separately from threshold estimation. Results are best interpreted as a **local rekeying and topology-sensitivity study**.

---

## Key Features

- **Nonbinary TPM synchronization** — integer-valued synaptic weights in `[-L, L]`, inputs in `[-M, M]`; supports Hebbian, anti-Hebbian, and random-walk learning rules
- **Multi-node / multi-hop swarm topologies** — ring, mesh, star, and custom graph structures via NetworkX
- **Attack models** — naive and geometric attacker simulations against synchronized pairs
- **Post-quantum bootstrap abstraction** — Kyber-style KEM abstraction for initial key establishment
- **Thresholded Privacy-Preserving Reconciliation (TPPR)** — threshold-aware overlap tracking with privacy guarantees
- **Blockchain-style trust layer** — ledger-assisted node registration and revocation
- **Localized rekeying** — under node mobility or compromise events
- **Paper-ready figures** — all plots auto-saved as PDF and PNG to `tpm_swarm_results/figures/`

---

## Repository Structure

```
.
├── UAV_TPM_Swarm_Research_Simulation.ipynb   # Main simulation notebook
└── tpm_swarm_results/
    ├── figures/                              # Generated plots (PDF + PNG)
    │   ├── 13_pairwise_k_sweep_*.{pdf,png}
    │   ├── 14_pairwise_l_sweep_*.{pdf,png}
    │   ├── 15_pairwise_m_sweep_*.{pdf,png}
    │   ├── 16_topology_sensitivity_*.{pdf,png}
    │   ├── 17_swarm_scalability_*.{pdf,png}
    │   ├── 18_attack_resilience_*.{pdf,png}
    │   ├── 19_membership_dynamics_*.{pdf,png}
    │   ├── 20_comm_security_tradeoff_*.{pdf,png}
    │   └── 21_tppr_validation_heavy_*.{pdf,png}
    ├── data/                                 # Raw and aggregated CSV results
    │   ├── df_series.csv                     # Full time-series simulation data
    │   ├── df_attack.csv / df_attack_edges.csv
    │   ├── df_scalability.csv
    │   ├── df_topology.csv
    │   ├── df_tppr.csv
    │   ├── df_tradeoff.csv
    │   ├── df_windows.csv
    │   ├── df_dynamic_events.csv
    │   └── generated_tables/                 # LaTeX tables for paper
    ├── summaries/                            # Per-experiment summary CSVs
    ├── metadata/manifest.json
    ├── catalog.csv
    ├── README.txt
    └── results_bundle.pkl                    # Full serialized results object
```

---

## Experiments

| # | Experiment | Description |
|---|-----------|-------------|
| 13 | **Pairwise K Sweep** | Sync latency vs. number of hidden units `K` |
| 14 | **Pairwise L Sweep** | Sync latency vs. weight bound `L` |
| 15 | **Pairwise M Sweep** | Sync latency vs. input alphabet size `M` |
| 16 | **Topology Sensitivity** | Security and sync across ring/mesh/star topologies |
| 17 | **Swarm Scalability** | Performance scaling with swarm size |
| 18 | **Attack Resilience** | Naive vs. geometric attacker transcript overlap |
| 19 | **Membership Dynamics** | Rekeying under node join/leave/compromise events |
| 20 | **Comm–Security Tradeoff** | Communication cost vs. security margin |
| 21 | **TPPR Validation** | Thresholded reconciliation under heavy parameters |

---

## Requirements

```
numpy
pandas
matplotlib
networkx
tqdm
ipykernel / jupyter
```

Install dependencies:

```bash
pip install numpy pandas matplotlib networkx tqdm notebook
```

> `networkx` is optional — the notebook falls back to internal topology utilities if unavailable.

---

## Running the Notebook

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
cd YOUR_REPO_NAME
jupyter notebook UAV_TPM_Swarm_Research_Simulation.ipynb
```

Run cells sequentially. Output figures are automatically saved to `tpm_swarm_results/figures/` on each `plt.show()` call.

**To reproduce heavy experiment settings**, uncomment the config block in Section 12:
```python
K=8, N=128, L=14, M=9, MAX_ROUNDS=6000, TRIALS=25
```

---

## Results

All experimental outputs are pre-generated in `tpm_swarm_results/`:
- **Figures** — high-resolution PNG (300 dpi) and vector PDF for all experiments
- **Data CSVs** — raw per-trial and aggregated results
- **LaTeX tables** — camera-ready tables in `data/generated_tables/`
- **Summaries** — per-experiment summary statistics

---

## Reproducibility

Global random seed is fixed at:
```python
GLOBAL_SEED = 42
np.random.seed(GLOBAL_SEED)
```

All stochastic components use seeded `np.random.default_rng` instances for full reproducibility.

---

## License

This repository is released for academic research purposes. Please cite the associated paper if you use this code or data.

---

## Notes

- `results_bundle.pkl` (~11 MB) contains the full serialized results object and requires Python + pickle to load
- `df_series.csv` (~15 MB) is the largest data file; consider Git LFS if you clone frequently
- Figures are committed as pre-generated outputs; re-running the notebook will overwrite them
