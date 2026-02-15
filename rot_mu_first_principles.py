#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
rot_mu_first_principles.py

ROT first-principles scaffold for the proton–electron mass ratio μ = m_p / m_e.


- SU(3) closure at a matching scale M* by fixing κ ≡ ln(M*/Λ_QCD) to a discrete mode count:
      κ_target = ln(N_modes),   N_modes = (N_c^2 - 1) * N_c * 3 * 2 * 2 * N_complex

- Convert κ_target → α_s(M*) by solving (2-loop) Λ_QCD(α_s) and enforcing:
      ln(M*/Λ_QCD(α_s)) = κ_target

- Import the electron sector from your ROT-α pipeline closure:
      y_e, v_eff  (with y_e scaled by sqrt(alpha_em/alpha_ref))
      m_e = y_e * v_eff / sqrt(2)

- Build a baryon/lepton partition factor γ_baryon from discrete counts plus finite-depth projector:
      f_κ = κ/(1+κ)
      Nb_eff = Nb0 * N_edges * (1 + f_κ) * (1 + f_κ^2/8)
      Nl_eff = (2*N_complex) * (1 + f_κ)

  The new ingredient relative to v22 is the **non-Abelian adjoint-weighted** factor:
      nonabelian_edge = 1 + f_κ^2 / 8
  where 8 is dim(adj SU(3)) (gluons), capturing baryon-only self-coupling coherence.

- Map Λ_QCD into m_p via a saturating hadronization amplitude:
      amp = max(0, ln( sqrt(lam_lo*lam_hi) / Λ_QCD ))
      amp_sat = amp / (1 + amp)
      C_eff = C0 + γ_baryon * amp_sat
      m_p = C_eff * Λ_QCD * (1 + mq_corr_frac)

This is a **scaffold**: it is intentionally transparent and “paper-ready,” and is designed to be
upgraded as the deeper κ–η action-level derivations are formalized.

Usage (Windows PowerShell)
--------------------------
cd C:\Users\Buddhika\Desktop\Buddhika\Code\u
python .\rot_mu_first_principles.py --run_demo --backend gpu --alpha_em 7.396565256242e-3

Optional:
  --dump_json out_mu_v24.json      # write all derived scalars
  --quiet                          # print only mu

Notes
-----
- This script uses only CPU math; the --backend flag is accepted for interface compatibility
  with your GPU-based pipeline but does not change execution here.
- Constants and discrete counts are documented inline for referee-readability.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from dataclasses import dataclass, asdict
from typing import Any, Dict, Tuple


# -----------------------------
# Helpers
# -----------------------------

def safe_log(x: float, eps: float = 1e-300) -> float:
    """Numerically safe natural log with a tiny floor."""
    return math.log(max(x, eps))


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def stable_signature(payload: Dict[str, Any], n_hex: int = 16) -> str:
    """
    Deterministic signature for reproducibility notes in papers/logs.
    We hash a canonical JSON of key invariants (sorted keys, stable floats).
    """
    def normalize(obj: Any) -> Any:
        if isinstance(obj, float):
            # Round to a stable number of significant digits to avoid platform drift.
            return float(f"{obj:.16g}")
        if isinstance(obj, dict):
            return {k: normalize(obj[k]) for k in sorted(obj.keys())}
        if isinstance(obj, (list, tuple)):
            return [normalize(v) for v in obj]
        return obj

    canon = json.dumps(normalize(payload), sort_keys=True, separators=(",", ":")).encode("utf-8")
    h = hashlib.sha256(canon).hexdigest()
    return h[:n_hex]


# -----------------------------
# Inputs / configuration
# -----------------------------

