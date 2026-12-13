"""Exact statevector simulation of a ZZ feature-map fidelity kernel.

Feature map (Havlicek et al., 2019), repeated `reps` times on |0...0>:
    U(x) = D(x) H^n,   D(x) = exp(i * sum_i phi_i(x) Z_i + i * sum_{i<j} phi_ij(x) Z_i Z_j)
with phi_i = b * x_i and phi_ij = (pi - b * x_i) * (pi - b * x_j), where b is the
bandwidth. The kernel is k(x, x') = |<psi(x)|psi(x')>|^2.

D is diagonal in the computational basis, so each sample is simulated once as a
2^q statevector and the kernel matrix is a single matrix product. No circuit per pair.
"""

import itertools

import numpy as np


def _z_signs(n_qubits):
    """Matrix (2^q, q) with the Z eigenvalue (+1 for bit 0, -1 for bit 1) of each qubit."""
    basis = np.arange(2**n_qubits)
    bits = (basis[:, None] >> np.arange(n_qubits - 1, -1, -1)[None, :]) & 1
    return 1.0 - 2.0 * bits


def _hadamard_n(n_qubits):
    h = np.array([[1.0, 1.0], [1.0, -1.0]]) / np.sqrt(2.0)
    out = np.array([[1.0]])
    for _ in range(n_qubits):
        out = np.kron(out, h)
    return out


def feature_states(x, bandwidth=1.0, reps=2):
    """Return complex statevectors (n_samples, 2^q) for features x (n_samples, q)."""
    x = np.asarray(x, dtype=float) * bandwidth
    n_samples, n_qubits = x.shape
    signs = _z_signs(n_qubits)
    pairs = list(itertools.combinations(range(n_qubits), 2))
    phase = x @ signs.T
    for i, j in pairs:
        phase += np.outer((np.pi - x[:, i]) * (np.pi - x[:, j]), signs[:, i] * signs[:, j])
    diagonal = np.exp(1j * phase)
    hadamard = _hadamard_n(n_qubits)
    state = np.zeros((n_samples, 2**n_qubits), dtype=complex)
    state[:, 0] = 1.0
    for _ in range(reps):
        state = (state @ hadamard.T) * diagonal
    return state


def fidelity_kernel(x_a, x_b, bandwidth=1.0, reps=2):
    """Kernel matrix |<psi(a)|psi(b)>|^2 with shape (len(x_a), len(x_b))."""
    states_a = feature_states(x_a, bandwidth, reps)
    states_b = feature_states(x_b, bandwidth, reps)
    return np.abs(states_a.conj() @ states_b.T) ** 2
