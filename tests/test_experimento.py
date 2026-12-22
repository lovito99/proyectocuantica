"""Validación independiente de tablas, fases, topologías, ruido NISQ, AQFT y oráculos Grover."""

import csv
import json
import subprocess
import sys
from itertools import product

import numpy as np
import pytest
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Operator, Statevector

from proyecto.experimento import (
    SEED,
    and_ladder,
    clean_and_oracle,
    grover_boolean_search,
    half_adder,
    logic_gate,
    noisy_circuit_fidelity,
    population_count,
    population_count_aqft,
    run_experiment,
)


def test_fourier_adder_adds_modulo_four_without_relative_phases():
    expected = np.zeros((8, 8), dtype=complex)
    for accumulator, control in product(range(4), range(2)):
        expected[(accumulator + control) % 4 + 4 * control, accumulator + 4 * control] = 1
    for method in ("QFT", "Toffoli"):
        np.testing.assert_allclose(Operator(half_adder(method)).data, expected, atol=1e-12)


@pytest.mark.parametrize("gate", ["AND", "NAND", "OR", "NOR", "XOR"])
def test_both_families_implement_truth_table_and_same_full_unitary(gate):
    functions = {
        "AND": lambda a, b: a & b,
        "NAND": lambda a, b: 1 - (a & b),
        "OR": lambda a, b: a | b,
        "NOR": lambda a, b: 1 - (a | b),
        "XOR": lambda a, b: a ^ b,
    }
    direct = Operator(logic_gate(gate, "Toffoli")).data
    fourier = Operator(logic_gate(gate, "QFT")).data
    np.testing.assert_allclose(fourier, direct, atol=1e-12)
    np.testing.assert_allclose(fourier.conj().T @ fourier, np.eye(8), atol=1e-12)
    for a, b in product(range(2), repeat=2):
        probabilities = np.abs(fourier[:, a + 4 * b]) ** 2
        success = sum(
            p for k, p in enumerate(probabilities) if (k >> 1) & 1 == functions[gate](a, b)
        )
        assert success == pytest.approx(1)


def test_popcount_and_ladder_match_independent_integer_arithmetic():
    for n in (2, 4):
        popcount, accumulator = population_count(n)
        ladder = and_ladder(n)
        for value in range(2**n):
            initial = QuantumCircuit(popcount.num_qubits)
            for bit in range(n):
                if (value >> bit) & 1:
                    initial.x(bit)
            state = Statevector.from_instruction(initial.compose(popcount))
            output = int(np.argmax(state.probabilities()))
            count = sum(((output >> qubit) & 1) << j for j, qubit in enumerate(accumulator))
            assert count == value.bit_count()
            assert state.probabilities()[output] == pytest.approx(1)
            initial_ladder = QuantumCircuit(ladder.num_qubits)
            for bit in range(n):
                if (value >> bit) & 1:
                    initial_ladder.x(bit)
            state_ladder = Statevector.from_instruction(initial_ladder.compose(ladder))
            output_ladder = int(np.argmax(state_ladder.probabilities()))
            assert (output_ladder >> (2 * n - 2)) & 1 == int(value == 2**n - 1)


@pytest.mark.parametrize("n", [0, 1, 3, -2])
def test_scaling_requires_power_of_two_inputs(n):
    with pytest.raises(ValueError, match="potencia de dos"):
        population_count(n)
    with pytest.raises(ValueError, match="potencia de dos"):
        and_ladder(n)


@pytest.mark.parametrize("method", ["QFT_Bennett", "Toffoli_Bennett", "MCX_Directo"])
def test_clean_and_oracles_preserve_inputs_and_reset_ancillas(method):
    n = 4
    oracle = clean_and_oracle(n, method)
    for x_val in range(2**n):
        for y_in in (0, 1):
            init = QuantumCircuit(oracle.num_qubits)
            for bit in range(n):
                if (x_val >> bit) & 1:
                    init.x(bit)
            if y_in:
                init.x(n)
            state = Statevector.from_instruction(init.compose(oracle))
            expected_y = y_in ^ int(x_val == (2**n - 1))
            expected_index = x_val | (expected_y << n)  # todos los auxiliares en 0
            assert state.probabilities()[expected_index] == pytest.approx(1.0, abs=1e-12)


def test_bennett_uncomputation_restores_grover_interference():
    theory = float(np.sin(7 * np.arcsin(1 / 4)) ** 2)
    for method in ("QFT_Bennett", "Toffoli_Bennett", "MCX_Directo"):
        result = grover_boolean_search(clean_and_oracle(4, method), 4, iterations=3)
        assert result["target_probability"] == pytest.approx(theory, abs=1e-9)
        assert result["ancilla_zero_probability"] == pytest.approx(1.0, abs=1e-12)

    res_dirty = grover_boolean_search(clean_and_oracle(4, "Toffoli_Sucio"), 4, iterations=3)
    assert res_dirty["target_probability"] == pytest.approx(0.2893, abs=5e-5)
    assert res_dirty["ancilla_zero_probability"] == pytest.approx(0.1545, abs=5e-5)


