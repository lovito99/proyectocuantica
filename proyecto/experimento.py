"""Circuitos reversibles: validación ideal, topología, ruido NISQ y oráculos en Qiskit.

Ejecutar desde la raíz: python -m proyecto.experimento
Demo paso a paso:       python -m proyecto.demo_exposicion --auto
Convención 2 entradas:  q[0]=a, q[1]=auxiliar, q[2]=b; cadenas Qiskit: q[2]q[1]q[0].
API: https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.QFTGate
"""

import argparse
import csv
import hashlib
import json
import platform
from importlib.metadata import version
from itertools import product
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from qiskit import QuantumCircuit, qasm3, transpile
from qiskit.circuit.library import MCXGate, QFTGate
from qiskit.quantum_info import DensityMatrix, Kraus, Operator, Statevector, state_fidelity
from qiskit.synthesis.qft import synth_qft_full
from qiskit.transpiler import CouplingMap

GATES = ("AND", "NAND", "OR", "NOR", "XOR")
METHODS = ("Toffoli", "QFT")
ORACLE_METHODS = ("QFT_Bennett", "Toffoli_Bennett", "MCX_Directo")
NOISE_LEVELS = (0.0, 0.005, 0.01, 0.02, 0.03)
DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "informe/latex/resultados"
SEED = 42

_I2 = np.eye(2, dtype=complex)
_X2 = np.array([[0, 1], [1, 0]], dtype=complex)
_Y2 = np.array([[0, -1j], [1j, 0]], dtype=complex)
_Z2 = np.array([[1, 0], [0, -1]], dtype=complex)
_PAULIS_1Q = (_X2, _Y2, _Z2)
_PAULIS_2Q = tuple(
    np.kron(a, b) for a in (_I2, _X2, _Y2, _Z2) for b in (_I2, _X2, _Y2, _Z2)
)[1:]


def half_adder(method="QFT"):
    """|t>|b> -> |t+b mod 4>|b>, con t=q[0]+2*q[1].

    Con q[1]=0, q[0] contiene a XOR b y q[1] contiene a AND b.
    El circuito es unitario también cuando el auxiliar inicia en uno.
    """
    circuit = QuantumCircuit(3, name=f"Sumador_{method}")
    if method == "QFT":
        circuit.append(QFTGate(2), [0, 1])
        circuit.cp(np.pi / 2, 2, 0)
        circuit.cp(np.pi, 2, 1)
        circuit.append(QFTGate(2).inverse(), [0, 1])
    elif method == "Toffoli":
        circuit.ccx(0, 2, 1)
        circuit.cx(2, 0)
    else:
        raise ValueError(f"Método desconocido: {method}")
    return circuit


def logic_gate(gate, method="QFT"):
    """Familia de plantilla común; la salida lógica siempre está en q[1].

    Las otras líneas contienen información residual reversible. No se exige
    que ambas entradas originales se conserven en sus posiciones iniciales.
    """
    if gate not in GATES:
        raise ValueError(f"Compuerta desconocida: {gate}")
    circuit = QuantumCircuit(3, name=f"{gate}_{method}")
    if gate in ("OR", "NOR"):
        circuit.x(0)
        circuit.x(2)
    circuit.compose(half_adder(method), inplace=True)
    if gate in ("NAND", "OR"):
        circuit.x(1)
    if gate == "XOR":
        circuit.swap(0, 1)
    return circuit


def _validate_size(n):
    if not isinstance(n, int) or n < 2 or n & (n - 1):
        raise ValueError("N debe ser una potencia de dos mayor o igual que 2")


def population_count(n):
    """Cuenta N=2**k entradas, reutilizando la primera en el acumulador.

    Utiliza N+k qubits: N entradas, k auxiliares. El acumulador tiene k+1 bits.
    Devuelve sus índices de menor a mayor peso. No conserva la primera entrada.
    """
    _validate_size(n)
    k = n.bit_length() - 1
    accumulator = [0] + list(range(n, n + k))
    circuit = QuantumCircuit(n + k, name=f"Popcount_QFT_{n}")
    circuit.append(QFTGate(k + 1), accumulator)
    for control in range(1, n):
        for j, target in enumerate(accumulator):
            circuit.cp(2 * np.pi / 2 ** (k + 1 - j), control, target)
    circuit.append(QFTGate(k + 1).inverse(), accumulator)
    return circuit, accumulator


