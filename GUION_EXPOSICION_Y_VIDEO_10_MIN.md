# Guía Maestra de Exposición en Vivo y Video de 10 Minutos — Grupo 2 (UNSAAC 2026-II)

- **Asignatura:** Computación Cuántica (`IF460AIN`) · Docente: Msc. Raúl Huillca Huallparimachi
- **Presentación oficial (30 láminas en NotebookLM):** `Circuitos Cuánticos Reversibles para Funciones Booleanas (3)`
- **Nombre obligatorio del PDF de diapositivas para Classroom:**
  `Grupo2_carpio hermoza-molocho condori-vitorino marin_diapositiva.pdf`
- **Nombre obligatorio del video para Classroom (10 min objetivo / máx. 12 min):**
  `Grupo2_carpio hermoza-molocho condori-vitorino marin_video.mp4`

---

## Reglas de Oro del Docente (Checklist Antes de Grabar y Exponer)

1. **Traje formal** los 3 integrantes, **mirando a la cámara** y **explicando con sus propias palabras** (no leer las diapositivas salvo apoyar cifras puntuales y las conclusiones oficiales).
2. **Participación individual calificada y orden sorteado en vivo:** El día de la exposición el docente sorteará el orden, así que **los 3 deben dominar los 3 bloques y saber ejecutar el código paso a paso**.
3. **Entrega en Classroom 24 horas antes de la exposición** (los 5 archivos separados con nombre exacto) + **Artículo impreso en físico** el día de la defensa.

---

## Distribución Equitativa del Video de 10 Minutos (3 min 20 s por integrante)

### BLOQUE 1 — Haider Alex Carpio Hermoza (`164563`) · Láminas 1 a 8 (`00:00 – 03:20`)
*Enfoque: Problema físico de irreversibilidad, objetivos y fundamentos matemáticos completos.*

- **Lámina 1 (Portada · `00:00–00:20`):** Saludo formal al docente Msc. Raúl Huillca, presentación del Grupo 2 y del tema central: evaluar lógica booleana reversible contrastando aritmética en el dominio de Fourier (QFT) frente a construcciones clásicas basadas en Toffoli en Qiskit 2.6.2.
- **Lámina 2 (Agenda · `00:20–00:35`):** Panorama rápido de los 8 bloques (desde el problema físico hasta ruido NISQ, oráculos de Grover y código en vivo).
- **Láminas 3 y 4 (Situación Problemática I y II · `00:35–01:25`):**
  - *Idea clave para explicar:* Una compuerta `AND` clásica recibe 2 bits y devuelve 1 bit (`00, 01, 10` dan `0`); pierde información y no tiene inversa. En mecánica cuántica toda evolución cerrada es unitaria ($U^\dagger U = I$), por lo que debemos embeber $f(x)$ en una permutación reversible $|x\rangle|y\rangle \mapsto |x\rangle|y\oplus f(x)\rangle$.
  - *El dilema NISQ:* Usar QFT ahorra qubits espaciales, pero en procesadores reales con conectividad dispersa e imperfecciones puede multiplicar las puertas entrelazantes `CX`, los `SWAP` y dejar residuos en auxiliares que arruinan algoritmos como Grover.
- **Lámina 5 (Objetivos · `01:25–01:45`):** Objetivo general y los 5 ejes medibles (teoría, antecedentes 2024–2026, topologías físicas, ruido Kraus/AQFT y oráculos limpios en Grover).
- **Láminas 6, 7 y 8 (Fundamentos Teóricos I–III · `01:45–02:40`):**
  - *Lám. 6:* Regla de Born, base física $\{U, \mathrm{CX}\}$ y el **truco de 3 pasos de Bennett (1973)**: computar ($U_{\mathrm{comp}}$), copiar salida con `CNOT` sobre $|y\rangle$ y descomputar ($U_{\mathrm{comp}}^\dagger$) para devolver los auxiliares exactamente a $|0\rangle^{\otimes m}$.
  - *Lám. 7:* Suma cuántica de Draper ($F_M^\dagger D_b F_M |t\rangle = |(t+b)\bmod M\rangle$): en vez de propagar acarreos con Toffoli, rotamos fases armónicas; y QFT aproximada de Coppersmith (omitir ángulos menores a $\pi/2^{m-d}$).
  - *Lám. 8:* En hardware abierto NISQ usamos matrices de densidad $\rho$ y canales despolarizantes de Kraus con $p_{1\mathrm{q}} = p_{\mathrm{CX}}/10$, midiendo fidelidad exacta $F(\rho, |\psi_{\mathrm{id}}\rangle)$. Damos pase al segundo integrante para ver el estado del arte y la implementación.

---

### BLOQUE 2 — Brayan Vladymir Molocho Condori (`164244`) · Láminas 9 a 18 (`03:20 – 06:40`)
*Enfoque: Antecedentes, metodología, diseño de circuitos en Qiskit, evolución de fases, escalamiento y Heavy-Hex.*

