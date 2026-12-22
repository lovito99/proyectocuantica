"""Demostración ejecutable paso a paso para la exposición final en vivo (Grupo 2 — UNSAAC).

Uso interactivo (pausa en cada bloque para explicar al docente):
    python -m proyecto.demo_exposicion

Uso continuo sin pausas (verificación rápida o grabación fluida):
    python -m proyecto.demo_exposicion --auto

Ejecutar únicamente un bloque específico (1 al 5):
    python -m proyecto.demo_exposicion --paso 1 --auto
"""

import argparse
import sys

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFTGate
from qiskit.quantum_info import Operator, Statevector
from qiskit.transpiler import CouplingMap

from proyecto.experimento import (
    GATES,
    NOISE_LEVELS,
    SEED,
    and_ladder,
    clean_and_oracle,
    grover_boolean_search,
    half_adder,
    logic_gate,
    noisy_circuit_fidelity,
    population_count,
    population_count_aqft,
)


def _format_ket(statevector, tol=1e-6):
    terms = []
    n_qubits = int(np.log2(len(statevector.data)))
    for idx, amp in enumerate(statevector.data):
        mag = abs(amp)
        if mag > tol:
            bits = format(idx, f"0{n_qubits}b")
            angle_deg = np.degrees(np.angle(amp))
            if abs(angle_deg) < 1e-3:
                coeff = f"{mag:.3f}"
            elif abs(abs(angle_deg) - 180.0) < 1e-3:
                coeff = f"-{mag:.3f}"
            else:
                coeff = f"{mag:.3f}·e^(i{angle_deg:+.0f}°)"
            terms.append(f"{coeff}|{bits}⟩")
    return " + ".join(terms).replace("+ -", "- ")


def _banner(title):
    line = "=" * 78
    print(f"\n{line}\n  {title}\n{line}")


def paso_1_semisumador_fases():
    _banner("PASO 1: EVOLUCIÓN PASO A PASO DEL SEMISUMADOR QFT vs. TOFFOLI (a=1, b=1)")
    print("Convención de registros: q[0]=a, q[1]=c (auxiliar=0), q[2]=b  -> lectura |q2 q1 q0⟩\n")
    print("[Circuito Semisumador QFT]")
    print(half_adder("QFT").draw(output="text"))
    print("\n[Circuito Semisumador Toffoli]")
    print(half_adder("Toffoli").draw(output="text"))

    qc = QuantumCircuit(3)
    qc.x(0)  # a = 1
    qc.x(2)  # b = 1
    print(f"\n1. Estado inicial |b c a⟩ (a=1, c=0, b=1):  ψ₀ = {_format_ket(Statevector.from_instruction(qc))}")

    qc.append(QFTGate(2), [0, 1])
    print(f"2. Tras QFT₂ en acumulador [q0, q1]:        ψ₁ = {_format_ket(Statevector.from_instruction(qc))}")

    qc.cp(np.pi / 2, 2, 0)
    qc.cp(np.pi, 2, 1)
    print(f"3. Tras fases controladas CP(π/2) y CP(π):  ψ₂ = {_format_ket(Statevector.from_instruction(qc))}")

    qc.append(QFTGate(2).inverse(), [0, 1])
    print(f"4. Tras QFT₂† inversa (suma modular 1+1=2): ψ₃ = {_format_ket(Statevector.from_instruction(qc))}")
    print("   -> Lectura final |q2 q1 q0⟩ = |110⟩: q0 = a XOR b = 0 (suma), q1 = a AND b = 1 (acarreo).")

    u_qft = Operator(half_adder("QFT")).data
    u_tof = Operator(half_adder("Toffoli")).data
    diff = float(np.max(np.abs(u_qft - u_tof)))
    print(f"\nEquivalencia matricial 8x8 exacta ||U_QFT - U_Toffoli||_max = {diff:.2e} (< 1e-10)")