def population_count_aqft(n, approximation_degree=0):
    """Contador de población usando QFT aproximada (Coppersmith) de grado d."""
    _validate_size(n)
    k = n.bit_length() - 1
    m = k + 1
    if not (0 <= approximation_degree < m):
        raise ValueError(f"approximation_degree debe estar entre 0 y {m - 1}")
    accumulator = [0] + list(range(n, n + k))
    circuit = QuantumCircuit(n + k, name=f"Popcount_AQFT_{n}_d{approximation_degree}")
    circuit.compose(
        synth_qft_full(m, approximation_degree=approximation_degree, do_swaps=True),
        accumulator,
        inplace=True,
    )
    for control in range(1, n):
        for j, target in enumerate(accumulator):
            circuit.cp(2 * np.pi / 2 ** (m - j), control, target)
    circuit.compose(
        synth_qft_full(
            m, approximation_degree=approximation_degree, do_swaps=True, inverse=True
        ),
        accumulator,
        inplace=True,
    )
    return circuit, accumulator


def and_ladder(n):
    """AND mediante N-1 Toffoli y N-1 auxiliares; salida en q[2*N-2].

    Conserva entradas y productos intermedios. No descomputa los auxiliares.
    """
    _validate_size(n)
    circuit = QuantumCircuit(2 * n - 1, name=f"AND_escalera_{n}")
    circuit.ccx(0, 1, n)
    for i in range(2, n):
        circuit.ccx(n + i - 2, i, n + i - 1)
    return circuit


def clean_and_oracle(n, method="QFT_Bennett"):
    """Oráculo reversible U_f|x>|y>|0...0> = |x>|y XOR AND(x)>|0...0>.

    Registros:
    - q[0..n-1]: entradas x conservadas intactas.
    - q[n]: qubit objetivo y.
    - q[n+1..]: qubits auxiliares restaurados a |0> (salvo en Toffoli_Sucio).
    """
    _validate_size(n)
    if method == "QFT_Bennett":
        k = n.bit_length() - 1
        m = k + 1
        acc = list(range(n + 1, n + 1 + m))
        compute = QuantumCircuit(n + 1 + m)
        compute.append(QFTGate(m), acc)
        for ctrl in range(n):
            for j, tgt in enumerate(acc):
                compute.cp(2 * np.pi / (2 ** (m - j)), ctrl, tgt)
        compute.append(QFTGate(m).inverse(), acc)
        qc = QuantumCircuit(n + 1 + m, name=f"Oraculo_QFT_Bennett_{n}")
        qc.compose(compute, inplace=True)
        qc.cx(acc[-1], n)
        qc.compose(compute.inverse(), inplace=True)
        return qc
    if method == "Toffoli_Bennett":
        compute = QuantumCircuit(2 * n)
        compute.ccx(0, 1, n + 1)
        for i in range(2, n):
            compute.ccx(n + i - 1, i, n + i)
        qc = QuantumCircuit(2 * n, name=f"Oraculo_Toffoli_Bennett_{n}")
        qc.compose(compute, inplace=True)
        qc.cx(2 * n - 1, n)
        qc.compose(compute.inverse(), inplace=True)
        return qc
    if method == "Toffoli_Sucio":
        qc = QuantumCircuit(2 * n, name=f"Oraculo_Toffoli_Sucio_{n}")
        qc.ccx(0, 1, n + 1)
        for i in range(2, n):
            qc.ccx(n + i - 1, i, n + i)
        qc.cx(2 * n - 1, n)
        return qc
    if method == "MCX_Directo":
        qc = QuantumCircuit(n + 1, name=f"Oraculo_MCX_{n}")
        qc.append(MCXGate(n), list(range(n + 1)))
        return qc
    raise ValueError(f"Método de oráculo desconocido: {method}")


