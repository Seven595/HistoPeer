# HistoPeer core package

[`within_section.py`](within_section.py) implements HistoPeer's default within-section morphological neighbour propagation (MNP) operator. [`model.py`](model.py) implements the cSCC patient-balanced ridge readout, cross-section MNP, and the `histopeer` command-line interface.

## Within-section propagation (default)

[`within_section.py`](within_section.py) applies MNP to an existing spot-by-gene prediction matrix using morphologically matched reference spots from the same section. The query spot is excluded from its own reference set, and `neighbour_count` is capped at the number of other spots.

```python
from histopeer.within_section import apply

# prediction: [spots, genes]; context and local: [spots, descriptor dimensions]
# All three arrays must have the same spot order and refer to one section.
propagated, effective_k = apply(
    prediction,
    context,
    local,
    neighbour_count=128,
    fusion="borda",
    weighting="softmax",
)
```

`prediction` contains fitted model outputs, not measured expression. The operator does not refit the predictor or require expression labels.

## Linear readout

For *N* training spots from a set of training units *U*, each spot receives weight:

```math
w_i = \frac{N}{|U|\,n_{u(i)}}
```

Each training unit therefore contributes equal total weight to the fit. Feature means, variances, and target means are computed with these weights. The readout solves multi-output ridge regression (regularisation `1e6` for cSCC/NCCHE; validation-selected in `{1e5, 1e6}` for HEST/STImage) on standardised features and centred targets.

On cSCC, the readout uses 768-dimensional contextual CTransPath descriptors and `log1p(raw counts)` training targets standardised within each section and gene.

## Cross-section propagation (cSCC CLI)

Contextual and local descriptors are L2-normalised. For each query spot, cosine similarities are ranked separately within each other section of the same patient. Normalised Borda fusion assigns equal weight to contextual and local ranks. The 64 highest-scoring neighbours from each other section receive softmax weights with inverse temperature 10, divided equally across eligible sections. One propagation step aggregates the readout predictions using this graph.

The CLI cross-section workflow requires at least two sections from one patient with at least 64 spots per section.

## Input data

Paths are configured through [`paths.py`](paths.py). The cSCC reference workflow expects:

| Location | Required contents |
|---|---|
| `$HISTOPEER_DATA_ROOT/cscc/labels/<section>.npz` | `barcodes`, `genes`, scalar `patient_id`, and a spot-by-gene `log1p_raw_counts` matrix |
| `$HISTOPEER_CACHE_ROOT/cscc/raw_patches/` | `manifest.json` and its referenced index CSV (`section`, `patient`, `barcode`, `global_index`) |
| `$HISTOPEER_CACHE_ROOT/cscc/ctranspath_context/` | `manifest.json` and its referenced pooled 768-dimensional descriptor matrix |
| `$HISTOPEER_CACHE_ROOT/cscc/ctranspath_local/` | `manifest.json` and its referenced pooled 768-dimensional descriptor matrix |

The exact manifest fields and checksum checks are defined by `LabeledSpotDataset`, `InferenceSpotDataset`, and `load_local_cache` in [`model.py`](model.py).

## Training and evaluation

Run from the repository root after installation and input preparation:

```bash
for fold in 0 1 2 3; do
  histopeer train --fold "$fold" --device cpu
done
histopeer evaluate
```

Each fold writes `checkpoint.pt`, `outer_test_predictions.npz`, `run_metadata.json`, and `complete.json`. The prediction archive contains `pointwise` and `histopeer` matrices together with section, barcode, and gene identifiers. The evaluator verifies all four folds before opening test expression labels and writes `evaluation.json`.