def paso_2_cinco_funciones():
    _banner("PASO 2: PLANTILLA UNIFICADA DE 5 FUNCIONES BOOLEANAS (SALIDA EN q[1])")
    header = f"{'Compuerta':<10} | {'(0,0)':<5} {'(0,1)':<5} {'(1,0)':<5} {'(1,1)':<5} | {'CX Tof/QFT':<12} | {'Prof. Tof/QFT':<14} | {'||ΔU||_max'}"
    print(header)
    print("-" * len(header))
    for gate in GATES:
        c_tof = logic_gate(gate, "Toffoli")
        c_qft = logic_gate(gate, "QFT")
        err = float(np.max(np.abs(Operator(c_tof).data - Operator(c_qft).data)))
        outs = []
        for a, b in ((0, 0), (0, 1), (1, 0), (1, 1)):
            init = QuantumCircuit(3)
            if a:
                init.x(0)
            if b:
                init.x(2)
            probs = Statevector.from_instruction(init.compose(c_qft)).probabilities()
            outs.append(str((int(np.argmax(probs)) >> 1) & 1))
        t_tof = transpile(c_tof, basis_gates=["u", "cx"], optimization_level=3, seed_transpiler=SEED, qubits_initially_zero=False)
        t_qft = transpile(c_qft, basis_gates=["u", "cx"], optimization_level=3, seed_transpiler=SEED, qubits_initially_zero=False)
        cx_pair = f"{t_tof.count_ops().get('cx', 0)} / {t_qft.count_ops().get('cx', 0)}"
        dp_pair = f"{t_tof.depth()} / {t_qft.depth()}"
        print(f"{gate:<10} | {outs[0]:<5} {outs[1]:<5} {outs[2]:<5} {outs[3]:<5} | {cx_pair:<12} | {dp_pair:<14} | {err:.2e}")


def paso_3_escalamiento_y_topologia():
    _banner("PASO 3: ESCALAMIENTO MULTIENTRADA Y ENRUTAMIENTO EN TOPOLOGÍA FÍSICA")
    cm_hh = CouplingMap.from_heavy_hex(5)
    header = f"{'N':<4} | {'Qubits QFT/Tof':<15} | {'CX Ideal QFT/Tof':<18} | {'CX Heavy-Hex QFT/Tof':<22} | {'Prof. Heavy-Hex QFT/Tof'}"
    print(header)
    print("-" * len(header))
    for n in (2, 4, 8, 16):
        qft_c, _ = population_count(n)
        tof_c = and_ladder(n)
        q_id = transpile(qft_c, basis_gates=["u", "cx"], optimization_level=3, seed_transpiler=SEED, qubits_initially_zero=False)
        t_id = transpile(tof_c, basis_gates=["u", "cx"], optimization_level=3, seed_transpiler=SEED, qubits_initially_zero=False)
        q_hh = transpile(qft_c, basis_gates=["u", "cx"], coupling_map=cm_hh, optimization_level=3, seed_transpiler=SEED, qubits_initially_zero=False)
        t_hh = transpile(tof_c, basis_gates=["u", "cx"], coupling_map=cm_hh, optimization_level=3, seed_transpiler=SEED, qubits_initially_zero=False)
        cx_id = f"{q_id.count_ops().get('cx', 0)} / {t_id.count_ops().get('cx', 0)}"
        cx_hh = f"{q_hh.count_ops().get('cx', 0)} / {t_hh.count_ops().get('cx', 0)}"
        q_str = f"{qft_c.num_qubits} / {tof_c.num_qubits}"
        print(f"{n:<4} | {q_str:<15} | {cx_id:<18} | {cx_hh:<22} | {q_hh.depth()} / {t_hh.depth()}")