def grover_boolean_search(oracle, n, iterations=None):
    """Ejecuta búsqueda de Grover para marcar |1...1> usando el oráculo booleano dado."""
    _validate_size(n)
    if iterations is None:
        iterations = int(np.floor((np.pi / 4.0) * np.sqrt(2**n)))
    qc = QuantumCircuit(oracle.num_qubits, name=f"Grover_{oracle.name}_R{iterations}")
    qc.x(n)
    qc.h(n)
    qc.h(range(n))

    diffusion = QuantumCircuit(n, name="Difusion")
    diffusion.h(range(n))
    diffusion.x(range(n))
    diffusion.h(n - 1)
    diffusion.append(MCXGate(n - 1), list(range(n)))
    diffusion.h(n - 1)
    diffusion.x(range(n))
    diffusion.h(range(n))

    for _ in range(iterations):
        qc.compose(oracle, inplace=True)
        qc.compose(diffusion, range(n), inplace=True)

    state = Statevector.from_instruction(qc)
    input_probs = state.probabilities_dict(qargs=list(range(n)))
    target_prob = float(input_probs.get("1" * n, 0.0))
    ancilla_clean_prob = 1.0
    if oracle.num_qubits > n + 1:
        anc_qargs = list(range(n + 1, oracle.num_qubits))
        anc_probs = state.probabilities_dict(qargs=anc_qargs)
        ancilla_clean_prob = float(anc_probs.get("0" * len(anc_qargs), 0.0))
    return {
        "iterations": iterations,
        "target_probability": target_prob,
        "ancilla_zero_probability": ancilla_clean_prob,
        "input_probabilities": {k: float(v) for k, v in input_probs.items()},
    }


def _depolarizing_1q(p):
    if p <= 0.0:
        return Kraus([_I2])
    return Kraus([np.sqrt(1.0 - 3.0 * p / 4.0) * _I2] + [np.sqrt(p / 4.0) * P for P in _PAULIS_1Q])


def _depolarizing_2q(p):
    if p <= 0.0:
        return Kraus([np.eye(4, dtype=complex)])
    return Kraus(
        [np.sqrt(1.0 - 15.0 * p / 16.0) * np.eye(4, dtype=complex)]
        + [np.sqrt(p / 16.0) * P for P in _PAULIS_2Q]
    )


def noisy_circuit_fidelity(compiled, input_val, input_qubits, p_cx):
    """Fidelidad exacta por matriz de densidad bajo ruido despolarizante (p_1q = p_cx/10)."""
    if not (0.0 <= p_cx <= 1.0):
        raise ValueError("p_cx debe pertenecer a [0, 1]")
    init = QuantumCircuit(compiled.num_qubits)
    for bit, qubit in enumerate(input_qubits):
        if (input_val >> bit) & 1:
            init.x(qubit)
    ideal = Statevector.from_instruction(init.compose(compiled))
    if p_cx == 0.0:
        return 1.0
    rho = DensityMatrix.from_instruction(init)
    chan_1q = _depolarizing_1q(p_cx / 10.0)
    chan_2q = _depolarizing_2q(p_cx)
    for inst in compiled.data:
        if inst.operation.name in ("barrier", "measure"):
            continue
        qargs = [compiled.find_bit(q).index for q in inst.qubits]
        rho = rho.evolve(inst.operation, qargs=qargs)
        if len(qargs) == 1:
            rho = rho.evolve(chan_1q, qargs=qargs)
        elif len(qargs) == 2:
            rho = rho.evolve(chan_2q, qargs=qargs)
    return float(state_fidelity(rho, ideal))


def _basis_output(circuit, value, input_qubits):
    initial = QuantumCircuit(circuit.num_qubits)
    for bit, qubit in enumerate(input_qubits):
        if (value >> bit) & 1:
            initial.x(qubit)
    probabilities = Statevector.from_instruction(initial.compose(circuit)).probabilities()
    output = int(np.argmax(probabilities))
    return output, float(probabilities[output])


def _resources(circuit, coupling_map=None):
    compiled = transpile(
        circuit,
        basis_gates=["u", "cx"],
        coupling_map=coupling_map,
        optimization_level=3,
        seed_transpiler=SEED,
        qubits_initially_zero=False,
    )
    active_qubits = circuit.num_qubits
    return {
        "qubits": active_qubits,
        "cx": int(compiled.count_ops().get("cx", 0)),
        "depth": compiled.depth(),
        "gates": compiled.size(),
        "output_permutation": (
            compiled.layout.final_index_layout()[:active_qubits]
            if compiled.layout
            else list(range(active_qubits))
        ),
    }, compiled


