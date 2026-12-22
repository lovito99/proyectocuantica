# Circuitos cuánticos reversibles para funciones booleanas en Qiskit

Proyecto semestral final de **Computación Cuántica (IF460AIN)**, Escuela Profesional de Ingeniería Informática y de Sistemas, **UNSAAC** (Semestre 2026-II).

- **Grupo 2 (orden alfabético por apellido paterno):**
  1. Haider Alex Carpio Hermoza (`164563`)
  2. Brayan Vladymir Molocho Condori (`164244`)
  3. Efraín Vitorino Marín (`160337`)
- **Docente:** Msc. Raúl Huillca Huallparimachi

---

## Alcance del estudio final

Integra la revisión dirigida de cuatro antecedentes recientes (2024–2026) con una evaluación experimental completa y reproducible en **Qiskit 2.6.2** que contrasta construcciones aritméticas basadas en la **Transformada Cuántica de Fourier (QFT)** frente a construcciones basadas en **Toffoli/CNOT**:

1. **Plantilla unificada de dos entradas (`AND`, `NAND`, `OR`, `NOR`, `XOR`):** validación de **40 casos** de tablas de verdad y equivalencia exacta de matrices unitarias completas $8\times 8$ ($\|\Delta U\|_{\max} = 2.02\times 10^{-15} < 10^{-10}$), más muestreo coherente de **4096 mediciones** en superposición.
2. **Escalamiento multientrada (`population_count` vs. `and_ladder`):** validación exhaustiva de **552 casos** para $N=2,4,8$ (592 verificaciones ideales totales) y compilación hasta $N=16$, evidenciando ahorro de **35.5 % en qubits** (20 frente a 31) frente a mayor conteo de puertas `CX` (175 frente a 90).
3. **Enrutamiento en topologías físicas restringidas:** transpilación homogénea en `{u, cx}` bajo conectividad completa, cadena lineal 1D y red **IBM Heavy-Hex** ($d=5$), donde para $N=16$ QFT requiere 332 `CX` (profundidad 237) y Toffoli 223 `CX` (profundidad 220).
4. **Fidelidad bajo ruido despolarizante NISQ y QFT aproximada (Coppersmith):** simulación exacta por matrices de densidad y operadores de Kraus ($p_{1\text{q}} = p_{\text{CX}}/10$), junto con truncamiento de rotaciones internas ($d\in\{0,1,2,3\}$) sobre las 256 entradas de $N=8$.
5. **Descomputación de Bennett, frontera de Pareto frente a `MCX` y validación en Grover ($N=4$):** construcción de oráculos booleanos reversibles limpios que restauran todos los auxiliares a $|0\rangle$, alcanzando el **96.13 %** teórico de éxito en búsqueda de Grover frente al **28.93 %** obtenido cuando no se descomputan auxiliares.

---

## Estructura y entregables oficiales

- **Entregables con nomenclatura oficial de Classroom (`entrega_final/`):**
  - `Grupo2_carpio hermoza-molocho condori-vitorino marin_articulo.pdf`: artículo científico final (doble columna, estilo IEEE/INCAING, listo para entrega digital e impresión física).
  - `Grupo2_carpio hermoza-molocho condori-vitorino marin_latex.zip`: paquete autónomo de código fuente LaTeX, bibliografía BibTeX, macros y figuras (listo para Classroom y Overleaf).
  - `Grupo2_carpio hermoza-molocho condori-vitorino marin_github.txt`: dirección web oficial de este repositorio.
  - `Grupo2_carpio hermoza-molocho condori-vitorino marin_diapositiva.pdf`: presentación final de 30 diapositivas.
- **Código, pruebas y simulador interactivo:**
  - [`proyecto/experimento.py`](proyecto/experimento.py): motor completo de construcción, validación, topologías, ruido NISQ, QFT aproximada, oráculos Grover y exportación automática de CSV, JSON, PNG, OpenQASM 3 y macros LaTeX (`resultados.tex`).
  - [`proyecto/demo_exposicion.py`](proyecto/demo_exposicion.py): ejecución guiada **paso a paso** en terminal para defensa en vivo (`--auto` o interactivo por etapas 1 a 5).
  - [`visor_interactivo.html`](visor_interactivo.html): simulador visual interactivo autocontenido (brújula de fases de Fourier, topologías/ruido NISQ y amplificación de Grover).
  - [`tests/test_experimento.py`](tests/test_experimento.py): **20 pruebas automatizadas** con `pytest`.