def paso_4_ruido_y_aqft():
    _banner("PASO 4: FIDELIDAD BAJO RUIDO DESPOLARIZANTE NISQ Y QFT APROXIMADA")
    c_tof = transpile(and_ladder(4), basis_gates=["u", "cx"], optimization_level=3, seed_transpiler=SEED, qubits_initially_zero=False)
    c_qft = transpile(population_count(4)[0], basis_gates=["u", "cx"], optimization_level=3, seed_transpiler=SEED, qubits_initially_zero=False)
    print("Fidelidad media de estado para N=4 (16 entradas) bajo ruido p_1q = p_CX / 10:")
    for p_cx in NOISE_LEVELS:
        f_tof = np.mean([noisy_circuit_fidelity(c_tof, v, range(4), p_cx) for v in range(16)])
        f_qft = np.mean([noisy_circuit_fidelity(c_qft, v, range(4), p_cx) for v in range(16)])
        print(f"  p_CX = {100*p_cx:4.1f}%  ->  Fidelidad Toffoli: {f_tof:.4f}  |  Fidelidad QFT: {f_qft:.4f}")

    print("\nQFT aproximada (N=8). Probabilidad mínima de acierto entre las 256 entradas:")
    for deg in range(4):
        aq_c, acc = population_count_aqft(8, approximation_degree=deg)
        aq_t = transpile(aq_c, basis_gates=["u", "cx"], optimization_level=3, seed_transpiler=SEED, qubits_initially_zero=False)
        min_count = min_and = 1.0
        for value in range(256):
            initial = Statevector.from_int(value, 2**aq_c.num_qubits)
            state = initial.evolve(aq_c)
            min_count = min(min_count, state.probabilities(qargs=acc)[value.bit_count()])
            min_and = min(min_and, state.probabilities(qargs=[acc[-1]])[int(value == 255)])
        print(
            f"  Grado d={deg}: CX = {aq_t.count_ops().get('cx', 0):2d}, Prof. = {aq_t.depth():2d}, "
            f"Conteo = {min_count:.4f}, AND = {min_and:.4f}"
        )


def paso_5_descomputacion_grover():
    _banner("PASO 5: DESCOMPUTACIÓN DE BENNETT Y APLICACIÓN EN ORÁCULO DE GROVER (N=4)")
    print("Búsqueda del estado marcado |1111⟩ entre 16 estados (R = 3 iteraciones óptimas):\n")
    for label, method in (
        ("Oráculo MCX directo", "MCX_Directo"),
        ("Oráculo QFT + Descomputación Bennett", "QFT_Bennett"),
        ("Oráculo Toffoli + Descomputación Bennett", "Toffoli_Bennett"),
        ("Escalera Toffoli SIN descomputar auxiliares", "Toffoli_Sucio"),
    ):
        oracle = clean_and_oracle(4, method)
        res = grover_boolean_search(oracle, 4, iterations=3)
        aux = "Sin auxiliares de trabajo"
        if method != "MCX_Directo":
            aux = f"P(aux=|000⟩) = {100*res['ancilla_zero_probability']:6.2f}%"
        print(
            f"  {label:<44} -> P(|1111⟩) = {100*res['target_probability']:6.2f}% | {aux}"
        )


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--auto", action="store_true", help="Ejecutar sin pausas interactivas")
    parser.add_argument("--paso", type=int, choices=[1, 2, 3, 4, 5], help="Ejecutar solo un paso")
    args = parser.parse_args()

    steps = [
        (1, paso_1_semisumador_fases),
        (2, paso_2_cinco_funciones),
        (3, paso_3_escalamiento_y_topologia),
        (4, paso_4_ruido_y_aqft),
        (5, paso_5_descomputacion_grover),
    ]
    selected = [s for s in steps if args.paso is None or s[0] == args.paso]
    for idx, (_, fn) in enumerate(selected):
        fn()
        if not args.auto and idx < len(selected) - 1:
            input("\n[Presiona ENTER para avanzar al siguiente paso de la demostración...] ")
    print("\nDemostración completada exitosamente.")


if __name__ == "__main__":
    main()