- **Láminas 9 y 10 (Antecedentes 2024–2026 y Metodología de 5 Etapas · `03:20–03:55`):**
  - Articulación de Kaltehei (2026, plantilla QFT), Escanez-Exposito (2026, modularidad Qiskit), Clarino (2025, fases relativas en pares cómputo/descomputación) y Hajjdiab (2024, Q-Map).
  - Diagrama arquitectónico de 5 etapas reproducibles (`seed = 42`, optimización nivel 3).
- **Láminas 11 y 12 (Semisumador QFT vs. Toffoli y Evolución Paso a Paso · `03:55–04:45`):**
  - *Lám. 11:* Mostrar el código real `half_adder` con registros $q_0=a, q_1=c=0, q_2=b$: Toffoli usa `ccx(0,2,1)` + `cx(2,0)`, mientras QFT aplica `QFTGate(2)`, dos fases controladas `cp(π/2)` y `cp(π)` y `QFTGate(2).inverse()`.
  - *Lám. 12 (explicación paso a paso para $a=1, b=1$):* En orden $|q_2q_1q_0\rangle$, partimos de $|101\rangle$; `QFT_2` abre 4 ondas de amplitud $0.5$ con fases $(0^\circ, +90^\circ, 180^\circ, -90^\circ)$; las fases controladas por $b=1$ rotan a $(0^\circ, 180^\circ, 0^\circ, 180^\circ)$; y `QFT_2†` hace interferencia constructiva exacta en $|110\rangle$, dejando suma `XOR = 0` en $q_0$ y acarreo `AND = 1` en $q_1$.
- **Láminas 13 y 14 (Unificación de 5 Compuertas y Validación $N=2$ · `04:15–04:55`):**
  - Con el mismo semisumador, negaciones de De Morgan ($X$) y un `SWAP(0,1)` obtenemos `AND, NAND, OR, NOR, XOR` siempre en $q_1$.
  - **40/40 casos** al $100\%$, discrepancia matricial unitaria $8\times 8$ de solo $2.02\times 10^{-15}$, Toffoli usa **5 CX** frente a **9 CX** de QFT, y en superposición $H\otimes H$ las 4096 mediciones `(1050, 2011, 1035)` clavan la binomial `(25 %, 50 %, 25 %)`.
- **Láminas 15 y 16 (Escalamiento Multientrada hasta $N=16$ · `04:55–05:30`):**
  - 552 pruebas exhaustivas adicionales ($N=2,4,8 \to$ **592 casos ideales totales**).
  - En $N=16$, el contador QFT ($N+\log_2 N$) usa **20 qubits frente a 31** de la escalera Toffoli (**$-35.5\%$ de ahorro** y además entrega todo el peso de Hamming), pero exige **175 CX frente a 90 CX**.
- **Láminas 17 y 18 (Topologías Físicas y Red IBM Heavy-Hex · `05:55–06:40`):**
  - Al compilar sobre una red realista **IBM Heavy-Hex** ($d=5$, grado máximo 3), en $N=16$ QFT sube a **332 CX** (prof. 237) y Toffoli a **223 CX** (prof. 220). Pero si el chip físico tiene entre **20 y 27 qubits**, la escalera Toffoli de 31 qubits ni siquiera cabe, haciendo obligatorio usar QFT. Pase al tercer integrante.

---

### BLOQUE 3 — Efraín Vitorino Marín (`160337`) · Láminas 19 a 30 + Demo (`06:40 – 10:00`)
*(9 láminas de contenido + 3 láminas rápidas de cierre)*
*Enfoque: Ruido NISQ, QFT aproximada, descomputación de Bennett en Grover, matriz de decisión, demo en vivo y conclusiones.*

- **Láminas 19 y 20 (Ruido Despolarizante NISQ y QFT Aproximada · `06:40–07:20`):**
  - Bajo ruido NISQ típico ($p_{\mathrm{CX}}=1\%$) en $N=4$, Toffoli retiene **0.8635** de fidelidad frente a **0.7988** de QFT por su menor conteo CX.
  - Con QFT aproximada en $N=8$, truncar grado $d=1$ baja de 73 a 69 CX manteniendo **96.19 %** de exactitud mínima, pero $d\ge 2$ colapsa ($59.01\%$ y $0.28\%$).
