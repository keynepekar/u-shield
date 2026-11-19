"""Opt-in exhaustive Euclidean support with bounded distance-matrix blocks."""

import numpy as np
from scipy import __version__ as scipy_version
from scipy.spatial.distance import cdist

from ushield.support import NeighborSupport

BLOCK_BYTES = 8 * 1024 * 1024


def blocked_cdist(reference, queries, *, neighbors):
    """Take the kth distance in blocks. Duplicate reference rows retain their weight."""
    rows_per_block = max(1, BLOCK_BYTES // (8 * len(reference)))
    result = np.empty(len(queries))
    for start in range(0, len(queries), rows_per_block):
        stop = min(start + rows_per_block, len(queries))
        distances = cdist(queries[start:stop], reference, metric="euclidean")
        distances.partition(neighbors - 1, axis=1)
        result[start:stop] = distances[:, neighbors - 1]
    return result


class CdistSupport(NeighborSupport):
    """Use the same train reference and normalization with a different numeric kernel."""

    settings = {"method": "cdist", "scipy": scipy_version, "distance_block_bytes": BLOCK_BYTES}

    def _fit_reference(self, reference):
        return np.asarray(reference)

    def distances(self, rows):
        queries = np.asarray(list(self._normalized_rows(rows)))
        distances = blocked_cdist(self._reference, queries, neighbors=self.neighbors)
        if not np.isfinite(distances).all():
            raise ValueError("neighbor distance must be finite")
        return distances.tolist()
