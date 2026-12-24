"use client";

import React from "react";
import type { StrategyDiagramId } from "@/types/strategies";

interface StrategyDiagramProps {
  id: StrategyDiagramId;
}

export function StrategyDiagram({ id }: StrategyDiagramProps) {
  switch (id) {
    case "chem_energy_cycle":
      return (
        <figure data-diagram-id={id} className="my-3 rounded-lg border border-[var(--line)] bg-[#fcfbf8] p-3">
          <svg viewBox="0 0 460 190" className="mx-auto w-full max-w-[460px]" role="img" aria-label="Born-Haber and Hess Energy Cycle">
            <defs>
              <marker id="arrChem" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
                <polygon points="0 0, 7 3.5, 0 7" fill="#16130d" />
              </marker>
              <marker id="arrRed" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
                <polygon points="0 0, 7 3.5, 0 7" fill="#8c1d2f" />
              </marker>
            </defs>
            {/* Top energy level: gaseous ions */}
            <rect x="275" y="16" width="160" height="30" rx="5" fill="#f4f1ea" stroke="#16130d" strokeWidth="1.2" />
            <text x="355" y="35" textAnchor="middle" fontSize="11.5" fontFamily="monospace" fill="#16130d" fontWeight="600">
              M⁺(g) + X⁻(g)
            </text>

            {/* Middle-left: standard state elements */}
            <rect x="20" y="78" width="145" height="30" rx="5" fill="#f4f1ea" stroke="#16130d" strokeWidth="1.2" />
            <text x="92" y="97" textAnchor="middle" fontSize="11.5" fontFamily="monospace" fill="#16130d" fontWeight="600">
              M(s) + ½X₂(g)
            </text>

            {/* Bottom: ionic solid */}
            <rect x="275" y="142" width="160" height="30" rx="5" fill="#fdf2f4" stroke="#8c1d2f" strokeWidth="1.4" />
            <text x="355" y="161" textAnchor="middle" fontSize="11.5" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">
              MX(s)
            </text>

            {/* Arrow: Elements -> Gaseous ions (Endo: ΔHat + IE + EA) */}
            <path d="M 165 86 L 270 36" fill="none" stroke="#16130d" strokeWidth="1.5" markerEnd="url(#arrChem)" />
            <text x="195" y="48" fontSize="10" fontFamily="monospace" fill="#16130d">
              Σ(ΔH_at + IE + EA)
            </text>

            {/* Arrow: Elements -> MX(s) (ΔHf) */}
            <path d="M 165 100 L 270 152" fill="none" stroke="#16130d" strokeWidth="1.5" markerEnd="url(#arrChem)" />
            <text x="172" y="145" fontSize="10.5" fontFamily="monospace" fill="#16130d" fontWeight="600">
              ΔH_f°(MX)
            </text>

            {/* Arrow: Gaseous ions -> MX(s) (Lattice Energy) */}
            <path d="M 355 46 L 355 137" fill="none" stroke="#8c1d2f" strokeWidth="2" markerEnd="url(#arrRed)" />
            <text x="364" y="95" fontSize="10.5" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">
              LE (exothermic)
            </text>
            <text x="364" y="109" fontSize="9.5" fontFamily="monospace" fill="#5e574d">
              |LE| ∝ |q⁺q⁻|/(r⁺+r⁻)
            </text>
          </svg>
          <figcaption className="mt-1 text-center font-mono text-[10px] text-[var(--ink-3)]">
            Hess&apos;s Law clockwise = anticlockwise: ΔH_f° = ΔH_at(M) + ΔH_at(X) + IE + EA + LE (all state symbols required).
          </figcaption>
        </figure>
      );

    case "chem_boltzmann_curve":
      return (
        <figure data-diagram-id={id} className="my-3 rounded-lg border border-[var(--line)] bg-[#fcfbf8] p-3">
          <svg viewBox="0 0 460 190" className="mx-auto w-full max-w-[460px]" role="img" aria-label="Maxwell-Boltzmann Distribution Curve">
            {/* Axes */}
            <line x1="48" y1="158" x2="430" y2="158" stroke="#16130d" strokeWidth="1.4" />
            <line x1="48" y1="158" x2="48" y2="18" stroke="#16130d" strokeWidth="1.4" />
            <text x="239" y="178" textAnchor="middle" fontSize="10.5" fontFamily="monospace" fill="#16130d">
              Kinetic Energy, E
            </text>
            <text x="16" y="92" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#16130d" transform="rotate(-90 16 92)">
              No. of molecules
            </text>

            {/* T1 curve (lower temp, taller peak) */}
            <path
              d="M 48 158 C 72 156, 95 28, 132 32 C 175 36, 215 112, 280 142 C 330 153, 380 156, 425 157"
              fill="none"
              stroke="#1F7A9E"
              strokeWidth="2"
            />
            <text x="136" y="25" fontSize="10.5" fontFamily="monospace" fill="#1F7A9E" fontWeight="700">
              T₁ (lower)
            </text>

            {/* T2 curve (higher temp, flatter & shifted right) */}
            <path
              d="M 48 158 C 78 157, 125 66, 178 68 C 232 70, 275 118, 335 140 C 372 151, 400 155, 425 156"
              fill="none"
              stroke="#8c1d2f"
              strokeWidth="2"
            />
            <text x="210" y="64" fontSize="10.5" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">
              T₂ &gt; T₁
            </text>

            {/* Shaded area >= Ea (cat) */}
            <path
              d="M 272 158 L 272 118 C 295 128, 320 137, 335 140 C 372 151, 400 155, 425 156 L 425 158 Z"
              fill="#8c1d2f"
              fillOpacity="0.16"
            />

            {/* Ea lines */}
            <line x1="272" y1="30" x2="272" y2="158" stroke="#5C8534" strokeWidth="1.5" strokeDasharray="4 3" />
            <text x="266" y="42" textAnchor="end" fontSize="10" fontFamily="monospace" fill="#5C8534" fontWeight="700">
              E_a(cat)
            </text>
            <line x1="322" y1="30" x2="322" y2="158" stroke="#16130d" strokeWidth="1.5" strokeDasharray="4 3" />
            <text x="328" y="42" fontSize="10" fontFamily="monospace" fill="#16130d" fontWeight="700">
              E_a(uncat)
            </text>
          </svg>
          <figcaption className="mt-1 text-center font-mono text-[10px] text-[var(--ink-3)]">
            Both curves pass through (0, 0), have equal total area, and approach the E-axis asymptotically.
          </figcaption>
        </figure>
      );

    case "chem_titration_buffer":
      return (
        <figure data-diagram-id={id} className="my-3 rounded-lg border border-[var(--line)] bg-[#fcfbf8] p-3">
          <svg viewBox="0 0 460 195" className="mx-auto w-full max-w-[460px]" role="img" aria-label="Weak Acid Strong Base Titration Curve">
            <line x1="48" y1="162" x2="430" y2="162" stroke="#16130d" strokeWidth="1.4" />
            <line x1="48" y1="162" x2="48" y2="16" stroke="#16130d" strokeWidth="1.4" />
            {/* pH ticks */}
            <line x1="44" y1="90" x2="430" y2="90" stroke="#e4dfd4" strokeDasharray="3 3" />
            <text x="40" y="93" textAnchor="end" fontSize="9.5" fontFamily="monospace" fill="#5e574d">7</text>
            <text x="40" y="24" textAnchor="end" fontSize="9.5" fontFamily="monospace" fill="#5e574d">14</text>
            <text x="40" y="164" textAnchor="end" fontSize="9.5" fontFamily="monospace" fill="#5e574d">0</text>
            <text x="239" y="182" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#16130d">
              Volume of NaOH(aq) added / cm³
            </text>

            {/* Buffer shaded zone */}
            <rect x="85" y="102" width="120" height="32" rx="4" fill="#1F7A9E" fillOpacity="0.12" stroke="#1F7A9E" strokeDasharray="3 2" />
            <text x="145" y="150" textAnchor="middle" fontSize="9.5" fontFamily="monospace" fill="#1F7A9E" fontWeight="600">
              Buffer zone (pH = pK_a ± 1)
            </text>

            {/* Weak acid + strong base S-curve */}
            <path
              d="M 48 134 C 72 122, 115 118, 155 114 C 195 110, 232 104, 244 82 C 250 66, 252 46, 260 36 C 280 28, 350 25, 422 24"
              fill="none"
              stroke="#8c1d2f"
              strokeWidth="2.2"
            />

            {/* Half-equivalence point */}
            <circle cx="148" cy="115" r="3.8" fill="#1F7A9E" />
            <line x1="148" y1="115" x2="148" y2="162" stroke="#1F7A9E" strokeDasharray="3 2" />
            <text x="148" y="106" textAnchor="middle" fontSize="9.5" fontFamily="monospace" fill="#1F7A9E" fontWeight="700">
              ½V_eq: pH = pK_a
            </text>

            {/* Equivalence point (pH > 7) */}
            <circle cx="248" cy="70" r="4" fill="#8c1d2f" />
            <line x1="248" y1="70" x2="248" y2="162" stroke="#8c1d2f" strokeDasharray="3 2" />
            <text x="260" y="73" fontSize="9.5" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">
              Equiv. pt (pH &gt; 7, A⁻ hydrolysis)
            </text>
          </svg>
          <figcaption className="mt-1 text-center font-mono text-[10px] text-[var(--ink-3)]">
            4 mandatory anchor points: initial pH, Max Buffer Capacity (½V_eq, pH = pK_a), Equivalence pH &gt; 7, and excess strong-base asymptote.
          </figcaption>
        </figure>
      );

    case "chem_sn1_sn2_profile":
      return (
        <figure data-diagram-id={id} className="my-3 rounded-lg border border-[var(--line)] bg-[#fcfbf8] p-3">
          <svg viewBox="0 0 460 185" className="mx-auto w-full max-w-[460px]" role="img" aria-label="SN1 two-step vs SN2 one-step energy profile">
            <line x1="42" y1="156" x2="432" y2="156" stroke="#16130d" strokeWidth="1.3" />
            <line x1="42" y1="156" x2="42" y2="18" stroke="#16130d" strokeWidth="1.3" />
            <text x="237" y="174" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#16130d">
              Reaction Coordinate
            </text>
            {/* SN1 two-step curve */}
            <path
              d="M 55 112 C 110 112, 130 28, 175 28 C 215 28, 225 90, 255 90 C 285 90, 300 54, 330 54 C 360 54, 380 132, 420 132"
              fill="none"
              stroke="#8c1d2f"
              strokeWidth="2.2"
            />
            <text x="175" y="20" textAnchor="middle" fontSize="9.5" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">
              TS₁ (slow C–X break)
            </text>
            <circle cx="255" cy="90" r="3.5" fill="#8c1d2f" />
            <text x="255" y="106" textAnchor="middle" fontSize="9.5" fontFamily="monospace" fill="#8c1d2f" fontWeight="600">
              Trigonal planar R⁺
            </text>
            <text x="330" y="45" textAnchor="middle" fontSize="9.5" fontFamily="monospace" fill="#8c1d2f">
              TS₂ (fast Nu⁻)
            </text>
            {/* SN2 single-step dashed */}
            <path
              d="M 55 112 C 150 112, 200 44, 240 44 C 280 44, 330 132, 420 132"
              fill="none"
              stroke="#1F7A9E"
              strokeWidth="1.8"
              strokeDasharray="5 3"
            />
            <text x="240" y="36" textAnchor="middle" fontSize="9.5" fontFamily="monospace" fill="#1F7A9E" fontWeight="700">
              SN2 single TS (pentavalent)
            </text>
          </svg>
          <figcaption className="mt-1 text-center font-mono text-[10px] text-[var(--ink-3)]">
            SN1 (3° RX): rate = k[RX], planar carbocation → racemic mixture. SN2 (1° RX): rate = k[RX][Nu⁻], backside attack → Walden inversion.
          </figcaption>
        </figure>
      );

    case "chem_d_orbital_splitting":
      return (
        <figure data-diagram-id={id} className="my-3 rounded-lg border border-[var(--line)] bg-[#fcfbf8] p-3">
          <svg viewBox="0 0 460 175" className="mx-auto w-full max-w-[460px]" role="img" aria-label="Octahedral d-orbital splitting">
            {/* Degenerate 5 d orbitals */}
            <text x="85" y="34" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#5e574d">Free gaseous ion</text>
            {[35, 55, 75, 95, 115].map((x) => (
              <line key={x} x1={x} y1="90" x2={x + 14} y2="90" stroke="#16130d" strokeWidth="2.2" />
            ))}
            <text x="85" y="110" textAnchor="middle" fontSize="9.5" fontFamily="monospace" fill="#16130d">5 degenerate 3d</text>

            {/* Splitting dashed lines */}
            <line x1="138" y1="90" x2="225" y2="50" stroke="#a69e92" strokeDasharray="3 3" />
            <line x1="138" y1="90" x2="225" y2="122" stroke="#a69e92" strokeDasharray="3 3" />

            {/* Upper eg (dx2-y2, dz2) */}
            <line x1="235" y1="50" x2="275" y2="50" stroke="#8c1d2f" strokeWidth="2.4" />
            <line x1="290" y1="50" x2="330" y2="50" stroke="#8c1d2f" strokeWidth="2.4" />
            <text x="342" y="54" fontSize="10" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">higher-E (d_x²-y², d_z²)</text>

            {/* Lower t2g (dxy, dxz, dyz) */}
            <line x1="225" y1="122" x2="258" y2="122" stroke="#1F7A9E" strokeWidth="2.4" />
            <line x1="270" y1="122" x2="303" y2="122" stroke="#1F7A9E" strokeWidth="2.4" />
            <line x1="315" y1="122" x2="348" y2="122" stroke="#1F7A9E" strokeWidth="2.4" />
            <text x="358" y="126" fontSize="10" fontFamily="monospace" fill="#1F7A9E" fontWeight="700">lower-E (d_xy, d_xz, d_yz)</text>

            {/* Energy gap ΔE */}
            <line x1="210" y1="54" x2="210" y2="118" stroke="#16130d" strokeWidth="1.4" />
            <text x="202" y="90" textAnchor="end" fontSize="10.5" fontFamily="monospace" fill="#16130d" fontWeight="700">ΔE = hc/λ</text>
          </svg>
          <figcaption className="mt-1 text-center font-mono text-[10px] text-[var(--ink-3)]">
            Partially filled 3d orbitals split in ligand field; d–d transition absorbs visible λ, transmitting the complementary colour.
          </figcaption>
        </figure>
      );

    case "chem_electrochem_cell":
      return (
        <figure data-diagram-id={id} className="my-3 rounded-lg border border-[var(--line)] bg-[#fcfbf8] p-3">
          <svg viewBox="0 0 460 180" className="mx-auto w-full max-w-[460px]" role="img" aria-label="Galvanic cell schematic">
            {/* Left beaker (Anode) */}
            <rect x="42" y="72" width="120" height="84" rx="4" fill="#eef6f9" stroke="#16130d" strokeWidth="1.3" />
            <rect x="76" y="48" width="14" height="88" fill="#5e574d" />
            <text x="102" y="146" textAnchor="middle" fontSize="9.5" fontFamily="monospace" fill="#1F7A9E">1.0 mol dm⁻³ Mⁿ⁺</text>
            <text x="102" y="170" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#16130d" fontWeight="700">Anode (−): Oxidation</text>

            {/* Right beaker (Cathode) */}
            <rect x="298" y="72" width="120" height="84" rx="4" fill="#fdf2f4" stroke="#16130d" strokeWidth="1.3" />
            <rect x="370" y="48" width="14" height="88" fill="#8c1d2f" />
            <text x="358" y="146" textAnchor="middle" fontSize="9.5" fontFamily="monospace" fill="#8c1d2f">1.0 mol dm⁻³ Nᵐ⁺</text>
            <text x="358" y="170" textAnchor="middle" fontSize="10" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">Cathode (+): Reduction</text>

            {/* Salt bridge */}
            <path d="M 132 108 L 132 62 L 328 62 L 328 108" fill="none" stroke="#B08A2E" strokeWidth="10" strokeLinecap="round" strokeLinejoin="round" opacity="0.45" />
            <text x="230" y="55" textAnchor="middle" fontSize="9.5" fontFamily="monospace" fill="#7a5e18" fontWeight="700">Salt bridge (KNO₃(aq))</text>

            {/* External circuit + Voltmeter */}
            <path d="M 83 48 L 83 22 L 377 22 L 377 48" fill="none" stroke="#16130d" strokeWidth="1.6" />
            <circle cx="230" cy="22" r="14" fill="#ffffff" stroke="#16130d" strokeWidth="1.6" />
            <text x="230" y="26" textAnchor="middle" fontSize="11" fontFamily="monospace" fill="#16130d" fontWeight="700">V</text>
            <text x="155" y="16" fontSize="9.5" fontFamily="monospace" fill="#8c1d2f" fontWeight="700">e⁻ flow →</text>
          </svg>
          <figcaption className="mt-1 text-center font-mono text-[10px] text-[var(--ink-3)]">
            E°_cell = E°(cathode/red) − E°(anode/ox) &gt; 0 for spontaneous reaction at 298 K, 1 bar, 1.0 mol dm⁻³.
          </figcaption>
        </figure>
      );
  }
}
