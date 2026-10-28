---
name: decompile-symplectic
description: Decompile discrete time-stepping loops to classify geometric/symplectic integrators and compute conserved Baker-Campbell-Hausdorff (BCH) Shadow Hamiltonians.
argument-hint: "<file_or_scheme>"
disable-model-invocation: true
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /theoryextractor:decompile-symplectic

Analyzes discrete numerical update loops in orbital mechanics, celestial dynamics, molecular dynamics, and plasma physics to detect symplectic, area-preserving structure, and compute continuous Shadow Hamiltonians $\widetilde{H}$.

## Usage

Point to an integration function or loop:

```text
/theoryextractor:decompile-symplectic Inspect step_leapfrog in solver.py and compute its conserved shadow Hamiltonian.
```

Or execute via CLI:

```bash
python3 "<plugin-root>/scripts/symplectic_decompiler.py" /path/to/solver.py
```

## How It Works

1. **Operator Splitting Detection**:
   Decomposes the time-stepping map into operator exponentials for kinetic drift $A = \mathcal{L}_T = \mathbf{v} \cdot \nabla_{\mathbf{q}}$ and potential kick $B = \mathcal{L}_V = \mathbf{a} \cdot \nabla_{\mathbf{v}}$.
   - **Drift-Kick-Drift (DKD Leapfrog)**:
     $$\Psi_{\tau}^{\text{DKD}} = e^{\frac{\tau}{2} A} e^{\tau B} e^{\frac{\tau}{2} A}$$
   - **Kick-Drift-Kick (KDK Leapfrog)**:
     $$\Psi_{\tau}^{\text{KDK}} = e^{\frac{\tau}{2} B} e^{\tau A} e^{\frac{\tau}{2} B}$$
   - **Yoshida 4th-Order Splitting**:
     $$\Psi_{\tau}^{\text{Yoshida}} = \Psi_{w_1 \tau} \circ \Psi_{w_0 \tau} \circ \Psi_{w_1 \tau}$$

2. **Baker-Campbell-Hausdorff (BCH) Expansion**:
   Computes the exact generator $\widetilde{H}$ satisfying:
   $$e^{\tau \mathcal{L}_{\widetilde{H}}} = e^{\frac{\tau}{2} A} e^{\tau B} e^{\frac{\tau}{2} A}$$
   Using Poisson bracket commutators:
   $$\widetilde{H} = H_0 + \tau^2 \left( \frac{1}{24}\{V, \{V, T\}\} - \frac{1}{12}\{T, \{T, V\}\} \right) + O(\tau^4)$$

3. **Geometric & Symplectic Invariants**:
   - Area preservation: $\det(J) \equiv 1$ (Liouville theorem obeyed).
   - Energy error boundedness: $|\widetilde{H}(t) - \widetilde{H}(0)| = 0$, guaranteeing zero secular energy drift over astronomical timescales.
