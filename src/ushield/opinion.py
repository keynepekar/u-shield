"""Binomial Subjective Logic opinions and evidence mapping."""

from dataclasses import dataclass
import math


def _finite(value: float, name: str) -> float:
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    return value


@dataclass(frozen=True)
class BinomialOpinion:
    belief: float
    disbelief: float
    uncertainty: float
    base_rate: float = 0.5

    def __post_init__(self) -> None:
        for name in ("belief", "disbelief", "uncertainty", "base_rate"):
            value = _finite(getattr(self, name), name)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be in [0, 1]")
            object.__setattr__(self, name, value)
        if not math.isclose(
            self.belief + self.disbelief + self.uncertainty,
            1.0,
            rel_tol=0.0,
            abs_tol=1e-12,
        ):
            raise ValueError("belief, disbelief and uncertainty must sum to 1")

    def projected_probability(self) -> float:
        return self.belief + self.base_rate * self.uncertainty

    @classmethod
    def from_evidence(
        cls, positive: float, negative: float, *, prior_weight: float = 2.0,
        base_rate: float = 0.5,
    ) -> "BinomialOpinion":
        positive = _finite(positive, "positive")
        negative = _finite(negative, "negative")
        prior_weight = _finite(prior_weight, "prior_weight")
        if positive < 0 or negative < 0 or prior_weight <= 0:
            raise ValueError("evidence must be non-negative and prior weight positive")
        # Scale before summing to avoid overflow for large finite evidence.
        scale = max(positive, negative, prior_weight)
        r, s, w = positive / scale, negative / scale, prior_weight / scale
        total = r + s + w
        return cls(r / total, s / total, w / total, base_rate)


def opinion_from_probability(
    probability: float, evidence: float, *, prior_weight: float = 2.0,
    base_rate: float = 0.5,
) -> BinomialOpinion:
    """Map a score and an assumed evidence quantity to an opinion.

    Evidence is a modeling weight, not a count of independent observations.
    """
    probability = _finite(probability, "probability")
    evidence = _finite(evidence, "evidence")
    if not 0 <= probability <= 1 or evidence < 0:
        raise ValueError("probability must be in [0, 1] and evidence non-negative")
    return BinomialOpinion.from_evidence(
        evidence * probability, evidence * (1 - probability),
        prior_weight=prior_weight, base_rate=base_rate,
    )