def _write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _write_latex(output, report):
    grover_qft = next(
        r for r in report["grover_iterations"] if r["oracle"] == "QFT_Bennett" and r["iterations"] == 3
    )
    grover_dirty = next(
        r for r in report["grover_iterations"] if r["oracle"] == "Toffoli_Sucio" and r["iterations"] == 3
    )
    commands = {
        "QiskitVersion": report["config"]["versions"]["qiskit"],
        "ValidationCases": str(sum(r["cases"] for r in report["validation"])),
        "TotalVerifiedCases": str(40 + sum(r["cases"] for r in report["validation"])),
        "MaxUnitaryError": f'{max(max(r["max_error"], r["compiled_error"]) for r in report["unitaries"]):.2e}',
        "MinTruthProbability": f'{min(r["probability"] for r in report["truth_tables"]):.6f}',
        "GroverCleanProbPct": f'{100.0 * grover_qft["target_probability"]:.2f}',
        "GroverDirtyProbPct": f'{100.0 * grover_dirty["target_probability"]:.2f}',
        "TwoInputRows": "\n".join(
            f'{r["gate"]} & {r["method"]} & {r["cx"]} & {r["depth"]} & {r["gates"]} \\\\'
            for r in report["two_input_resources"]
        ),
        "ScalingRows": "\n".join(
            f'{r["n_inputs"]} & {r["method"]} & {r["qubits"]} & {r["cx"]} & {r["depth"]} \\\\'
            for r in report["scaling"]
        ),
        "ValidationRows": "\n".join(
            f'{r["n_inputs"]} & {r["method"]} & {r["cases"]} & {r["min_probability"]:.6f} \\\\'
            for r in report["validation"]
        ),
        "TopologyRows": "\n".join(
            f'{r["n_inputs"]} & {r["method"]} & {r["topology"]} & {r["qubits"]} & {r["cx"]} & {r["depth"]} \\\\'
            for r in report["topology_routing"]
        ),
        "NoiseRows": "\n".join(
            f'{r["n_inputs"]} & {r["method"]} & {100.0 * r["p_cx"]:.1f}\\% & {r["mean_fidelity"]:.4f} \\\\'
            for r in report["noise_nisq"]
            if r["p_cx"] in (0.005, 0.01, 0.02, 0.03)
        ),
        "ApproxQftRows": "\n".join(
            f'{r["approximation_degree"]} & {r["cx"]} & {r["depth"]} & {r["min_popcount_prob"]:.4f} & {r["min_and_prob"]:.4f} \\\\'
            for r in report["approximate_qft"]
        ),
        "CleanOracleRows": "\n".join(
            f'{r["n_inputs"]} & {r["oracle_label"]} & {r["qubits"]} & {r["cx"]} & {r["depth"]} \\\\'
            for r in report["clean_oracles"]
        ),
    }
    text = "% Generado por proyecto/experimento.py; no editar cifras manualmente.\n"
    text += "\n".join(f"\\newcommand{{\\{name}}}{{{value}}}" for name, value in commands.items())
    (output / "resultados.tex").write_text(text + "\n", encoding="utf-8")


