# HistoPeer

**HistoPeer uses within-section morphological self-similarity to refine spatial gene expression predictions**

HistoPeer refines predicted spatial gene expression maps by using a tissue section as its own reference. For each target spot, HistoPeer selects other spots on the same section by comparing local appearance and surrounding tissue architecture through normalised Borda rank fusion, then takes a softmax-weighted average of their predicted expression profiles in a training-free **morphological neighbour propagation (MNP)** step.

![HistoPeer overview: a tissue section supplies internal morphological references via dual-view rank fusion, refining fixed expression predictions through morphological neighbour propagation (MNP).](docs/assets/histopeer-overview.png)

For a held-out section with expression prediction matrix $\widehat{Y} \in \mathbb{R}^{M \times G}$, propagation is:

```math
\widehat{Y}^{\mathrm{MNP}} = A\widehat{Y}
```

Here, $A \in \mathbb{R}^{M \times M}$ is a row-stochastic matrix built solely from held-out histology descriptors, with zero diagonal (each target excludes itself). Because $A$ depends only on histology, HistoPeer refines predictions from a unit-balanced linear readout or from nonlinear/context-aware predictors without refitting the model or accessing held-out expression labels.

This repository provides the core within-section propagation operator, the reference cSCC patient-balanced ridge readout and multi-section workflow, and scripts for benchmark evaluation and figure preparation. Available workflows and data requirements are documented in [REPRODUCTION.md](REPRODUCTION.md).

## Installation

Python 3.10 or newer is required. The core package depends on NumPy and PyTorch. CPU execution is supported; a compatible CUDA-enabled PyTorch installation can be used for the ridge solve.

```bash
git clone https://github.com/Seven595/HistoPeer.git
cd HistoPeer
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

Install additional dependencies for analyses or figures as needed:

| Workflow | Installation |
|---|---|
| Core package and tests | `python -m pip install -e .` |
| Benchmark analyses | `python -m pip install -e ".[analysis]"` |
| Analyses and figure generation | `python -m pip install -e ".[analysis,figures]"` |

Comparator methods require their own environments and pretrained weights. See [comparators/README.md](comparators/README.md) for adapter details and [THIRD_PARTY.md](THIRD_PARTY.md) for source and license information.

## Quick start: within-section refinement

Apply HistoPeer directly to any fitted spot-by-gene prediction matrix from a single H&E section using [`histopeer.within_section.apply`](histopeer/within_section.py):

```python
from histopeer.within_section import apply

# prediction: [spots, genes]; context and local: [spots, descriptor_dim]
# All three arrays must share the same spot order and belong to one section.
refined, effective_k = apply(
    prediction,
    context,
    local,
    neighbour_count=128,
    fusion="borda",
    weighting="softmax",
)
```

`prediction` contains fitted model outputs, not measured expression. The query spot is excluded from its own reference set, and `neighbour_count` is capped at `len(context) - 1`.

## Minimal example

The synthetic example fits the patient-balanced ridge readout and runs both within-section and cross-section propagation on deterministic random descriptors. It requires no external data and checks the numerical workflow.

```bash
python examples/minimal.py
```

Expected output:

```text
pointwise shape:                (195, 5)
HistoPeer within-section shape: (65, 5) (effective k=64)
HistoPeer cross-section shape:  (195, 5)
finite output:                  True
```

## Data and path configuration

The full benchmark workflows use prepared expression matrices, patch-index metadata, and frozen contextual and local pathology descriptors. Cohort data, pretrained weights, descriptor caches, and saved benchmark predictions are not included in this repository. Input formats for the cSCC reference workflow are described in [histopeer/README.md](histopeer/README.md#input-data).

Configure the directories before running data-dependent workflows:

```bash
export HISTOPEER_DATA_ROOT="$PWD/data"
export HISTOPEER_CACHE_ROOT="$HISTOPEER_DATA_ROOT/cache"
export HISTOPEER_RESULTS_ROOT="$PWD/outputs"
export HISTOPEER_ARCHIVE_ROOT="$HISTOPEER_DATA_ROOT/archive"
export HISTOPEER_MODEL_ROOT="$HISTOPEER_DATA_ROOT/models"
```

| Variable | Contents | Default |
|---|---|---|
| `HISTOPEER_DATA_ROOT` | Cohort data and expression matrices | `<repository>/data` |
| `HISTOPEER_CACHE_ROOT` | Descriptor and patch caches | `<data root>/cache` |
| `HISTOPEER_RESULTS_ROOT` | Checkpoints, predictions, metrics, and figures | `<repository>/outputs` |
| `HISTOPEER_ARCHIVE_ROOT` | Saved benchmark results and supporting analysis files | `<data root>/archive` |
| `HISTOPEER_MODEL_ROOT` | Pretrained model weights | `<data root>/models` |

Relative paths are resolved from the working directory. [configs/paths.example.yaml](configs/paths.example.yaml) provides a configuration example.

## Reference cSCC workflow (cross-section)

The cSCC multi-section reference model uses 768-dimensional contextual CTransPath descriptors, a patient-balanced ridge readout (`lambda = 1e6`), and one cross-section MNP step (`k = 64` neighbours per other section, inverse temperature `tau = 10`, equal total weight per reference section).

The [four patient folds](histopeer/configs/cscc_patient_cv4.json) cover 12 sections from four patients and a fixed ordered panel of 997 genes. Each fold assigns two training patients, one validation patient, and one test patient.

After preparing the inputs, train and evaluate all four folds:

```bash
for fold in 0 1 2 3; do
  histopeer train --fold "$fold" --device cpu
done
histopeer evaluate
```

Use `--device cuda:0` to run the ridge solve on a GPU. Training writes checkpoints and outer-test predictions under `$HISTOPEER_RESULTS_ROOT/cscc/folds/fold<FOLD_ID>/`. Evaluation verifies file hashes, input manifests, and spot/gene alignment before opening test targets.

### Cross-section inference on prepared sections

```bash
histopeer infer \
  --checkpoint "$HISTOPEER_RESULTS_ROOT/cscc/folds/fold0/checkpoint.pt" \
  --sections SECTION_1 SECTION_2 SECTION_3 \
  --output "$HISTOPEER_RESULTS_ROOT/inference/predictions.npz"
```

This command applies the cross-section reference graph across multiple sections from one patient (at least two sections with at least 64 spots each) without opening expression labels. For single-section refinement, use [`histopeer.within_section.apply`](histopeer/within_section.py).

## Repository organisation

| Location | Contents |
|---|---|
| [`histopeer/`](histopeer/) | Within-section operator, ridge readout, cross-section cSCC workflow, evaluation utilities, and analyses |
| [`experiments/`](experiments/) | Comparator benchmarks, component analyses, neighbour controls, and within-section transfer experiments |
| [`plotting/`](plotting/) | Manuscript and spatial-expression figure builders |
| [`comparators/`](comparators/) | Comparator adapters and third-party source snapshots |
| [`examples/`](examples/) | Synthetic minimal example |
| [`tests/`](tests/) | Numerical core and path-portability unit tests |
| [`REPRODUCTION.md`](REPRODUCTION.md) | Workflow commands, required inputs, and evaluation protocols |

## Validation

```bash
python -m unittest discover -s tests -v
```

The tests verify patient-balanced weighting, the ridge solve, graph normalisation, within-section and cross-section propagation behaviour, and repository path portability.
