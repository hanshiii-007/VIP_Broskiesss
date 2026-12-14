# Q-Net Guardian

**Interactive BB84 Quantum Key Distribution and Self-Healing Network Simulator**

**Track 3 — Quantum Cryptography | Hackathon project**

Q-Net Guardian is a hands-on educational simulator that turns quantum measurement disturbance into potential eavesdropping warnings and security-aware network routing decisions. It combines Qiskit quantum circuits with an interactive Streamlit dashboard and a simulated healthcare communication network.

## Problem statement

> Eavesdropping in classical networks goes undetected without complex monitoring, whereas quantum mechanics enforces physical security. Design an interactive simulation of the BB84 Quantum Key Distribution (QKD) protocol.

Classical information can potentially be copied without disturbing the original signal. In contrast, measuring an unknown quantum state in an incompatible basis can disturb it. BB84 exploits this property to estimate disturbances during key distribution. Our project demonstrates this principle and extends it with automatic network rerouting. It is a teaching simulation, not a replacement for classical encryption or a production QKD system.

## Features

| Dashboard tab | Interactive functionality |
| --- | --- |
| **BB84** | Build a custom sequence of 4–12 photons, let Bob measure using independent random bases, sift results, enable Eve Mode, and view QBER-based warnings. Explore single-photon animation, state collapse, phase, playback controls, quizzes and larger QBER experiments. |
| **Detection** | Review QBER, error counts and security observations from actual saved BB84 experiments; select previous runs without generating new data. |
| **Network** | Measure four simulated links, reject links that violate the demonstration policy, reroute to an eligible alternative or block transmission if none exists. |
| **Analytics** | Plot measured BB84 QBER by experiment or interception intensity, inspect retained/discarded counts, review experiment records and export CSV. |

The dashboard uses a minimal dark theme (`#101318`) and displays one main feature at a time.

## Getting started

### Requirements

- Python 3 with compatible Qiskit and Qiskit Aer packages. Python 3.11 or 3.12 is a reasonable starting point for a new environment.
- Git (optional, for cloning the repository).
- A web browser. No quantum hardware or API keys are needed.

Clone or download this repository using GitHub's **Code → Download ZIP** option. Extract it, then open the folder containing `dashboard.py` and `requirements-qnet.txt` in VS Code.

### Windows (PowerShell)