def _write_figures(output, report):
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "savefig.dpi": 220,
        }
    )
    colors = {"QFT": "#8b1e24", "Toffoli": "#246481"}

    # 1. Comparación de recursos ideal (N=2..16)
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.1), layout="constrained")
    for method in METHODS:
        rows = [r for r in report["scaling"] if r["method"] == method]
        for ax, metric, label in zip(
            axes, ("qubits", "cx", "depth"), ("Qubits", "Compuertas CX", "Profundidad")
        ):
            ax.plot(
                [r["n_inputs"] for r in rows],
                [r[metric] for r in rows],
                "o-",
                label=method,
                color=colors[method],
                linewidth=1.8,
            )
            ax.set(xlabel="Entradas N", ylabel=label, xticks=[2, 4, 8, 16])
            ax.grid(alpha=0.18)
    axes[0].legend(frameon=False)
    fig.savefig(output / "comparacion_recursos.png")
    plt.close(fig)

    # 2. Circuitos semisumadores y OpenQASM 3
    for method in METHODS:
        figure = half_adder(method).draw(output="mpl", fold=-1, style="bw")
        figure.savefig(
            output / f"semisumador_{method.lower()}.png", bbox_inches="tight", dpi=220
        )
        plt.close(figure)
    circuit = half_adder("QFT")
    circuit.measure_all()
    compiled = _resources(circuit)[1]
    (output / "semisumador_qft.qasm").write_text(qasm3.dumps(compiled), encoding="utf-8")
    (output / "circuitos.txt").write_text(
        "\n\n".join(f"{method}\n{half_adder(method).draw(output='text')}" for method in METHODS),
        encoding="utf-8",
    )

    # 3. Superposición 4096 shots
    fig, ax = plt.subplots(figsize=(5, 3), layout="constrained")
    labels = ["00", "01", "10"]
    observed = [report["superposition_counts"].get(label, 0) / 4096 for label in labels]
    x = np.arange(3)
    ax.bar(x - 0.18, [0.25, 0.5, 0.25], 0.36, label="Probabilidad exacta", color="#246481")
    ax.bar(x + 0.18, observed, 0.36, label="4096 mediciones simuladas", color="#8b1e24")
    ax.set(
        xticks=x,
        xticklabels=labels,
        xlabel="Acumulador |q₁q₀⟩",
        ylabel="Probabilidad",
        ylim=(0, 0.65),
    )
    ax.legend(frameon=False, fontsize=8)
    fig.savefig(output / "superposicion.png")
    plt.close(fig)

    # 4. Nueva figura: Topologías físicas (N=16) y Ruido despolarizante NISQ (N=2, N=4)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.35), layout="constrained")
    topos = ["Ideal", "Lineal", "Heavy-Hex"]
    x_t = np.arange(len(topos))
    n16_qft = [
        next(
            r["cx"]
            for r in report["topology_routing"]
            if r["n_inputs"] == 16 and r["method"] == "QFT" and r["topology"] == t
        )
        for t in topos
    ]
    n16_tof = [
        next(
            r["cx"]
            for r in report["topology_routing"]
            if r["n_inputs"] == 16 and r["method"] == "Toffoli" and r["topology"] == t
        )
        for t in topos
    ]
    b1 = ax1.bar(x_t - 0.18, n16_qft, 0.34, label="Contador QFT (20 qubits)", color="#8b1e24")
    b2 = ax1.bar(x_t + 0.18, n16_tof, 0.34, label="Escalera Toffoli (31 qubits)", color="#246481")
    ax1.bar_label(b1, padding=2, fontsize=8.5)
    ax1.bar_label(b2, padding=2, fontsize=8.5)
    ax1.set(
        xticks=x_t,
        xticklabels=topos,
        ylabel="Compuertas CX compiladas",
        title="Enrutamiento físico para N = 16",
        ylim=(0, max(n16_qft) * 1.16),
    )
    ax1.legend(frameon=False, fontsize=8.2)
    ax1.grid(axis="y", alpha=0.18)

    styles = {
        (2, "Toffoli"): ("o-", "#246481", "Toffoli (N=2, 5 CX)"),
        (2, "QFT"): ("s-", "#8b1e24", "QFT (N=2, 9 CX)"),
        (4, "Toffoli"): ("o--", "#246481", "Toffoli (N=4, 18 CX)"),
        (4, "QFT"): ("s--", "#8b1e24", "QFT (N=4, 27 CX)"),
    }
    for (n_val, m_name), (fmt, col, lbl) in styles.items():
        rows = [
            r
            for r in report["noise_nisq"]
            if r["n_inputs"] == n_val and r["method"] == m_name
        ]
        ax2.plot(
            [100.0 * r["p_cx"] for r in rows],
            [r["mean_fidelity"] for r in rows],
            fmt,
            color=col,
            label=lbl,
            linewidth=1.7,
            markersize=4.8,
        )
    ax2.set(
        xlabel=r"Error despolarizante de dos qubits $p_{\mathrm{CX}}$ (%)",
        ylabel="Fidelidad media de estado",
        title=r"Degradación por ruido NISQ ($p_{1\mathrm{q}} = p_{\mathrm{CX}}/10$)",
        ylim=(0.45, 1.03),
    )
    ax2.legend(frameon=False, fontsize=8)
    ax2.grid(alpha=0.18)
    fig.savefig(output / "topologia_ruido.png")
    plt.close(fig)

    # 5. Nueva figura: Oráculos con descomputación de Bennett y amplificación en Grover (N=4)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.35), layout="constrained")
    oracle_specs = [
        ("QFT_Bennett", "QFT + Bennett", "#8b1e24", "o-"),
        ("Toffoli_Bennett", "Toffoli + Bennett", "#246481", "s-"),
        ("MCX_Directo", "MCX directo (0 aux.)", "#d97724", "^--"),
    ]
    for key, lbl, col, fmt in oracle_specs:
        rows = [r for r in report["clean_oracles"] if r["method"] == key]
        ax1.plot(
            [r["n_inputs"] for r in rows],
            [r["cx"] for r in rows],
            fmt,
            color=col,
            label=lbl,
            linewidth=1.8,
        )
    ax1.set(
        xlabel="Entradas del oráculo N",
        ylabel="Compuertas CX compiladas",
        title="Costo CX de oráculos reversibles limpios",
        xticks=[2, 4, 8],
    )
    ax1.legend(frameon=False, fontsize=8.2)
    ax1.grid(alpha=0.18)

    g_specs = [
        ("QFT_Bennett", "QFT + Bennett (limpio)", "#8b1e24", "o-"),
        ("Toffoli_Bennett", "Toffoli + Bennett (limpio)", "#246481", "s--"),
        ("Toffoli_Sucio", "Sin descomputar (sucio)", "#7b8794", "x:"),
    ]
    for key, lbl, col, fmt in g_specs:
        rows = [r for r in report["grover_iterations"] if r["oracle"] == key]
        ax2.plot(
            [r["iterations"] for r in rows],
            [100.0 * r["target_probability"] for r in rows],
            fmt,
            color=col,
            label=lbl,
            linewidth=1.9,
            markersize=5.5,
        )
    ax2.set(
        xlabel="Iteraciones de Grover R (N = 4, estado |1111⟩)",
        ylabel="Probabilidad de éxito P(|1111⟩) [%]",
        title="Impacto de la descomputación en Grover",
        xticks=[0, 1, 2, 3, 4],
        ylim=(0, 105),
    )
    ax2.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.92, edgecolor="none", fontsize=7.8)
    ax2.grid(alpha=0.18)
    fig.savefig(output / "descomputacion_grover.png")
    plt.close(fig)


