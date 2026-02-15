# ROT Proton–Electron Mass Ratio (μ)
**First-principles scaffold from Recursive Observation Theory (ROT)**

This repository contains a **deterministic, first-principles computational scaffold** for deriving the **proton–electron mass ratio**

\[
\mu = \frac{m_p}{m_e}
\]

within the **Recursive Observation Theory (ROT)** framework.

The current implementation corresponds to the **v24 closure**, which achieves:

- **μ ≈ 1835.99**
- **Experimental μ = 1836.15267343**
- **Fractional error ≈ 9 × 10⁻⁵**

This is the **first near-exact μ prediction** produced by the ROT constant-derivation pipeline **without continuous parameter fitting**.

---

# Scientific Context

ROT proposes that:

- Physical constants emerge from **entropy-balanced recursive structure**, not free parameters.  
- Gauge sectors are determined by **mode-count closure**.  
- Mass scales arise from **finite-depth projection of recursive informational density**.  

This script demonstrates the **μ-derivation layer** built on top of:

- ROT **fine-structure constant (α)** closure  
- ROT **SU(3) confinement mode counting**  
- ROT **finite-depth entropy projection**

---

# Core Mechanism Implemented (v24)

## 1. SU(3) Mode-Count Closure

At matching scale \(M_*\):

\[
\kappa = \ln\!\left(\frac{M_*}{\Lambda_{\text{QCD}}}\right) = \ln(N_{\text{modes}})
\]

where

\[
N_{\text{modes}} = (N_c^2 - 1)\,N_c \times 3 \times 2 \times 2 \times N_{\text{complex}}.
\]

Solving this constraint determines:

- **αₛ(M\*)**
- **Λ\_QCD**
- **κ**

---

## 2. Electron Sector Import from ROT-α Closure

Electron mass is obtained from the **ROT fine-structure derivation**:

\[
m_e = \frac{y_e\, v_{\text{eff}}}{\sqrt{2}}
\]

with:

- \(y_e\) scaled by \(\sqrt{\alpha / \alpha_{\text{ref}}}\)  
- \(v_{\text{eff}}\) fixed by ROT vacuum equilibrium  

No parameters are fitted in this script.

---

## 3. Baryon Entropy Partition

Finite-depth projection:

\[
f_\kappa = \frac{\kappa}{1 + \kappa}
\]

Effective baryon/lepton counts:

\[
N_b^{\text{eff}} = N_{b0}\,N_{\text{edges}}(1 + f_\kappa)\left(1 + \frac{f_\kappa^2}{8}\right)
\]

\[
N_\ell^{\text{eff}} = (2N_{\text{complex}})(1 + f_\kappa)
\]

The factor

\[
1 + \frac{f_\kappa^2}{8}
\]

represents **adjoint-weighted non-Abelian coherence**  
(**8 = dim(adj SU(3))**).

This is the **key correction** enabling near-exact μ.

---

## 4. Saturating Hadronization Map

\[
C_{\text{eff}} = C_0 + \gamma_{\text{baryon}}
\frac{\ln(\Lambda_{\text{ref}} / \Lambda_{\text{QCD}})}
{1 + \ln(\Lambda_{\text{ref}} / \Lambda_{\text{QCD}})}
\]

\[
m_p = C_{\text{eff}} \Lambda_{\text{QCD}} (1 + \delta_{mq})
\]

---

# Result

| Quantity | Value |
|----------|-------|
| **Predicted μ** | ~1835.99 |
| **Experimental μ** | 1836.15267343 |
| **Fractional error** | ~9 × 10⁻⁵ |

---

# Repository Contents

rot_mu_first_principles.py # Main deterministic μ derivation script
README.md # Documentation


---

# Requirements

- **Python 3.9+**
- **No external dependencies** (pure standard library)

---

# How to Run

## Windows (PowerShell)

```powershell
cd C:\Users\Buddhika\Desktop\Buddhika\Code\u
python .\rot_mu_first_principles.py --run_demo --backend gpu --alpha_em 7.396565256242e-3

B. Weerasooriya,
"First-Principles Proton–Electron Mass Ratio from Recursive Observation Theory,"
ROT Research Notes (2026).
