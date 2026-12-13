import itertools
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from quantum_kernel import feature_states, fidelity_kernel


def brute_force_state(x, bandwidth, reps):
    """Independent construction with explicit gate matrices (Kronecker products)."""
    n = len(x)
    x = np.asarray(x) * bandwidth
    eye, z = np.eye(2), np.diag([1.0, -1.0])
    h = np.array([[1, 1], [1, -1]]) / np.sqrt(2)

    def on(op, qubits):
        out = np.array([[1.0]])
        for q in range(n):
            out = np.kron(out, op if q in qubits else eye)
        return out

    hn = np.eye(1)
    for _ in range(n):
        hn = np.kron(hn, h)
    generator = sum(x[i] * on(z, {i}) for i in range(n))
    for i, j in itertools.combinations(range(n), 2):
        generator = generator + (np.pi - x[i]) * (np.pi - x[j]) * (on(z, {i}) @ on(z, {j}))
    d = np.diag(np.exp(1j * np.diag(generator)))
    state = np.zeros(2**n, dtype=complex)
    state[0] = 1
    for _ in range(reps):
        state = d @ (hn @ state)
    return state


class QuantumKernelTest(unittest.TestCase):
    def test_matches_brute_force(self):
        rng = np.random.default_rng(0)
        x = rng.uniform(0, np.pi, size=(3, 4))
        fast = feature_states(x, bandwidth=0.7, reps=2)
        for row, sample in zip(fast, x):
            np.testing.assert_allclose(row, brute_force_state(sample, 0.7, 2), atol=1e-10)

    def test_kernel_is_valid(self):
        rng = np.random.default_rng(1)
        x = rng.uniform(0, np.pi, size=(20, 6))
        k = fidelity_kernel(x, x, bandwidth=0.3)
        np.testing.assert_allclose(np.diag(k), 1.0, atol=1e-10)
        np.testing.assert_allclose(k, k.T, atol=1e-10)
        self.assertGreater(np.linalg.eigvalsh(k).min(), -1e-8)
        self.assertTrue(((k >= -1e-12) & (k <= 1 + 1e-12)).all())


if __name__ == "__main__":
    unittest.main()
