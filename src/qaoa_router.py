"""Motor QAOA do QRota com IBM Qiskit 1.x, OpenQASM 3.0 e simulador exato NumPy."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
from scipy.optimize import minimize

from .graph_qubo import CandidateRoute, SensoryWeights, build_route_selection_qubo

try:
    from qiskit import QuantumCircuit  # type: ignore
    from qiskit.quantum_info import Statevector  # type: ignore

    QISKIT_AVAILABLE = True
except ImportError:
    QISKIT_AVAILABLE = False


@dataclass(frozen=True)
class RouteQuantumResult:
    """Resultado completo do roteamento quantico com comparativo sensorial."""

    backend_used: str
    selected_route_id: str
    selected_route_name: str
    selected_metrics: Dict[str, float]
    shortest_route_metrics: Dict[str, float]
    sensory_reduction_pct: float
    best_bitstring: str
    optimal_gammas: List[float]
    optimal_betas: List[float]
    openqasm3: str


def _qubo_to_ising(q_matrix: np.ndarray) -> Tuple[Dict[int, float], Dict[Tuple[int, int], float], float]:
    n = q_matrix.shape[0]
    linear: Dict[int, float] = {}
    quadratic: Dict[Tuple[int, int], float] = {}
    offset = 0.0

    for i in range(n):
        q_ii = float(q_matrix[i, i])
        offset += 0.5 * q_ii
        linear[i] = linear.get(i, 0.0) - 0.5 * q_ii
        for j in range(i + 1, n):
            q_ij = float(q_matrix[i, j] + q_matrix[j, i])
            if abs(q_ij) > 1e-12:
                offset += 0.25 * q_ij
                linear[i] = linear.get(i, 0.0) - 0.25 * q_ij
                linear[j] = linear.get(j, 0.0) - 0.25 * q_ij
                quadratic[(i, j)] = quadratic.get((i, j), 0.0) + 0.25 * q_ij

    return linear, quadratic, offset


def export_openqasm3(
    num_qubits: int,
    linear: Dict[int, float],
    quadratic: Dict[Tuple[int, int], float],
    gammas: List[float],
    betas: List[float],
) -> str:
    """Exporta circuito QAOA do QRota em OpenQASM 3.0."""
    lines = [
        "OPENQASM 3.0;",
        'include "stdgates.inc";',
        f"// QRota QAOA | {num_qubits} qubits | {len(gammas)} camadas",
        f"qubit[{num_qubits}] q;",
        f"bit[{num_qubits}] c;",
        "",
    ]
    for q in range(num_qubits):
        lines.append(f"h q[{q}];")
    for idx, (g, b) in enumerate(zip(gammas, betas), start=1):
        lines.append("")
        lines.append(f"// Camada {idx}")
        for q, h_val in sorted(linear.items()):
            lines.append(f"rz({2.0 * g * h_val:.6f}) q[{q}];")
        for (i, j), j_val in sorted(quadratic.items()):
            lines.append(f"cx q[{i}], q[{j}];")
            lines.append(f"rz({2.0 * g * j_val:.6f}) q[{j}];")
            lines.append(f"cx q[{i}], q[{j}];")
        lines.append("barrier q;")
        for q in range(num_qubits):
            lines.append(f"rx({2.0 * b:.6f}) q[{q}];")
    lines.append("")
    lines.append("c = measure q;")
    return "\n".join(lines)


def optimize_calm_route(
    routes: List[CandidateRoute],
    weights: SensoryWeights | None = None,
    layers: int = 2,
) -> RouteQuantumResult:
    """Seleciona a rota urbana de menor sobrecarga sensorial via QAOA."""
    w = weights or SensoryWeights()
    q_matrix, metrics_list = build_route_selection_qubo(routes, w)
    n = len(routes)
    linear, quadratic, offset = _qubo_to_ising(q_matrix)

    dim = 1 << n
    states = np.arange(dim, dtype=np.int64)
    diag = np.full(dim, offset, dtype=np.float64)
    z_map = {q: np.where(((states >> (n - 1 - q)) & 1) == 0, 1.0, -1.0) for q in range(n)}
    for q, coeff in linear.items():
        diag += coeff * z_map[q]
    for (i, j), coeff in quadratic.items():
        diag += coeff * z_map[i] * z_map[j]

    scale = max(float(np.std(diag)), 1.0)

    def simulate(gammas: np.ndarray, betas: np.ndarray) -> np.ndarray:
        state = np.full(dim, 1.0 / np.sqrt(dim), dtype=np.complex128)
        for g, b in zip(gammas, betas):
            state *= np.exp(-1j * float(g) * diag)
            cos_b, sin_b = np.cos(float(b)), -1j * np.sin(float(b))
            psi = state.reshape((2,) * n)
            for axis in range(n):
                psi = np.moveaxis(psi, axis, 0)
                v0, v1 = psi[0].copy(), psi[1].copy()
                psi[0] = cos_b * v0 + sin_b * v1
                psi[1] = sin_b * v0 + cos_b * v1
                psi = np.moveaxis(psi, 0, axis)
            state = psi.reshape(-1)
        return np.abs(state) ** 2

    def objective(params: np.ndarray) -> float:
        probs = simulate(params[:layers] / scale, params[layers:])
        return float(np.dot(probs, diag))

    seeds = [
        np.concatenate([np.linspace(0.4, 0.9, layers), np.linspace(0.55, 0.25, layers)]),
        np.concatenate([np.linspace(0.8, 0.3, layers), np.linspace(0.35, 0.70, layers)]),
        np.concatenate([np.linspace(0.25, 1.1, layers), np.linspace(0.65, 0.20, layers)]),
    ]
    best_res = None
    for x0 in seeds:
        cand_res = minimize(objective, x0=x0, method="COBYLA", options={"maxiter": 75})
        if best_res is None or float(cand_res.fun) < float(best_res.fun):
            best_res = cand_res
    assert best_res is not None
    opt_g = [float(v / scale) for v in best_res.x[:layers]]
    opt_b = [float(v) for v in best_res.x[layers:]]

    if QISKIT_AVAILABLE:
        qc = QuantumCircuit(n)
        for q in range(n):
            qc.h(q)
        for g, b in zip(opt_g, opt_b):
            for q, h_val in linear.items():
                qc.rz(2.0 * g * h_val, q)
            for (i, j), j_val in quadratic.items():
                qc.rzz(2.0 * g * j_val, i, j)
            for q in range(n):
                qc.rx(2.0 * b, q)
        sv = Statevector.from_instruction(qc)
        probs_dict = {b[::-1]: float(p) for b, p in sv.probabilities_dict().items()}
        backend_used = "qiskit-statevector"
    else:
        probs = simulate(np.array(opt_g), np.array(opt_b))
        probs_dict = {format(i, f"0{n}b"): float(p) for i, p in enumerate(probs)}
        backend_used = "numpy-exact-qaoa-statevector"

    valid_one_hot = [b for b in probs_dict if b.count("1") == 1]
    best_bitstring = max(valid_one_hot, key=lambda b: probs_dict[b])
    chosen_idx = best_bitstring.index("1")

    shortest_idx = min(range(n), key=lambda idx: metrics_list[idx]["distance_m"])
    shortest_cost = metrics_list[shortest_idx]["sensory_cost"]
    chosen_cost = metrics_list[chosen_idx]["sensory_cost"]
    reduction = round(((shortest_cost - chosen_cost) / max(shortest_cost, 1e-9)) * 100.0, 2)

    return RouteQuantumResult(
        backend_used=backend_used,
        selected_route_id=routes[chosen_idx].route_id,
        selected_route_name=routes[chosen_idx].name,
        selected_metrics=metrics_list[chosen_idx],
        shortest_route_metrics=metrics_list[shortest_idx],
        sensory_reduction_pct=reduction,
        best_bitstring=best_bitstring,
        optimal_gammas=[round(v, 4) for v in opt_g],
        optimal_betas=[round(v, 4) for v in opt_b],
        openqasm3=export_openqasm3(n, linear, quadratic, opt_g, opt_b),
    )