@dataclass(frozen=True)
class ROTInputs:
    """
    All constants used in this scaffold.

    IMPORTANT: These are not “fit parameters” inside this script; they define the specific
    v24 closure you validated. If you later derive any of these quantities from a deeper
    κ–η action, this dataclass is the natural place to replace a constant with a derived value.
    """

    # ROT structural constants (carried over from your α pipeline conventions)
    N_complex: int = 4
    gauge_shift: float = 0.75
    delta_anom: float = 1.0

    # Matching scale for QCD closure (GeV)
    Mstar_GeV: float = 100.0

    # Active flavors at M*
    nf0: int = 5

    # Use 2-loop Λ_QCD expression
    use_two_loop: bool = True

    # Hadronization amplitude anchor band (GeV)
    lam_lo: float = 0.05
    lam_hi: float = 1.0

    # Small explicit quark-mass correction fraction
    mq_corr_frac: float = 0.05

    # Baseline baryon coefficient offset in C_eff = C0 + gamma * amp_sat
    C0: float = 6.0

    # SU(3)
    Nc: int = 3

    # “Graph”/combinatorial baryon factors (kept discrete)
    N_edges: int = 3                      # 3-quark pair edges
    Nb0_proton_fixed: int = 54            # 3^3 color assignments × 2 spin

    # Lepton base count for this electron-sector import
    # Nl0 = 2 * N_complex = spin × internal multiplicity
    # (finite-depth adds (1+f_kappa) below)
    # This is documented, not tuned.
    # No separate antiparticle/chirality duplication here (handled by the imported closure).
    alpha_ref: float = 7.396565256242e-3  # reference alpha used to scale y_e import
    y_e_ref: float = 2.998631e-6          # reference y_e from alpha-sector closure
    v_eff_ref_GeV: float = 245.89         # reference effective Higgs VEV from alpha-sector closure


# -----------------------------
# QCD running → Λ_QCD
# -----------------------------

def beta0(nf: int) -> float:
    """1-loop β0 for SU(3) with nf flavors (in the convention used here)."""
    return 11.0 - (2.0 / 3.0) * float(nf)


def beta1(nf: int) -> float:
    """2-loop β1 for SU(3) with nf flavors (in the convention used here)."""
    return 102.0 - (38.0 / 3.0) * float(nf)


def lambda_qcd_from_alpha_s(M: float, alpha_s: float, nf: int, two_loop: bool = True) -> float:
    """
    Λ_QCD from α_s(M) using standard asymptotic scaling.

    This is not “ROT-derived” in this scaffold; it's the standard RG bridge from α_s to Λ.
    In later work, α_s itself is intended to be derived from κ–η multiplet closure (the SU3
    closure implemented below), and potentially Λ may be mapped more directly.
    """
    b0 = beta0(nf)
    lam = M * math.exp(-2.0 * math.pi / (b0 * alpha_s))
    if not two_loop:
        return lam

    b1 = beta1(nf)
    power = -b1 / (b0 * b0)
    factor = (b0 * alpha_s / (4.0 * math.pi)) ** power
    return lam * factor


# -----------------------------
# SU(3) mode closure at M*
# -----------------------------

def su3_mode_count(inp: ROTInputs) -> int:
    """
    Discrete SU(3) mode count used to set κ_target = ln(N_modes).

    This is the same structural counting you used in the validated pipeline:
      (Nc^2 - 1)  adjoint gluons
      * Nc        color factor
      * 3         (e.g., spatial/recursion channel factor used in your closure)
      * 2 * 2     (two discrete doublings used in your SU3 closure bookkeeping)
      * N_complex (ROT internal multiplicity)
    """
    Nc = inp.Nc
    return (Nc * Nc - 1) * Nc * 3 * 2 * 2 * inp.N_complex


def solve_alpha_s_for_kappa(inp: ROTInputs, kappa_target: float) -> Tuple[float, float]:
    """
    Solve α_s such that ln(M*/Λ_QCD(α_s)) == kappa_target using bisection.
    """
    def residual(a: float) -> float:
        lam = lambda_qcd_from_alpha_s(inp.Mstar_GeV, a, inp.nf0, inp.use_two_loop)
        return safe_log(inp.Mstar_GeV / lam) - kappa_target

    lo, hi = 0.03, 0.20
    r_lo, r_hi = residual(lo), residual(hi)

    if r_lo * r_hi > 0:
        lo, hi = 0.02, 0.30
        r_lo, r_hi = residual(lo), residual(hi)
        if r_lo * r_hi > 0:
            raise ValueError("Failed to bracket α_s root for SU3-closure. Adjust bounds.")

    for _ in range(96):
        mid = 0.5 * (lo + hi)
        r_mid = residual(mid)
        if r_lo * r_mid <= 0:
            hi, r_hi = mid, r_mid
        else:
            lo, r_lo = mid, r_mid

    alpha_s = 0.5 * (lo + hi)
    lam = lambda_qcd_from_alpha_s(inp.Mstar_GeV, alpha_s, inp.nf0, inp.use_two_loop)
    return alpha_s, lam