Run these commands from that folder:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements-qnet.txt
.\venv\Scripts\python.exe -m streamlit run dashboard.py
```

If your existing virtual environment already contains the required packages, simply run the last command.

### macOS / Linux

```bash
python3 -m venv venv
./venv/bin/python -m pip install -r requirements-qnet.txt
./venv/bin/python -m streamlit run dashboard.py
```

Open **http://localhost:8501** in your browser. Keep the terminal running while using the application. Press `Ctrl+C` to stop it.

If the repository contains a nested project folder, enter that folder before running these commands. Use the current integrated dashboard rather than any older root-level dashboard.

## How BB84 works

The healthcare scenario renames the traditional BB84 participants:

- **Alice — Hospital:** prepares and transmits quantum states.
- **Bob — Secure Server:** independently chooses measurement bases.
- **Eve — Interceptor:** optionally performs an intercept-and-resend attack.

### Polarization encoding

| Basis | Bit | Orientation | Quantum state |
| --- | --- | --- | --- |
| Rectilinear (+), Z | 0 | Horizontal (−), 0° | `\|0⟩` |
| Rectilinear (+), Z | 1 | Vertical (\|), 90° | `\|1⟩` |
| Diagonal (×), X | 0 | Forward slash (/), 45° | `\|+⟩` |
| Diagonal (×), X | 1 | Backslash (\\), 135° | `\|−⟩` |

The Pauli-X gate encodes bit 1 and the Hadamard gate prepares the X-basis states:

$$|+\rangle=\frac{|0\rangle+|1\rangle}{\sqrt{2}},\qquad |-\rangle=\frac{|0\rangle-|1\rangle}{\sqrt{2}}.$$

The minus sign represents relative phase, not negative probability. Bob applies a basis transformation before measurement when using the X basis. With an incompatible measurement basis, the two outcomes are equally probable.

### Build a message

1. Choose the number of photons and select each orientation as Alice.
2. Optionally enable Eve Mode before sending.
3. Click **Send photons to Bob**. Alice's orientations are hidden in the receiver view.
4. Click **Let Bob measure randomly**, or choose manual measurement bases in the optional learning controls.
5. Click **Compare bases & calculate QBER**. Matching-basis positions are retained; incompatible positions are discarded.
6. Inspect the sifted sequences, observed errors and security warning. Resend the same sequence for a fresh experiment.

For example, Alice sends `||--` and Bob measures in bases `× + × +`. With Eve off and no noise, positions 2 and 4 are retained, yielding `| −` (binary `10`). The incompatible-basis outcomes are random. Sifting compares bases, not bit values; matching-basis errors must not be silently removed.

### Eve Mode and state collapse

Eve chooses a measurement basis without knowing Alice's original basis. When her basis is incompatible, measurement projects the state onto one of her basis states. The resent state can introduce errors in Bob's measurements. The single-photon view illustrates the preparation, interception, retransmission and final measurement using polarization animation and playback controls. These animations are schematic replays of simulated states, not physical photon trajectories.

## QBER and detection

The Quantum Bit Error Rate is calculated from tested sifted bits:

$$\mathrm{QBER}=\frac{\text{incorrect tested bits}}{\text{total tested sifted bits}}\times100\%.$$

For independently random bases and zero noise, an intercept-and-resend attacker introduces an error with probability 1/4 per fully intercepted sifted bit. The expected QBER is therefore one-quarter of the interception percentage.

| Interception | Expected QBER (zero noise) |
| ---: | ---: |
| 0% | 0% |
| 25% | 6.25% |
| 50% | 12.5% |
| 75% | 18.75% |
| 100% | 25% |

These are theoretical expectations, not fabricated experimental data. Actual Qiskit measurements fluctuate. With interception probability $a$ and independent post-measurement bit-flip probability $n$, the model predicts $100[n+(1-2n)a/4]$ percent QBER.

The demonstration policy uses an **11% QBER threshold** and a minimum of **100 tested bits**. A network link is rejected if QBER is at least 11%, is unavailable or invalid, or the measurement sample is insufficient. Short messages show educational observations rather than a reliable security verdict. No tested bits means QBER is unavailable, not zero.

**Zero QBER does not establish that Eve is absent.** For two tested bits under full random interception, there is a 56.25% chance of observing no errors. Noise can also cause QBER to rise. Use the larger **Eve OFF / ON comparison** (2,000 random photons per mode) to demonstrate the expected difference more reliably.

Short message experiments disclose all retained bits for teaching. Random batch experiments disclose a randomly chosen half of the sifted bits for QBER estimation. Neither produces a guaranteed secret key.

## Architecture and data flow

```mermaid
flowchart TD
    A[Streamlit BB84 controls] --> B[Qiskit Aer quantum circuits]
    B --> C[Basis sifting and QBER estimation]
    C --> D[Shared BB84 experiment history]
    D --> E[Detection: security observations]
    D --> F[Analytics: measured plots and CSV]
    G[Network attack and noise controls] --> H[Independent BB84 link simulations]
    H --> I[Security policy and link filtering]
    I --> J[NetworkX shortest eligible path]
    J --> K[Route visualization or transmission blocked]
```

Completed BB84 experiments save their run number, source, configured interception/noise, transmitted and sifted counts, tested bits, errors and measured QBER. Detection and Analytics use the same history. Single-photon demos are recorded without estimating QBER. Analytics has no pre-generated benchmark points. History is session-local; export CSV before refreshing or restarting. Network link experiments remain separate from the shared BB84 history.

### Self-healing network

```mermaid
flowchart LR
    A[Hospital] ---|10 km| R1[Relay 1]
    R1 ---|10 km| B[Secure Server]
    A ---|15 km| R2[Relay 2]
    R2 ---|15 km| B
