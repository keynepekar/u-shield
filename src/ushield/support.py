"""Train-only nearest-neighbor support for small CPU pilot datasets."""

import heapq
import math
import statistics
from collections.abc import Sequence


class NeighborSupport:
    """Estimate support as exp(-distance / scale).

    Scaling statistics and reference rows are learned only from the supplied
    training rows. The positive distance scale must be fixed separately using
    known validation data or specified before evaluation.
    """

    def __init__(self, *, neighbors: int = 5, distance_scale: float = 1.0):
        if isinstance(neighbors, bool) or not isinstance(neighbors, int) or neighbors < 1:
            raise ValueError("neighbors must be a positive integer")
        self.neighbors = neighbors
        self.distance_scale = float(distance_scale)
        if not math.isfinite(self.distance_scale) or self.distance_scale <= 0:
            raise ValueError("distance_scale must be finite and positive")
        self._reference = None

    @staticmethod
    def _rows(rows: Sequence[Sequence[float]]) -> list[tuple[float, ...]]:
        converted = [tuple(float(value) for value in row) for row in rows]
        if not converted or not converted[0]:
            raise ValueError("at least one non-empty row is required")
        width = len(converted[0])
        if any(len(row) != width or not all(math.isfinite(v) for v in row)
               for row in converted):
            raise ValueError("rows must have consistent width and finite values")
        return converted

    def fit(self, train_rows: Sequence[Sequence[float]]) -> "NeighborSupport":
        rows = self._rows(train_rows)
        if len(rows) < self.neighbors:
            raise ValueError("training reference has fewer rows than neighbors")
        columns = list(zip(*rows))
        means = tuple(math.fsum(column) / len(rows) for column in columns)
        scales = []
        for column, mean in zip(columns, means):
            variance = math.fsum((value - mean) ** 2 for value in column) / len(rows)
            scales.append(math.sqrt(variance) or 1.0)
        reference = [tuple((value - mean) / scale for value, mean, scale in
                           zip(row, means, scales)) for row in rows]
        reference = self._fit_reference(reference)
        self._means = means
        self._scales = tuple(scales)
        self._reference = reference
        return self

    def _fit_reference(self, reference):
        return reference

    def _normalized_rows(self, rows):
        if self._reference is None:
            raise ValueError("fit must be called on training rows first")
        rows = self._rows(rows)
        if len(rows[0]) != len(self._means):
            raise ValueError("feature width differs from the training reference")
        for row in rows:
            normalized = tuple((v - mean) / scale for v, mean, scale in
                               zip(row, self._means, self._scales))
            if not all(math.isfinite(value) for value in normalized):
                raise ValueError("normalized features must be finite")
            yield normalized

    def distances(self, rows: Sequence[Sequence[float]]) -> list[float]:
        """Return each row's distance to its kth training neighbor."""
        result = []
        for normalized in self._normalized_rows(rows):
            distances = (math.dist(normalized, reference) for reference in self._reference)
            distance = heapq.nsmallest(self.neighbors, distances)[-1]
            if not math.isfinite(distance):
                raise ValueError("neighbor distance must be finite")
            result.append(distance)
        return result

    def score(self, rows: Sequence[Sequence[float]]) -> list[float]:
        return [math.exp(-distance / self.distance_scale)
                for distance in self.distances(rows)]

    def calibrate_scale(self, validation_rows: Sequence[Sequence[float]], *,
                        quantile: float = 0.5) -> float:
        """Set the scale to a quantile of kth-neighbor distances on known validation.

        The default is the median. Another quantile uses the nearest-rank value
        ``sorted(distances)[ceil(quantile * n) - 1]``. A zero scale has no usable
        distance scale and requires a different predeclared rule or validation set.
        """
        return self.calibrate_scale_from_distances(self.distances(validation_rows), quantile=quantile)

    def calibrate_scale_from_distances(self, distances: Sequence[float], *,
                                       quantile: float = 0.5) -> float:
        """Set the scale from previously computed known-validation distances."""
        if self._reference is None:
            raise ValueError("fit must be called on training rows first")
        distances = [float(distance) for distance in distances]
        if not distances or any(not math.isfinite(d) or d < 0 for d in distances):
            raise ValueError("validation distances must be nonempty, finite and nonnegative")
        quantile = float(quantile)
        if not 0 < quantile <= 1:
            raise ValueError("quantile must be in (0, 1]")
        if quantile == 0.5:
            scale = statistics.median(distances)
        else:
            ordered = sorted(distances)
            scale = ordered[max(1, math.ceil(round(quantile * len(ordered), 9))) - 1]
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError("validation distance scale must be positive")
        self.distance_scale = scale
        return scale