---

## Instalación y ejecución paso a paso (Windows / Linux / macOS)

No requiere cuenta en IBM Quantum ni credenciales externas.

Ejecuta los comandos desde la raíz del repositorio. Crea el entorno una sola vez con Python 3.12. Si ya tienes `.venv` configurado, empieza por las pruebas.

**Linux y macOS**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt

# Pruebas rápidas de circuitos, ruido y oráculos
.venv/bin/python -m pytest -q -k "not cli_demo and not experiment_exports"

# Pruebas completas, incluida la demo y la exportación de resultados
.venv/bin/python -m pytest -v
.venv/bin/python -m proyecto.demo_exposicion --auto
.venv/bin/python -m proyecto.experimento --output dist/prueba
```

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m proyecto.demo_exposicion --auto
.\.venv\Scripts\python.exe -m proyecto.experimento --output dist/prueba
```

La suite completa debe mostrar **20 pruebas aprobadas**. El experimento comprueba **40 casos de compuertas y 552 de escalamiento**. Revisa `dist/prueba/metricas.json` y `dist/prueba/validacion.csv`. Sin `--output`, el experimento sobrescribe los resultados de `informe/latex/resultados/`. El error unitario máximo puede variar entre entornos y debe quedar por debajo de `1e-10`.

Para la exposición, omite `--auto` para avanzar con Enter o elige un solo paso con `--paso` del 1 al 5. Por ejemplo, en Linux y macOS puedes revisar las fases del semisumador y la búsqueda de Grover por separado.

```bash
.venv/bin/python -m proyecto.demo_exposicion --paso 1 --auto
.venv/bin/python -m proyecto.demo_exposicion --paso 5 --auto
```

Para abrir el **gráfico/simulador interactivo**, basta con abrir [`visor_interactivo.html`](visor_interactivo.html) en cualquier navegador web moderno (funciona 100 % offline, sin servidor ni dependencias externas).

---

## Resumen de métricas principales

### Escalamiento y topología física (`AND` / Conteo de población)

| Entradas $N$ | Qubits (QFT / Toffoli) | CX Ideal (QFT / Toffoli) | CX Heavy-Hex (QFT / Toffoli) | Prof. Heavy-Hex (QFT / Toffoli) |
| :---: | :---: | :---: | :---: | :---: |
| 2 | 3 / 3 | 9 / 6 | 12 / 9 | 23 / 15 |
| 4 | 6 / 7 | 27 / 18 | 43 / 29 | 59 / 37 |
| 8 | 11 / 15 | 73 / 42 | 152 / 84 | 142 / 93 |
| 16 | **20 / 31 (-35.5 %)** | 175 / 90 | 332 / 223 | 237 / 220 |

### Frontera de Pareto en oráculos booleanos limpios ($N=8$) y búsqueda de Grover ($N=4$)

| Arquitectura de oráculo | Qubits ($N=8$) | CX ($N=8$) | Auxiliares al final | Éxito Grover $N=4$ ($R=3$) |
| :--- | :---: | :---: | :---: | :---: |
| `MCX directo` (sin auxiliares de trabajo) | **9** | 224 | N/A | 96.13 % |
| `QFT + Descomputación de Bennett` | **13** | **161** | $\|0\dots 0\rangle$ (100 %) | **96.13 %** |
| `Toffoli + Descomputación de Bennett` | 16 | **85** | $\|0\dots 0\rangle$ (100 %) | **96.13 %** |
| `Escalera Toffoli sin descomputar` | 16 | 43 | Entrelazados (15.45 %) | **28.93 %** *(falla interferencia)* |

---

## Compilación LaTeX e importación en Overleaf

El artículo final se encuentra en [`informe/latex/main.tex`](informe/latex/main.tex) y comparte la base [`informe/latex/referencias.bib`](informe/latex/referencias.bib) (18 referencias verificadas en formato IEEE). Para regenerar los paquetes de entrega final:

```bash
python herramientas/preparar_overleaf.py
```