def derive_qcd_closure(inp: ROTInputs) -> Dict[str, float]:
    N_modes = su3_mode_count(inp)
    kappa_target = safe_log(float(N_modes))
    alpha_s, lam_qcd = solve_alpha_s_for_kappa(inp, kappa_target)
    kappa = safe_log(inp.Mstar_GeV / lam_qcd)
    return {
        "alpha_s_Mstar": alpha_s,
        "Lambda_QCD_GeV": lam_qcd,
        "kappa_target": kappa_target,
        "kappa": kappa,
        "N_modes": float(N_modes),
    }


# -----------------------------
# Electron sector import (from ROT-α closure)
# -----------------------------

def import_electron_sector(inp: ROTInputs, alpha_em: float) -> Dict[str, float]:
    """
    Option A: import y_e and v_eff from your α-sector closure.

    y_e scales as sqrt(alpha_em/alpha_ref) to preserve dimensionless mapping.
    """
    y_e = inp.y_e_ref * math.sqrt(alpha_em / inp.alpha_ref)
    v_eff = inp.v_eff_ref_GeV
    m_e = y_e * v_eff / math.sqrt(2.0)
    return {
        "alpha_em": alpha_em,
        "y_e": y_e,
        "v_eff_GeV": v_eff,
        "m_e_GeV": m_e,
    }


# -----------------------------
# Baryon/lepton partition → gamma_baryon
# -----------------------------

def rot_multiplet_depth(inp: ROTInputs) -> float:
    """Finite multiplet depth used across your pipeline."""
    return math.sqrt(max(inp.N_complex + inp.gauge_shift * inp.delta_anom, 1e-12))


def derive_gamma_baryon(inp: ROTInputs, kappa: float) -> Dict[str, float]:
    """
    v24 baryon partition.

    Finite-depth projector:
      f_kappa = κ/(1+κ)

    Effective counts:
      Nb_eff = Nb0 * N_edges * (1 + f_kappa) * (1 + f_kappa^2/8)
      Nl_eff = (2*N_complex) * (1 + f_kappa)

    Here 8 = dim(adj SU(3)), giving the adjoint-weighted non-Abelian self-coupling channel.
    """
    f_kappa = kappa / (1.0 + kappa)

    Nb0 = float(inp.Nb0_proton_fixed)
    N_edges = float(inp.N_edges)
    N_types_eff = 1.0 + f_kappa

    nonabelian_edge = 1.0 + (f_kappa * f_kappa) / 8.0  # dim(adj SU3) = 8

    Nb_eff = Nb0 * N_edges * N_types_eff * nonabelian_edge

    Nl0 = float(2 * inp.N_complex)
    Nl_eff = Nl0 * (1.0 + f_kappa)

    base = safe_log(Nb_eff / Nl_eff)

    # Depth factor (same as your validated scaffold)
    D_mult = rot_multiplet_depth(inp)
    D_depth = math.sqrt(1.0 + kappa)
    X = D_mult * D_depth
    D_eff = 1.0 + math.sqrt(max(0.0, safe_log(1.0 + X)))

    # mild κ correction
    corr = 1.0 + safe_log(kappa) / (1.0 + kappa)

    gamma = base * D_eff * corr

    return {
        "f_kappa": f_kappa,
        "Nb0": Nb0,
        "N_edges": N_edges,
        "N_types_eff": N_types_eff,
        "nonabelian_edge": nonabelian_edge,
        "Nb_eff": Nb_eff,
        "Nl0": Nl0,
        "Nl_eff": Nl_eff,
        "base_ln_Nb_over_Nl": base,
        "D_mult": D_mult,
        "D_depth": D_depth,
        "X": X,
        "D_eff": D_eff,
        "corr": corr,
        "gamma_baryon": gamma,
    }


# -----------------------------
# Hadronization map → m_p
# -----------------------------