- **Láminas 21, 22 y 23 (Oráculos Limpios, Frontera de Pareto y Algoritmo de Grover · `07:20–08:15`):**
  - *Lám. 21:* Si un circuito booleano se usa dentro de Grover sin limpiar auxiliares, los productos parciales quedan entrelazados con la entrada y destruyen la interferencia.
  - *Lám. 22 (Frontera de Pareto en $N=8$):* Tres regímenes claros: `MCX directo` sin auxiliares (9 qubits, pero **224 CX**), **`QFT + Bennett`** como punto intermedio óptimo (**13 qubits y 161 CX**, ahorrando $28.1\%$ de CX frente a MCX), y `Toffoli + Bennett` (16 qubits, **85 CX**).
  - *Lám. 23 (Prueba reina en Grover $N=4$, buscando $|1111\rangle$ en $R=3$ iteraciones):* Tanto `QFT + Bennett` como `Toffoli + Bennett` devuelven sus auxiliares a $|000\rangle$ al **100 %** y alcanzan el **96.13 %** teórico exacto; en cambio, la escalera sin descomputar deja los auxiliares entrelazados ($P(|000\rangle)=15.45\%$) y desploma el éxito a solo **28.93 %**.
- **Láminas 24 y 25 (Limitaciones y Matriz de Decisión Arquitectónica · `07:45–08:15`):**
  - Delimitación honesta (ruido homogéneo en CPU vs. $T_1/T_2$ criogénicos y métrica CX NISQ vs. conteo $T$ FTQC) y regla práctica: **chip pequeño / peso de Hamming $\to$ QFT**; **alto ruido CX con qubits sobrantes $\to$ Toffoli + Bennett**; **oráculo limpio equilibrado $\to$ QFT + Bennett**.
- **Lámina 26 + DEMO EN VIVO DEL CÓDIGO PASO A PASO (`08:15–09:15`):**
  1. **En el navegador (`visor_interactivo.html`, doble clic):**
     - **Pestaña 1:** Mueve el deslizador de `Paso 0` a `Paso 3` y di: *"Aquí vemos en tiempo real cómo $\mathrm{QFT}_2$ abre 4 ondas de fase, `CP(π/2)` y `CP(π)` suman la fase, y $\mathrm{QFT}_2^\dagger$ colapsa exactamente en $|110\rangle$."*
     - **Pestaña 3:** Haz clic en **`Escalera Sucia (Sin Descomputar)`** y di: *"Si quitamos la limpieza de Bennett, los auxiliares quedan entrelazados y la probabilidad en Grover cae de **96.13 %** a **28.93 %**."*
  2. **En PowerShell (dentro de `proyectocuantica`):**
     ```powershell
     .\.venv\Scripts\python.exe -m proyecto.demo_exposicion
     ```
     *(Presiona `ENTER` para avanzar del Paso 1 al Paso 5 explicando cada resultado al docente:)*
     - **Paso 1:** *"Ejecutamos ambos semisumadores en Qiskit 2.6.2 y verificamos que sus matrices unitarias son idénticas (error $4.29\times 10^{-16}$)."* → **`ENTER`**
     - **Paso 2:** *"Validamos los 40 casos de las 5 compuertas al 100 % desde la misma plantilla."* → **`ENTER`**
     - **Paso 3:** *"En $N=16$, QFT ahorra 35.5 % de qubits (20 vs. 31), pero en Heavy-Hex sube a 332 CX frente a 223 de Toffoli."* → **`ENTER`**
     - **Paso 4:** *"Con 1 % de error CX, Toffoli retiene 0.8635 de fidelidad frente a 0.7988 de QFT, y AQFT solo resiste grado $d=1$."* → **`ENTER`**
     - **Paso 5:** *"Y aquí comprobamos en vivo que descomputar con Bennett restaura el 100 % de auxiliares a $|000\rangle$ y recupera el 96.13 % teórico."*
     *(Para el video grabado sin pausas puedes usar `--auto` al final del comando).*
- **Láminas 27, 28, 29 y 30 (Conclusiones Oficiales I–II y Referencias IEEE · `09:15–10:00`):**
  - Sintetizar con firmeza las **4 conclusiones oficiales** (equivalencia unitaria $2.02\times 10^{-15}$ en 592 casos; ahorro de $35.5\%$ de qubits vs. CX en Heavy-Hex; fidelidad NISQ $0.7988$ vs. $0.8635$ y límite $d=1$ en AQFT; y frontera de Pareto `13q / 161 CX` restaurando el $96.13\%$ en Grover), mostrar las 18 referencias IEEE verificadas y agradecer al docente.

---

## Comando Ultraligero para Comprimir el Video Final (`< 40 MB`, Nítido 1080p/720p)

Cuando terminen de grabar su video (en OBS, Zoom, Meet o CapCut / OpenCut), ejecuten este comando en PowerShell para dejarlo liviano, sin pérdida visual en diapositivas/código y con el **nombre exacto de Classroom**:

```powershell
ffmpeg -i "TU_VIDEO_GRABADO.mp4" -vf "scale='min(1280,iw)':-2" -c:v libx264 -preset slow -crf 26 -c:a aac -b:a 96k "Grupo2_carpio hermoza-molocho condori-vitorino marin_video.mp4"
```
