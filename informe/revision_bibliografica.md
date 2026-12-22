# Revisión bibliográfica y coherencia del proyecto

Fecha: 21 de diciembre de 2026. La base final reúne 18 entradas verificadas:
los cuatro antecedentes recientes (2024–2026), nueve obras fundamentales de
cómputo reversible, síntesis, aritmética de Fourier y búsqueda cuántica, y cinco
referencias oficiales de la API de Qiskit. La primera entrega PDF contenía
cuatro antecedentes, que se conservaron íntegramente. Esta revisión es dirigida.

Se contrastaron metadatos y aportes con publicaciones, preprints de autores y
documentación oficial. No equivale a reproducir todos los experimentos ni a leer
íntegramente el libro de Nielsen y Chuang. Cuando la página editorial no fue
accesible se indica la alternativa consultada. Las claves son estables; la
numeración IEEE depende del orden de cita de cada documento.

| Clave | Fuente contrastada | Aporte y correspondencia con el proyecto |
| --- | --- | --- |
| `kaltehei2026` | [Wiley, DOI 10.1155/que2/9882453](https://onlinelibrary.wiley.com/doi/10.1155/que2/9882453), 2026, art. 9882453 | Arquitectura de semisumador QFT, X/SWAP y contador de población. El código adopta la arquitectura y calcula métricas propias. Los resultados físicos del artículo no son resultados del proyecto. |
| `escanez2026` | [Oxford, 34(1), jzaf019](https://academic.oup.com/jigpal/article/34/1/jzaf019/8443240), 2026 | QuantumSolver Composer y composición de lógica y cifradores. Fundamenta la organización modular; no se implementan sus cifradores ni reset. |
| `clarino2025` | [Texto editorial J-STAGE](https://www.jstage.jst.go.jp/article/transinf/E108.D/4/E108.D_2024EDP7194/_article), E108-D(4), 320–329 | Shannon/Davio y reducción T en pares de cómputo/descomputación. Motiva revisar fases; no se ejecuta su síntesis LUT ni se reporta reducción T propia. La paginación 320–327 de la primera entrega ya estaba corregida en el LaTeX actual. |
| `hajjdiab2024` | [Preprint de los autores](https://arxiv.org/abs/2303.00075); edición Physica Scripta 99(8), 085127, DOI 10.1088/1402-4896/ad5c17 | Q-Map es una técnica visual de realización booleana. Se usa como antecedente; no está implementada. El preprint es de 2023 y la edición citada de 2024; el DOI editorial no se pudo abrir con el navegador de consulta. |
| `nielsen2010` | [Ficha de Cambridge, edición del décimo aniversario](https://www.cambridge.org/highereducation/books/quantum-computation-and-quantum-information/01E10196D0A682A6AEFFEA52D53BE9AE) | Estados, medición, tensor y unitariedad. Se comprobaron los datos de edición; no se realizó lectura íntegra del libro. |
| `draper2000` | [Preprint original](https://arxiv.org/abs/quant-ph/0008033), 2000 | Suma mediante QFT y fases controladas; respalda la ecuación de suma modular. |
| `qftdocs` | [IBM QFTGate](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.QFTGate) | Definición y API de QFT usada por `half_adder` y `population_count`. |
| `statedocs` | [IBM Statevector](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.quantum_info.Statevector) | Simulación ideal de entradas y muestreo; no modela ruido físico por sí sola. |
| `compiledocs` | [IBM compiler/transpile](https://quantum.cloud.ibm.com/docs/en/api/qiskit/compiler) | Base, semilla, optimización y `qubits_initially_zero`; corresponde a `_resources`. |
| `operatordocs` | [IBM Operator](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.quantum_info.Operator) | Matrices y consideración del layout con `from_circuit`; respalda la comparación de operadores compilados. |
| `bennett1973` | [Artículo original digitalizado](https://worrydream.com/refs/Bennett_1973_-_Logical_Reversibility_of_Computation.pdf), IBM J. Res. Dev. 17(6), 525–532 | Cómputo reversible y eliminación de historia ($U_{\text{comp}} \to \text{CNOT} \to U_{\text{comp}}^\dagger$). Fundamenta y se implementa explícitamente en `clean_and_oracle` para restaurar auxiliares a $\lvert 0\dots 0\rangle$ en búsqueda de Grover. |
| `barenco1995` | [Preprint original](https://arxiv.org/abs/quant-ph/9503016), Phys. Rev. A 52, 3457–3467 | Universalidad de puertas de un qubit y CNOT, controles múltiples. Respalda la base común; no prueba que nuestra compilación sea mínima. |
| `cuccaro2004` | [Preprint original](https://arxiv.org/abs/quant-ph/0410184), 2004 | Sumador ripple-carry lineal con un auxiliar. Delimita la comparación: una escalera AND no representa todos los diseños Toffoli. No se implementa este sumador. |
| `maslov2016` | [Preprint y referencia editorial](https://arxiv.org/abs/1508.03273), Phys. Rev. A 93, 022311 | Identidades de fase relativa bajo condiciones concretas. Respalda la precaución con fases; se mantienen Toffoli exactas. Preprint de 2015, edición de 2016. |
| `shende2006` | [Versión de autores](https://arxiv.org/abs/quant-ph/0406176) y [registro NIST](https://www.nist.gov/publications/synthesis-quantum-logic-circuits) | Síntesis de unitarias, costo CNOT y conectividad. Fundamenta las métricas, no se implementa su algoritmo. Preprint de 2004 revisado en 2006. |
| `coppersmith2002` | [Preprint original e identificación del informe](https://arxiv.org/abs/quant-ph/0201067) | QFT aproximada: informe IBM RC 19642 de 1994 depositado en 2002. Respalda el experimento propio de truncamiento de grados $d\in\{0,1,2,3\}$ sobre $N=8$. |
| `grover1996` | [ACM STOC 1996, DOI 10.1145/237814.237866](https://doi.org/10.1145/237814.237866) | Algoritmo de amplificación de amplitudes de Grover. Fundamenta y valida nuestros oráculos booleanos reversibles con y sin descomputación de Bennett ($N=4$). |
| `couplingdocs` | [IBM CouplingMap / DensityMatrix](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.transpiler.CouplingMap) | Grafos de conectividad física (`from_line`, `from_heavy_hex`) y evolución exacta por canales de Kraus despolarizantes en `qiskit.quantum_info`. |

## Coherencia verificada del estudio final

- El artículo científico final (`informe/latex/main.tex`) y las diapositivas citan e integran las **18 entradas** verificadas de `referencias.bib` en pasajes que explican su rol técnico exacto.
- Se precisó que el contador QFT reduce el ancho frente a la escalera Toffoli para $N \ge 4$ (con $N=2$ ambos usan 3 qubits; en $N=16$ QFT usa 20 frente a 31 qubits, $-35.5\%$).
- Se distingue rigurosamente entre simulación exacta en CPU (`Statevector` y `DensityMatrix` con canales de Kraus) y ejecución en hardware criogénico real: $N=2, 4, 8$ se validan exhaustivamente (592 casos ideales totales) y $N=16$ se transpila en topologías `Ideal`, `Lineal` (32q) y `Heavy-Hex` ($d=5$, 57q).
- Las cuatro extensiones del trabajo final quedan implementadas y verificadas con pruebas automatizadas (`pytest`): enrutamiento en topologías físicas restringidas, fidelidad exacta bajo ruido despolarizante NISQ ($p_{1\text{q}}=p_{\text{CX}}/10$), QFT aproximada de Coppersmith ($d\in\{0,1,2,3\}$) y descomputación de Bennett validada dentro del algoritmo de Grover ($N=4$). Q-Map (`hajjdiab2024`), síntesis LUT (`clarino2025`) y sumadores ripple-carry (`cuccaro2004`) se delimitan explícitamente como antecedentes teóricos y de contraste.
- Las referencias de la API oficial de Qiskit registran diciembre de 2026 como fecha de consulta verificada sobre Qiskit 2.6.2.