```

Each link is measured using 2,000 simulated qubits. NetworkX filters rejected links and applies distance-weighted shortest-path routing on eligible links. The distances are illustrative weights, not an optical loss model.

| Scenario | Expected routing outcome |
| --- | --- |
| No attack, no noise | Hospital → Relay 1 → Secure Server (20 km) |
| Primary link fully intercepted, backup undisturbed | Reroute through Relay 2 (30 km), if the primary is rejected |
| Both routes rejected | Block transmission (fail closed) |

The network diagram uses green for the selected route, red for rejected links and grey for standby links. Link labels show measured QBER rather than the configured attack percentage.

## Project structure

```text
Q-Net-Guardian/
├── .streamlit/config.toml   # Dashboard theme
├── dashboard.py             # Four dashboard tabs
├── bb84.py                  # Quantum circuits and batch simulation
├── sequence_lab.py          # Manual polarization sequences and sifting
├── sequence_ui.py           # Interactive message experiment
├── photon_visual.py         # Quantum measurement data for animation
├── photon_view.html         # Photon animation and playback
├── experiment_history.py    # Shared BB84 experiment data
├── experiment_ui.py         # QBER metrics and warnings
├── security.py              # QBER calculation and policy
├── integration.py           # Per-link BB84 simulation
├── network.py               # Network topology
├── routing.py               # Eligible shortest-path selection
├── test_history.py          # History and policy tests
├── test_sequence.py         # Polarization and sifting tests
├── test_integration.py      # Routing integration tests
├── requirements-qnet.txt    # Python dependencies
├── TRACK3-INSTALL.txt       # Installation and demo notes
└── README.md
```

Other legacy or team development files may also be present in the repository.

## Results and validation

- A recorded earlier network experiment at 50% interception yielded 10.86% QBER versus the theoretical expectation of 12.5%, illustrating finite-sample variation.
- The routing fixtures verify the 20 km primary path, 30 km fallback, rejection of insufficient samples and fail-closed behaviour.
- The latest shared-data package was checked with 29 automated tests: **26 passed and 3 Qiskit-dependent tests skipped** because Qiskit was unavailable in the verification environment. Fixture tests validate logic, not physical security. Full Streamlit and Qiskit execution should be verified locally.

Run the tests in the installed environment:

```powershell
.\venv\Scripts\python.exe -m unittest test_history test_sequence test_integration -v
```

On macOS/Linux, replace `.\venv\Scripts\python.exe` with `./venv/bin/python`.

## Suggested hackathon demonstration (4.5 minutes)

| Speaker | Time | Demonstration |
| --- | --- | --- |
| Member 1 | 90 seconds | Introduce BB84; choose photon orientations, send, let Bob measure randomly and demonstrate sifting. |
| Member 2 | 90 seconds | Enable Eve, show state collapse, compare larger QBER experiments and open Detection. |
| Member 3 | 90 seconds | Demonstrate network rerouting, show the saved BB84 measurements in Analytics and conclude. |

Run a larger comparison before presenting so real measured data is available even if a short message has zero errors or the live batch takes time.

## Alignment with the evaluation rubric

| Criterion | Weight | Project evidence |
| --- | ---: | --- |
| Quantum Technical Accuracy | 25 | Qiskit measurement, basis transformations, statevectors, phase, QBER and explicit noise model |
| Visual Clarity & Storytelling | 25 | Polarization animation, consistent colours, state-collapse replay and clear routing graph |
| Interactivity & Hands-on Learning | 25 | Manual photon sequence, random/manual Bob bases, Eve toggle, playback, attack/noise controls and quizzes |
| Pedagogical Impact & Accessibility | 15 | Stepwise experiments, explanations, healthcare scenario and optional advanced detail |
| Technical Execution & Polish | 10 | Modular code, session-local shared data, CSV export and automated tests |

These are rubric weights and implementation evidence, not awarded scores.

## Limitations and future scope

This application is a classical simulation of quantum circuits, not physical quantum communication. QBER cannot uniquely distinguish interception from noise. The threshold and minimum sample rule are illustrative rather than a rigorous finite-key security proof. The network assumes trusted relays. The project does not implement authenticated classical communication, error correction, privacy amplification or actual encrypted patient-data transmission. Reusing a manually selected sequence is for education only.

Future work could include complete simulated key post-processing, rigorous finite-key statistics, optical channel/loss modelling, larger networks and physical quantum hardware integration.

## Technology stack

Python · Qiskit · Qiskit Aer · Streamlit · NetworkX · Plotly · pandas

## Supporting assets

- Source code and automated tests in this repository.
- Interactive Streamlit dashboard (launch locally using the instructions above).
- Installation and walkthrough notes in `TRACK3-INSTALL.txt`.
- Experimental CSV export within Analytics.

Developed by a three-member team for Track 3: Quantum Cryptography.
