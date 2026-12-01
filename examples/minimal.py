#!/usr/bin/env python3
"""Run HistoPeer's numerical core on deterministic synthetic descriptors."""

from __future__ import annotations

import numpy as np

from histopeer import model
from histopeer.within_section import apply


def main() -> None:
    rng = np.random.default_rng(7)
    spot_count = 65 * 3
    context = rng.normal(size=(spot_count, model.CONTEXT_DIM)).astype(np.float32)
    local = rng.normal(size=(spot_count, 32)).astype(np.float32)
    target = rng.normal(size=(spot_count, 5)).astype(np.float32)
    patients = np.asarray(["P1"] * 98 + ["P2"] * 97)
    sections = np.repeat(("S1", "S2", "S3"), 65)

    artifact = model.fit_patient_balanced_ridge(
        context, target, patients, ("P1", "P2"), device="cpu"
    )
    pointwise = model.predict_ridge(context, artifact)

    # Default within-section HistoPeer refinement on one section (65 spots).
    s1 = sections == "S1"
    within, effective_k = apply(
        pointwise[s1],
        context[s1],
        local[s1],
        neighbour_count=128,
        fusion="borda",
        weighting="softmax",
    )

    # Multi-section cross-section cSCC workflow across three sections.
    cross = model.forward(context, local, sections, artifact)

    print(f"pointwise shape:                {pointwise.shape}")
    print(f"HistoPeer within-section shape: {within.shape} (effective k={effective_k})")
    print(f"HistoPeer cross-section shape:  {cross.shape}")
    print(f"finite output:                  {bool(np.isfinite(within).all() and np.isfinite(cross).all())}")


if __name__ == "__main__":
    main()