def proton_mass_from_lambda(inp: ROTInputs, lam_qcd: float, gamma_baryon: float) -> Dict[str, float]:
    """
    Saturating hadronization map used in this scaffold:
      lam_ref = sqrt(lam_lo*lam_hi)
      amp = max(0, ln(lam_ref / lam_qcd))
      amp_sat = amp/(1+amp)
      C_eff = C0 + gamma_baryon*amp_sat
      m_p = C_eff * lam_qcd * (1 + mq_corr_frac)
    """
    lam_ref = math.sqrt(inp.lam_lo * inp.lam_hi)
    amp = max(0.0, safe_log(lam_ref / lam_qcd))
    amp_sat = amp / (1.0 + amp) if amp > 0 else 0.0

    C_eff = inp.C0 + gamma_baryon * amp_sat
    m_p = C_eff * lam_qcd * (1.0 + inp.mq_corr_frac)

    return {
        "lam_ref_GeV": lam_ref,
        "amp": amp,
        "amp_sat": amp_sat,
        "C_eff": C_eff,
        "m_p_GeV": m_p,
    }


# -----------------------------
# Top-level runner
# -----------------------------

def compute_mu(inp: ROTInputs, alpha_em: float) -> Dict[str, Any]:
    qcd = derive_qcd_closure(inp)
    elec = import_electron_sector(inp, alpha_em)
    gam = derive_gamma_baryon(inp, qcd["kappa"])
    had = proton_mass_from_lambda(inp, qcd["Lambda_QCD_GeV"], gam["gamma_baryon"])

    mu = had["m_p_GeV"] / elec["m_e_GeV"]
    mu_exp = 1836.15267343
    frac_err = (mu - mu_exp) / mu_exp

    # Repro signature: only key invariants (small and stable)
    sig = stable_signature({
        "alpha_em": alpha_em,
        "alpha_s": qcd["alpha_s_Mstar"],
        "Lambda_QCD": qcd["Lambda_QCD_GeV"],
        "kappa": qcd["kappa"],
        "f_kappa": gam["f_kappa"],
        "nonabelian_edge": gam["nonabelian_edge"],
        "mu": mu,
    })

    return {
        "inputs": asdict(inp),
        "qcd": qcd,
        "electron": elec,
        "gamma": gam,
        "hadron": had,
        "mu": mu,
        "mu_exp": mu_exp,
        "fractional_error": frac_err,
        "signature": sig,
    }


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="ROT first-principles scaffold for μ = m_p/m_e (v24 closure)."
    )
    p.add_argument("--alpha_em", type=float, required=True, help="Electromagnetic alpha input (ROT α).")
    p.add_argument("--backend", default="gpu", help="Accepted for compatibility; this script is CPU math.")
    p.add_argument("--run_demo", action="store_true", help="Print a formatted demo report.")
    p.add_argument("--quiet", action="store_true", help="Print only mu.")
    p.add_argument("--dump_json", type=str, default="", help="Write full output JSON to this path.")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    inp = ROTInputs()
    out = compute_mu(inp, args.alpha_em)

    if args.dump_json:
        with open(args.dump_json, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2, sort_keys=True)

    if args.quiet and not args.run_demo:
        print(f"{out['mu']:.12f}")
        return 0

    if args.run_demo:
        q = out["qcd"]
        e = out["electron"]
        g = out["gamma"]
        h = out["hadron"]

        print("ROT μ derivation demo (v24 GitHub polish)")
        print("------------------------------------------------")
        print(f"alpha_s(M*)      : {q['alpha_s_Mstar']:.6f}")
        print(f"Lambda_QCD (GeV) : {q['Lambda_QCD_GeV']:.6f}")
        print(f"kappa            : {q['kappa']:.6f}")
        print()
        print(f"m_e (GeV)        : {e['m_e_GeV']:.6e}")
        print(f"gamma_baryon     : {g['gamma_baryon']:.6f}")
        print(f"  f_kappa        : {g['f_kappa']:.6f}")
        print(f"  Nb_eff         : {g['Nb_eff']:.6f}")
        print(f"  Nl_eff         : {g['Nl_eff']:.6f}")
        print(f"  nonabelian_edge: {g['nonabelian_edge']:.6f} = 1 + f_kappa^2/8")
        print(f"  base ln(Nb/Nl) : {g['base_ln_Nb_over_Nl']:.6f}")
        print(f"  D_eff          : {g['D_eff']:.6f}")
        print(f"C_eff            : {h['C_eff']:.6f}")
        print(f"m_p (GeV)        : {h['m_p_GeV']:.6f}")
        print("------------------------------------------------")
        print(f"mu               : {out['mu']:.8f}")
        print(f"mu_exp           : {out['mu_exp']:.8f}")
        print(f"fractional error : {out['fractional_error']:.6e}")
        print(f"signature        : {out['signature']}")
    else:
        print(out["mu"])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
