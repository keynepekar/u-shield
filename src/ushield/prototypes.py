"""Optional train-only centroid support experiments."""

import numpy as np
from sklearn.cluster import MiniBatchKMeans

from .support import NeighborSupport


class PrototypeSupport(NeighborSupport):
    """Use the nearest centroid in the same standardized space as exact support."""

    def __init__(self, *, method, prototypes, seed, em_disable_revival=False):
        super().__init__(neighbors=1)
        if method not in ("minibatch-kmeans", "e-means"):
            raise ValueError(f"unknown prototype method {method!r}")
        if type(prototypes) is not int or prototypes < 2:
            raise ValueError("prototypes must be an integer of at least two")
        if em_disable_revival and method != "e-means":
            raise ValueError("disabling revival requires e-means")
        self._prototypes = prototypes
        self._seed = seed
        self._em_disable_revival = em_disable_revival
        self.settings = {"method": method, "prototypes": prototypes, "random_state": seed}
        if method == "e-means":
            try:
                import faiss
                from faiss.contrib.e_means import NumpyEmeans
            except ImportError as error:
                raise ValueError("e-means requires the optional extra: pip install -e '.[e-means]'") from error
            self._faiss = faiss
            self._emeans = NumpyEmeans

    def _fit_reference(self, reference):
        if len(reference) < self._prototypes:
            raise ValueError("more prototypes requested than training rows")
        # Both clustering implementations see identical float32 training vectors.
        features = np.asarray(reference, dtype=np.float32, order="C")
        if not np.isfinite(features).all():
            raise ValueError("standardized prototype features must be finite")
        if self.settings["method"] == "minibatch-kmeans":
            parameters = {"n_clusters": self._prototypes, "random_state": self._seed,
                          "batch_size": 256, "n_init": 3, "max_iter": 30}
            centers = MiniBatchKMeans(**parameters).fit(features).cluster_centers_
            self.settings["parameters"] = parameters
        else:
            threshold = 0.0 if self._em_disable_revival else None
            model = self._emeans(features.shape[1], self._prototypes, nepochs=5,
                                 seed=self._seed, unused_threshold=threshold)
            threads = self._faiss.omp_get_max_threads()
            self._faiss.omp_set_num_threads(1)
            try:
                centers, _ = model.train(features)
            finally:
                self._faiss.omp_set_num_threads(threads)
            self.settings.update(faiss_version=self._faiss.__version__,
                                 recipe=model.recipe, revived_clusters=int(model.n_splits))
        return self._rows(centers)