def test_depolarizing_noise_is_monotonic_and_favors_lower_cx():
    c_tof = transpile(
        logic_gate("AND", "Toffoli"),
        basis_gates=["u", "cx"],
        optimization_level=3,
        seed_transpiler=SEED,
        qubits_initially_zero=False,
    )
    c_qft = transpile(
        logic_gate("AND", "QFT"),
        basis_gates=["u", "cx"],
        optimization_level=3,
        seed_transpiler=SEED,
        qubits_initially_zero=False,
    )
    assert noisy_circuit_fidelity(c_tof, 3, [0, 2], 0.0) == pytest.approx(1.0)
    f_tof_1 = noisy_circuit_fidelity(c_tof, 3, [0, 2], 0.01)
    f_tof_2 = noisy_circuit_fidelity(c_tof, 3, [0, 2], 0.02)
    f_qft_1 = noisy_circuit_fidelity(c_qft, 3, [0, 2], 0.01)
    assert 1.0 > f_tof_1 > f_tof_2 > 0.85
    assert f_tof_1 > f_qft_1


def test_approximate_qft_degree_zero_is_exact_and_degree_one_stays_high():
    exact_c, acc = population_count_aqft(8, approximation_degree=0)
    deg1_c, _ = population_count_aqft(8, approximation_degree=1)
    init = QuantumCircuit(exact_c.num_qubits)
    init.x(range(8))
    p_exact = Statevector.from_instruction(init.compose(exact_c)).probabilities()
    p_deg1 = Statevector.from_instruction(init.compose(deg1_c)).probabilities()
    and_exact = sum(p for i, p in enumerate(p_exact) if ((i >> acc[-1]) & 1) == 1)
    and_deg1 = sum(p for i, p in enumerate(p_deg1) if ((i >> acc[-1]) & 1) == 1)
    assert and_exact == pytest.approx(1.0, abs=1e-12)
    assert and_deg1 > 0.95


def test_cli_demo_runs_all_five_steps_without_input():
    proc = subprocess.run(
        [sys.executable, "-m", "proyecto.demo_exposicion", "--auto"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    for step in range(1, 6):
        assert f"PASO {step}:" in proc.stdout
    assert "Equivalencia matricial 8x8 exacta" in proc.stdout
    assert "3.0%" in proc.stdout
    assert "Grado d=3" in proc.stdout
    assert "Conteo = 0.0028, AND = 0.0381" in proc.stdout
    assert "MCX directo" in proc.stdout
    assert "96.13%" in proc.stdout and "28.93%" in proc.stdout


def test_experiment_exports_real_metrics_and_latex(tmp_path):
    report = run_experiment(tmp_path)
    assert json.loads((tmp_path / "metricas.json").read_text(encoding="utf-8")) == report
    assert len(report["truth_tables"]) == 40
    assert all(row["probability"] > 1 - 1e-12 for row in report["truth_tables"])
    assert all(row["max_error"] < 1e-12 for row in report["unitaries"])
    assert all(row["compiled_error"] < 1e-12 for row in report["unitaries"])
    assert len(report["scaling"]) == 8
    assert len(report["topology_routing"]) == 18
    assert len(report["noise_nisq"]) == 20
    assert len(report["approximate_qft"]) == 4
    assert len(report["clean_oracles"]) == 9
    assert len(report["grover_iterations"]) == 15
    assert sum(row["cases"] for row in report["validation"]) == 552
    with (tmp_path / "validacion.csv").open(encoding="utf-8", newline="") as stream:
        cases = {(int(r["n_inputs"]), r["method"]): int(r["cases"]) for r in csv.DictReader(stream)}
    assert cases == {(n, m): 2**n for n in (2, 4, 8) for m in ("QFT", "Toffoli")}
    counts = report["superposition_counts"]
    assert set(counts) == {"00", "01", "10"}
    assert sum(counts.values()) == 4096
    latex = (tmp_path / "resultados.tex").read_text(encoding="utf-8")
    assert r"\newcommand{\TotalVerifiedCases}{592}" in latex
    qasm = (tmp_path / "semisumador_qft.qasm").read_text(encoding="utf-8")
    assert qasm.startswith("OPENQASM 3.0;")
    assert qasm.count("measure ") == 3
    assert (tmp_path / "comparacion_recursos.png").is_file()
    assert (tmp_path / "topologia_ruido.png").is_file()
    assert (tmp_path / "descomputacion_grover.png").is_file()


def test_interactive_simulator_matches_exported_metrics():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    metrics = json.loads(
        (root / "informe/latex/resultados/metricas.json").read_text(encoding="utf-8")
    )
    html = (root / "visor_interactivo.html").read_text(encoding="utf-8")
    max_err = f'{max(max(r["max_error"], r["compiled_error"]) for r in metrics["unitaries"]):.2e}'
    assert max_err in html
    for r in metrics["grover_iterations"]:
        assert f'{r["target_probability"]:.6f}' in html
    for r in metrics["noise_nisq"]:
        if r["p_cx"] > 0:
            assert f'{r["mean_fidelity"]:.6f}' in html