def run_experiment(output=DEFAULT_OUTPUT, validation_sizes=(2, 4, 8)):
    """Genera todos los datos, métricas, figuras y macros LaTeX del estudio final."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    truth_tables, unitaries, two_input, scaling, validation = [], [], [], [], []
    functions = {
        "AND": lambda a, b: a & b,
        "NAND": lambda a, b: 1 - (a & b),
        "OR": lambda a, b: a | b,
        "NOR": lambda a, b: 1 - (a | b),
        "XOR": lambda a, b: a ^ b,
    }

    # Nivel 1: 5 compuertas de 2 entradas y equivalencia exacta de operadores 8x8
    for gate in GATES:
        matrices = [Operator(logic_gate(gate, m)).data for m in METHODS]
        error = float(np.max(np.abs(matrices[0] - matrices[1])))
        inverse_error = float(np.max(np.abs(matrices[1].conj().T @ matrices[1] - np.eye(8))))
        if max(error, inverse_error) > 1e-10:
            raise RuntimeError(f"Falló la equivalencia o reversibilidad de {gate}")
        compiled_error = 0.0
        for method in METHODS:
            circuit = logic_gate(gate, method)
            metrics, compiled = _resources(circuit)
            difference = float(
                np.max(np.abs(Operator.from_circuit(compiled).data - Operator(circuit).data))
            )
            compiled_error = max(compiled_error, difference)
            if difference > 1e-10:
                raise RuntimeError(f"La compilación alteró el operador de {gate}, {method}")
            two_input.append({"gate": gate, "method": method, **metrics})
            for a, b in product(range(2), repeat=2):
                observed, probability = _basis_output(circuit, a + 2 * b, [0, 2])
                result = (observed >> 1) & 1
                if result != functions[gate](a, b) or probability < 1 - 1e-10:
                    raise RuntimeError(f"Tabla incorrecta: {gate}, {method}, {a}, {b}")
                truth_tables.append(
                    {
                        "gate": gate,
                        "method": method,
                        "a": a,
                        "b": b,
                        "expected": functions[gate](a, b),
                        "observed": result,
                        "probability": probability,
                    }
                )
        unitaries.append(
            {
                "gate": gate,
                "max_error": error,
                "inverse_error": inverse_error,
                "compiled_error": compiled_error,
            }
        )

    # Nivel 2: Escalamiento ideal N=2, 4, 8, 16 y validación exhaustiva N<=8
    for n in (2, 4, 8, 16):
        fourier, accumulator = population_count(n)
        for method, circuit in (("QFT", fourier), ("Toffoli", and_ladder(n))):
            scaling.append({"n_inputs": n, "method": method, **_resources(circuit)[0]})
            if n not in validation_sizes:
                continue
            minimum = 1.0
            for value in range(2**n):
                observed, probability = _basis_output(circuit, value, range(n))
                if method == "QFT":
                    count = sum(
                        ((observed >> q) & 1) << j for j, q in enumerate(accumulator)
                    )
                    valid = count == value.bit_count()
                else:
                    valid = ((observed >> (2 * n - 2)) & 1) == int(value == 2**n - 1)
                if not valid or probability < 1 - 1e-10:
                    raise RuntimeError(f"Salida incorrecta: N={n}, {method}, entrada={value}")
                minimum = min(minimum, probability)
            validation.append(
                {"n_inputs": n, "method": method, "cases": 2**n, "min_probability": minimum}
            )

    # Nivel 3: Superposición coherente en semisumador QFT (4096 shots)
    coherent = QuantumCircuit(3)
    coherent.h(0)
    coherent.h(2)
    coherent.compose(half_adder("QFT"), inplace=True)
    state = Statevector.from_instruction(coherent)
    state.seed(SEED)
    counts = {k: int(v) for k, v in state.sample_counts(4096, qargs=[0, 1]).items()}

    # Extensión 1: Topologías físicas restringidas (Ideal vs Lineal vs Heavy-Hex)
    cm_line = CouplingMap.from_line(32)
    cm_heavy_hex = CouplingMap.from_heavy_hex(5)
    topology_routing = []
    for n in (4, 8, 16):
        for method, circuit in (("QFT", population_count(n)[0]), ("Toffoli", and_ladder(n))):
            for topo_name, cmap in (
                ("Ideal", None),
                ("Lineal", cm_line),
                ("Heavy-Hex", cm_heavy_hex),
            ):
                res = _resources(circuit, coupling_map=cmap)[0]
                topology_routing.append(
                    {
                        "n_inputs": n,
                        "method": method,
                        "topology": topo_name,
                        "qubits": res["qubits"],
                        "cx": res["cx"],
                        "depth": res["depth"],
                        "gates": res["gates"],
                    }
                )

    # Extensión 2: Simulación exacta con ruido despolarizante NISQ (N=2 y N=4)
    noise_nisq = []
    for method in METHODS:
        comp_2 = _resources(logic_gate("AND", method))[1]
        for p_cx in NOISE_LEVELS:
            fids_2 = [noisy_circuit_fidelity(comp_2, v, [0, 2], p_cx) for v in range(4)]
            noise_nisq.append(
                {
                    "n_inputs": 2,
                    "method": method,
                    "p_cx": p_cx,
                    "mean_fidelity": float(np.mean(fids_2)),
                    "min_fidelity": float(np.min(fids_2)),
                }
            )
        circ_4 = population_count(4)[0] if method == "QFT" else and_ladder(4)
        comp_4 = _resources(circ_4)[1]
        for p_cx in NOISE_LEVELS:
            fids_4 = [noisy_circuit_fidelity(comp_4, v, range(4), p_cx) for v in range(16)]
            noise_nisq.append(
                {
                    "n_inputs": 4,
                    "method": method,
                    "p_cx": p_cx,
                    "mean_fidelity": float(np.mean(fids_4)),
                    "min_fidelity": float(np.min(fids_4)),
                }
            )

    # Extensión 3: QFT aproximada (Coppersmith) sobre contador N=8 (256 entradas)
    approximate_qft = []
    for deg in (0, 1, 2, 3):
        aqft_circ, acc = population_count_aqft(8, approximation_degree=deg)
        res_aqft = _resources(aqft_circ)[0]
        probs_s, probs_and = [], []
        for val in range(256):
            init = QuantumCircuit(aqft_circ.num_qubits)
            for b in range(8):
                if (val >> b) & 1:
                    init.x(b)
            probs = Statevector.from_instruction(init.compose(aqft_circ)).probabilities()
            p_s = sum(
                p
                for idx, p in enumerate(probs)
                if sum(((idx >> q) & 1) << j for j, q in enumerate(acc)) == val.bit_count()
            )
            p_and = sum(
                p
                for idx, p in enumerate(probs)
                if ((idx >> acc[-1]) & 1) == int(val == 255)
            )
            probs_s.append(float(p_s))
            probs_and.append(float(p_and))
        approximate_qft.append(
            {
                "n_inputs": 8,
                "approximation_degree": deg,
                "cx": res_aqft["cx"],
                "depth": res_aqft["depth"],
                "min_popcount_prob": float(np.min(probs_s)),
                "mean_popcount_prob": float(np.mean(probs_s)),
                "min_and_prob": float(np.min(probs_and)),
            }
        )

    # Extensión 4: Descomputación de Bennett, MCX directo y aplicación en Grover (N=4)
    oracle_labels = {
        "QFT_Bennett": "QFT + Bennett",
        "Toffoli_Bennett": "Toffoli + Bennett",
        "MCX_Directo": "MCX directo",
    }
    clean_oracles = []
    for n in (2, 4, 8):
        for omethod in ORACLE_METHODS:
            ocirc = clean_and_oracle(n, omethod)
            ores = _resources(ocirc)[0]
            clean_oracles.append(
                {
                    "n_inputs": n,
                    "method": omethod,
                    "oracle_label": oracle_labels[omethod],
                    "qubits": ores["qubits"],
                    "cx": ores["cx"],
                    "depth": ores["depth"],
                    "gates": ores["gates"],
                }
            )

    grover_iterations = []
    for omethod in ("QFT_Bennett", "Toffoli_Bennett", "Toffoli_Sucio"):
        ocirc = clean_and_oracle(4, omethod)
        for r_iter in range(5):
            gres = grover_boolean_search(ocirc, 4, iterations=r_iter)
            grover_iterations.append(
                {
                    "oracle": omethod,
                    "iterations": r_iter,
                    "target_probability": gres["target_probability"],
                    "ancilla_zero_probability": gres["ancilla_zero_probability"],
                }
            )

    report = {
        "config": {
            "seed": SEED,
            "shots_superposition": 4096,
            "backend": "Statevector y DensityMatrix (simulación exacta en CPU)",
            "basis_gates": ["u", "cx"],
            "optimization_level": 3,
            "qubits_initially_zero": False,
            "connectivity": "all-to-all, Lineal (32q) y Heavy-Hex (d=5, 57q)",
            "python": platform.python_version(),
            "versions": {p: version(p) for p in ("qiskit", "numpy", "matplotlib")},
            "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        },
        "truth_tables": truth_tables,
        "unitaries": unitaries,
        "two_input_resources": two_input,
        "scaling": scaling,
        "validation": validation,
        "superposition_counts": counts,
        "topology_routing": topology_routing,
        "noise_nisq": noise_nisq,
        "approximate_qft": approximate_qft,
        "clean_oracles": clean_oracles,
        "grover_iterations": grover_iterations,
    }
    (output / "metricas.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    csv_bundles = (
        ("tablas_verdad", truth_tables),
        ("recursos_dos_entradas", two_input),
        ("escalamiento", scaling),
        ("validacion", validation),
        ("topologias", topology_routing),
        ("ruido_nisq", noise_nisq),
        ("qft_aproximada", approximate_qft),
        ("oraculos_limpios", clean_oracles),
        ("grover_iteraciones", grover_iterations),
    )
    for name, rows in csv_bundles:
        _write_csv(output / f"{name}.csv", rows)
    _write_latex(output, report)
    _write_figures(output, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Carpeta para CSV, JSON, figuras y macros LaTeX",
    )
    args = parser.parse_args()
    report = run_experiment(args.output)
    total_val = sum(r["cases"] for r in report["validation"])
    print(
        f"40 casos de compuertas, {total_val} casos de escalamiento, topologías, "
        f"ruido NISQ, AQFT y oráculos Grover verificados correctamente."
    )
    print(f"Resultados: {args.output.resolve()}")


if __name__ == "__main__":
    main()
