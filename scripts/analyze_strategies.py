#!/usr/bin/env python3
"""
H2 Chemistry (9729 / 9476) Answering Strategies Census & Verified Playbook Generator.
Scans all canonical exam questions across the downloaded 2021-2025 A-Level & 2022-2026 JC prelim PDFs,
classifies every question into 16 orthogonal H2 Chemistry Answering Strategies across 4 Pillars,
computes empirical per-paper (P1, P2, P3) and source (A-Level vs JC) prevalence, and outputs
web/src/data/strategies.json with 32 worked examples and SEAB mark-scheme tags.
"""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from analyze_papers import (
    BASE_DIR,
    MANIFEST_PATH,
    PAPERS_DIR,
    TOPIC_BY_ID,
    classify_question,
    extract_pdf_pages,
    segment_questions,
    split_combined_pages,
)

OUT_JSON = BASE_DIR / "web" / "src" / "data" / "strategies.json"

PILLARS = [
    {
        "id": "physical",
        "roman": "I",
        "name": "Physical & Quantitative Mastery",
        "description": "Stoichiometry/back-titration, Hess & Born-Haber cycles, kinetics rate laws, and ICE equilibrium calculations.",
        "color": "#1F7A9E",
    },
    {
        "id": "inorganic",
        "roman": "II",
        "name": "Structure, Aqueous & Inorganic",
        "description": "VSEPR/IMF structure-property arguments, buffer/titration/Ksp aqueous equilibria, E° electrochemistry, and Periodicity/Transition elements.",
        "color": "#B08A2E",
    },
    {
        "id": "organic",
        "roman": "III",
        "name": "Organic Mechanisms & Reactivity",
        "description": "Curly-arrow mechanisms (FRS, EA, ES, SN1/SN2, NA), acidity/basicity electronic effects, and distinguishing chemical tests.",
        "color": "#5C8534",
    },
    {
        "id": "synthesis",
        "roman": "IV",
        "name": "Elucidation, Synthesis & Polymers",
        "description": "Multi-step organic synthesis routing, unknown structure elucidation (DBE + functional clues), stereochemistry, and 9476 polymer analysis.",
        "color": "#8A5BA6",
    },
]

PILLAR_BY_ID = {p["id"]: p for p in PILLARS}

STRATEGY_PATTERNS = {
    "S01": [r"\bback\s+titration\b|\bredox\s+titration\b|\btitrat", r"\bkmno4\b|\bs2o32-\b|\bcr2o72-\b|\bideal\s+gas\b", r"\boxidation\s+(?:number|state)\b|\bhalf[- ]equation\b|\bstoichiometr", r"\bpercentage\s+(?:purity|yield)\b|\bempirical\s+formula\b|\bpv\s*=\s*nrt\b|\bpartial\s+pressure\b|\bmolar\s+mass\b|\bmrt\s*/\s*\(?pv"],
    "S02": [r"\bhess'?s\s+law\b|\benergy\s+cycle\b|\bborn[- ]haber\b", r"\blattice\s+energy\b|\benthalpy\b|\bexothermic\b|\bendothermic\b", r"\bgibbs\s+free\s+energy\b|\bentropy\b|[Δ∆]\s*[ghs]\b|\bbond\s+energ|\bcalorimet"],
    "S03": [r"\brate\s+equation\b|\border\s+of\s+reaction\b|\bhalf[- ]life\b|\brate\s+constant\b", r"\bboltzmann\b|\bactivation\s+energy\b|\bcatalys|\benzyme\b", r"\brate[- ]determining\s+step\b|\binitial\s+rate\b|\bcollision\b"],
    "S04": [r"\bkc\b|\bkp\b|\bequilibrium\s+constant\b|\ble\s+chatelier\b", r"\bdegree\s+of\s+dissociation\b|\bposition\s+of\s+equilibrium\b|\bdynamic\s+equilibrium\b|\breversible\b|\bequilibrium\s+yield\b|\bshifts?\s+equilibrium\b"],
    "S05": [r"\bionisation\s+energ|\belectronic\s+configuration\b|\borbital\b|\bsubshell\b", r"\bvsepr\b|\blone\s+pair\b|\bbond\s+angle\b|\bshape\s+of\b|\bdot[- ]and[- ]cross\b", r"\bhydrogen\s+bond\b|\bintermolecular\b|\bboiling\s+point\b|\bmelting\s+point\b|\bgiant\s+(?:ionic|covalent|metallic)\b|\belectronegativity\b|\bdipole\b"],
    "S06": [r"\bbuffer\b|\btitration\s+curve\b|\bka\b|\bkb\b|\bpka\b|\bequivalence\s+point\b|\bsalt\s+hydrolysis\b|\bweak\s+(?:acid|base)\b", r"\bksp\b|\bsolubility\s+product\b|\bcommon\s+ion\b|\bsparingly\s+soluble\b|\bbr[oø]nsted\b|\bconjugate\s+(?:acid|base)\b"],
    "S07": [r"\be[°o⊖]\s*(?:cell)?\b|\belectrode\s+potential\b|\belectrolysis\b|\bfaraday\b|\bq\s*=\s*it\b|\bgalvanic\b|\bfuel\s+cell\b|\banode\b|\bcathode\b|\bhalf[- ]cell\b"],
    "S08": [r"\bperiod\s+3\b|\bgroup\s+(?:2|17|ii|vii)\b|\bthermal\s+(?:stability|decomposition)\b|\bcharge\s+density\b|\bamphoteric\b|\bhalide\b", r"\btransition\s+(?:element|metal)\b|\bligand\b|\bcomplex\b|\bd[- ]orbital\b|\bcoloured\b|\bvariable\s+oxidation\b"],
    "S09": [r"\bfree\s+radical\s+substitution\b|\belectrophilic\s+addition\b|\belectrophilic\s+substitution\b|\bmarkovnikov\b", r"\bsn1\b|\bsn2\b|\bnucleophilic\s+(?:substitution|addition)\b", r"\bmechanism\b|\bcurly\s+arrow\b|\bcarbocation\b|\bhalogenoalkane\b", r"\btransition\s+state\b|\bbackside\s+attack\b|\bwalden\b|\binversion\s+of\s+configuration\b"],
    "S10": [r"\brelative\s+(?:acidit|basicit)\b|\bphenol\b|\bphenoxide\b|\bamine\b|\bphenylamine\b", r"\belectron[- ](?:donating|withdrawing)\b|\bdelocalis|\binductive\s+effect\b|\bzwitterion\b|\bisoelectric\b|\bamino\s+acid\b"],
    "S11": [r"\bdistinguish\b|\bchemical\s+test\b|\b2,4[- ]dnph\b|\btollens\b|\bfehling\b", r"\biodoform\b|\bchi3\b|\bfecl3\b|\bagno3\b|\bbromine\s+water\b|\bsilver\s+mirror\b|\bprecipitate\b"],
    "S12": [r"\bchiral\b|\benantiomer\b|\boptical\s+isomer\b|\bcis[- ]trans\b", r"\bstereoisomer\b|\bracemic\b|\bhybridis|\bstructural\s+isomer\b"],
    "S13": [r"\bdeduce\s+(?:the\s+structure|compound|[a-z]\b)|\bunknown\s+compound\b|\belucidat", r"\bmolecular\s+formula\s+c\d+h\d+\b|\bdbe\s*=|\boxidative\s+cleavage\b|\bhot\s+acidified\s+kmno4\b", r"\bstructural\s+formula\b|\baldehyde\b|\bketone\b|\balkene\b"],
    "S14": [r"\bsynthesi[sz]e\b|\bsynthesis\b|\broute\b|\bstep\s+[123i]+\b", r"\breagents?\s+and\s+conditions?\b|\bconversion\b|\bdirecting\b", r"\bbenzene\b|\barene\b|\bnitration\b|\bfriedel[- ]crafts\b"],
    "S15": [r"\bhydrolysis\b|\bsaponification\b", r"\bacyl\s+chloride\b|\bacid\s+chloride\b|\bchloroalkane\b|\bchlorobenzene\b", r"\bester\b|\bamide\b|\bpeptide\b|\bcarboxylic\s+acid\b", r"\blialh4\b|\bnabh4\b|\bnucleophilic\s+acyl\b|\bcondensation\b|\bwhite\s+fumes\b|\bhcl\s+fumes\b"],
    "S16": [r"\bpolymer\b|\bmonomer\b|\brepeat\s+unit\b|\bkevlar\b|\bpoly\(", r"\bpolyamide\b|\bpolyester\b|\bnylon\b|\bcondensation\s+polymer\b|\baddition\s+polymer\b", r"\bbiodegradable\b|\brecycling\b|\btensile\s+strength\b|\bmacromolecule\b"],
}

COMPILED_PATTERNS = {
    sid: [re.compile(p, re.IGNORECASE) for p in pats]
    for sid, pats in STRATEGY_PATTERNS.items()
}

TOPIC_FALLBACK_STRATEGY = {
    1: "S05", 2: "S05", 3: "S01", 4: "S01", 5: "S02", 6: "S03", 7: "S04",
    8: "S06", 9: "S06", 10: "S07", 11: "S08", 12: "S08", 13: "S12",
    14: "S09", 15: "S09", 16: "S10", 17: "S11", 18: "S15", 19: "S10", 20: "S16",
}


def make_example(eid, source, school, year, paper, qnum, topic, marks, question, steps, final_answer, note, diagram_id=None):
    ex = {
        "id": eid,
        "source": source,
        "school": school,
        "year": year,
        "paper": paper,
        "question_num": qnum,
        "topic": topic,
        "marks": marks,
        "qp_file": f"JCs/{school}/{year}/{school}_{year}_{paper}_QP.pdf" if school != "A-Level" else f"A-Level/{year}/ALevel_{year}_{paper}_Ans.pdf",
        "ans_file": f"JCs/{school}/{year}/{school}_{year}_{paper}_Ans.pdf" if school != "A-Level" else f"A-Level/{year}/ALevel_{year}_{paper}_Ans.pdf",
        "question": question,
        "solution_steps": steps,
        "final_answer": final_answer,
        "examiner_note": note,
    }
    if diagram_id:
        ex["diagram_id"] = diagram_id
    return ex


STRATEGIES_SPEC = [
    {
        "id": "S01", "pillar": "physical", "title": "Back-Titration, Redox Mole Ratio & Ideal Gas Pipeline",
        "tagline": "Track the dilution factor (250/25 = 10×) on paper FIRST, balance redox half-equations by e⁻ transfer, and convert to SI units for pV = nRT.",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["3 The Gaseous State", "6 Mole Concept & Stoichiometry"],
        "trigger_cues": [
            "Sample dissolved to 250 cm³, 25.0 cm³ aliquot titrated against KMnO₄ or Na₂S₂O₃.",
            "Find oxidation state of an unknown metal/ion or molar mass M_r via pV = (m/M_r)RT.",
        ],
        "step_by_step": [
            "Step 1 — Draw a 1-line flow arrow tracking aliquots (e.g. 25.0 cm³ → ×10 → 250 cm³) so you NEVER miss a dilution factor.",
            "Step 2 — Balance oxidation/reduction half-equations (atoms → O via H₂O → H via H⁺ → charge via e⁻) to lock the mole ratio.",
            "Step 3 — For back-titration: n(reacted) = n(initial excess) − n(unreacted titrated).",
            "Step 4 — For pV = nRT: convert P → Pa, V → m³ (÷10⁶ from cm³), T → K (+273), R = 8.31 J mol⁻¹ K⁻¹.",
        ],
        "mark_scheme_rules": [
            "Always keep 4–5 s.f. in intermediate working and round final answers to 3 s.f. (unless data dictates otherwise).",
            "Show the mole ratio explicitly (e.g. n(MnO₄⁻) : n(Fe²⁺) = 1 : 5) to secure method marks.",
        ],
        "common_traps": [
            "Forgetting the 250/25 = 10 dilution multiplier in volumetric analysis.",
            "Plugging kPa or dm³ directly into pV = nRT with R = 8.31.",
        ],
        "examples": [
            make_example(
                "S01-E1", "RI 2024 Prelim P2 Q1", "RI", 2024, "P2", 1, "Mole Concept & Stoichiometry", 4,
                "A 1.50 g impure sample of FeSO₄·7H₂O (M_r = 277.9) is dissolved to make 250 cm³ of solution. A 25.0 cm³ portion requires 21.40 cm³ of 0.00400 mol dm⁻³ acidified KMnO₄. Calculate the percentage purity of the sample.",
                [
                    "n(MnO₄⁻) = (21.40/1000) × 0.00400 = 8.560 × 10⁻⁵ mol. [M1]",
                    "Since MnO₄⁻ + 5Fe²⁺ + 8H⁺ → Mn²⁺ + 5Fe³⁺ + 4H₂O, n(Fe²⁺ in 25.0 cm³) = 5 × 8.560 × 10⁻⁵ = 4.280 × 10⁻⁴ mol. [M1]",
                    "In 250 cm³: n(FeSO₄·7H₂O) = 4.280 × 10⁻⁴ × (250/25.0) = 4.280 × 10⁻³ mol ⇒ mass = 4.280 × 10⁻³ × 277.9 = 1.189 g. [M1]",
                    "Percentage purity = (1.189 / 1.50) × 100% = 79.3% (3 s.f.). [A1]",
                ],
                "79.3%",
                "Always sanity-check that % purity lies in (0%, 100%] — an answer >100% immediately flags a missed dilution or mole-ratio slip."
            ),
            make_example(
                "S01-E2", "HCI 2025 Prelim P1 Q4", "HCI", 2025, "P1", 4, "The Gaseous State", 1,
                "A 0.450 g sample of a volatile liquid vaporises completely at 100 °C and 101 kPa to occupy 190 cm³. What is its molar mass M_r?",
                [
                    "Convert to SI: P = 101 × 10³ Pa, V = 190 × 10⁻⁶ m³, T = 373 K. [M1]",
                    "M_r = mRT / (PV) = (0.450 × 8.31 × 373) / (101000 × 190 × 10⁻⁶) = 1394.8 / 19.19 = 72.7 g mol⁻¹. [A1]",
                ],
                "72.7 g mol⁻¹",
                "Watch for the classic trap of using T = 100 instead of 373 K or forgetting 10⁻⁶ on cm³."
            ),
        ],
    },
    {
        "id": "S02", "pillar": "physical", "title": "Hess's Law, Born-Haber Cycles & ΔG = ΔH − TΔS",
        "tagline": "Include ALL state symbols on every energy cycle arrow, keep ΔH in kJ mol⁻¹ and ΔS in J mol⁻¹ K⁻¹ (÷1000!), and never drop stoichiometric multipliers.",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["7 Chemical Energetics & Thermodynamics"],
        "trigger_cues": [
            "Construct a Born-Haber / energy cycle to calculate lattice energy, ΔH_sol, or ΔH_f.",
            "Determine temperature range for thermodynamic spontaneity using ΔG° = ΔH° − TΔS°.",
        ],
        "step_by_step": [
            "Step 1 — Write the target equation with exact state symbols at the top/bottom of the cycle.",
            "Step 2 — Apply Hess's Law: ΔH_rxn = ΣΔH_f(prod) − ΣΔH_f(react) = ΣΔH_c(react) − ΣΔH_c(prod) = ΣBE(broken) − ΣBE(formed).",
            "Step 3 — For ΔG° = ΔH° − TΔS°: convert ΔS° from J mol⁻¹ K⁻¹ to kJ mol⁻¹ K⁻¹ (÷1000); spontaneity requires ΔG° < 0.",
            "Step 4 — To compare lattice energies qualitatively, cite |LE| ∝ |q⁺q⁻| / (r⁺ + r⁻) with exact ionic charges and radii.",
        ],
        "mark_scheme_rules": [
            "Every species in a Born-Haber cycle or Hess energy level diagram MUST carry state symbols (s), (l), (g), or (aq).",
            "Always state the sign (+ or −) explicitly on every enthalpy/Gibbs answer.",
        ],
        "common_traps": [
            "Forgetting to divide ΔS° by 1000 before subtracting TΔS° from ΔH° (off by 1000×!).",
            "Using ΔH_at(Cl₂) × 2 vs BE(Cl–Cl) × 1 incorrectly (ΔH_at is per mole of gaseous ATOMS formed!).",
        ],
        "examples": [
            make_example(
                "S02-E1", "A-Level 2023 P2 Q2", "A-Level", 2023, "P2", 2, "Chemical Energetics", 4,
                "Given ΔH_f°(MgO(s)) = −602, ΔH_at°(Mg) = +148, ΔH_at°(O) = +249, 1st+2nd IE(Mg) = +2187, 1st+2nd EA(O) = +657 kJ mol⁻¹. Calculate the lattice energy of MgO(s).",
                [
                    "By Hess's Law: ΔH_f°(MgO) = ΔH_at(Mg) + ΔH_at(O) + IE₁ + IE₂ + EA₁ + EA₂ + LE. [M1]",
                    "−602 = 148 + 249 + 2187 + 657 + LE ⇒ −602 = +3241 + LE. [M1]",
                    "LE = −602 − 3241 = −3843 kJ mol⁻¹ (exothermic). [M1 A1]",
                ],
                "LE = −3843 kJ mol⁻¹",
                "Lattice energy of an ionic solid is ALWAYS strongly exothermic (negative).",
                diagram_id="chem_energy_cycle"
            ),
            make_example(
                "S02-E2", "VJC 2025 Prelim P3 Q1", "VJC", 2025, "P3", 1, "Chemical Energetics", 3,
                "For CaCO₃(s) → CaO(s) + CO₂(g), ΔH° = +178 kJ mol⁻¹ and ΔS° = +161 J mol⁻¹ K⁻¹. Find the minimum temperature at which decomposition becomes spontaneous.",
                [
                    "Spontaneous when ΔG° = ΔH° − TΔS° < 0. [B1]",
                    "Convert ΔS° = +0.161 kJ mol⁻¹ K⁻¹ ⇒ 178 − T(0.161) < 0. [M1]",
                    "T > 178 / 0.161 = 1105.6 K ⇒ minimum T = 1106 K (or 833 °C). [A1]",
                ],
                "T > 1106 K (833 °C)",
                "Also note the standard assumption: ΔH° and ΔS° are assumed constant with temperature."
            ),
        ],
    },
    {
        "id": "S03", "pillar": "physical", "title": "Kinetics Rate-Law Inspection, Half-Life & Boltzmann Curves",
        "tagline": "Use constant half-life to prove 1st-order immediately, derive rate laws from the RDS by eliminating intermediates, and anchor Boltzmann curves at (0, 0).",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["8 Reaction Kinetics"],
        "trigger_cues": [
            "Initial-rates table or concentration-time graph asking for order of reaction and rate constant k (with units!).",
            "Propose/verify a mechanism consistent with rate = k[A][B], or sketch Boltzmann curves for T₂ > T₁ / catalyst.",
        ],
        "step_by_step": [
            "Step 1 — Inspection method: pick two experiments where only [A] changes, compare ratio (r₂/r₁) = ([A]₂/[A]₁)^m.",
            "Step 2 — Graph method: measure two consecutive half-lives t_(1/2); if constant, 1st order with k = ln 2 / t_(1/2).",
            "Step 3 — Mechanism verification: write rate = k[RDS reactants]; if an intermediate appears, substitute from fast pre-equilibrium K = [Int]/[Reactants].",
            "Step 4 — Boltzmann explanation: higher T shifts peak right & lower → significantly larger proportion of molecules with E ≥ E_a → higher frequency of effective collisions.",
        ],
        "mark_scheme_rules": [
            "Never say 'more collisions' alone—write 'higher FREQUENCY of effective collisions'!",
            "Always deduce the exact units of k (e.g. mol⁻¹ dm³ s⁻¹ for 2nd order overall).",
        ],
        "common_traps": [
            "Drawing a Boltzmann curve that does not start at (0, 0) or touches the x-axis at high E.",
            "Leaving an unstable intermediate inside the final rate equation.",
        ],
        "examples": [
            make_example(
                "S03-E1", "A-Level 2024 P2 Q3", "A-Level", 2024, "P2", 3, "Reaction Kinetics", 4,
                "A first-order decomposition of H₂O₂ has a constant half-life of 240 s. Calculate the rate constant k (with units) and the fraction of H₂O₂ remaining after 720 s.",
                [
                    "Since t_(1/2) = 240 s is constant, reaction is 1st order wrt H₂O₂. [B1]",
                    "k = ln 2 / t_(1/2) = 0.6931 / 240 = 2.89 × 10⁻³ s⁻¹. [M1 A1]",
                    "Number of half-lives = 720 / 240 = 3 ⇒ fraction remaining = (1/2)³ = 1/8 = 0.125. [A1]",
                ],
                "k = 2.89 × 10⁻³ s⁻¹; fraction remaining = 1/8 (12.5%)",
                "Checking if t is an integer multiple of t_(1/2) saves time and avoids calculator rounding error.",
                diagram_id="chem_boltzmann_curve"
            ),
            make_example(
                "S03-E2", "NYJC 2024 Prelim P3 Q2", "NYJC", 2024, "P3", 2, "Reaction Kinetics", 3,
                "For 2NO + O₂ → 2NO₂, the rate equation is rate = k[NO]²[O₂]. Show that the mechanism: Step 1 (fast eqm): 2NO ⇌ N₂O₂; Step 2 (slow): N₂O₂ + O₂ → 2NO₂ is consistent with the rate law.",
                [
                    "From slow step (RDS): rate = k₂[N₂O₂][O₂]. [M1]",
                    "From fast pre-equilibrium Step 1: K_c = [N₂O₂] / [NO]² ⇒ [N₂O₂] = K_c[NO]². [M1]",
                    "Substitute into RDS: rate = k₂K_c[NO]²[O₂] = k[NO]²[O₂], matching the experimental rate law. [A1]",
                ],
                "rate = k₂K_c[NO]²[O₂] = k[NO]²[O₂]",
                "Also check that summing the elementary steps reproduces the overall stoichiometric equation."
            ),
        ],
    },
    {
        "id": "S04", "pillar": "physical", "title": "ICE-Table Equilibria (Kc / Kp) & Le Chatelier Arguments",
        "tagline": "Build a clean Initial–Change–Equilibrium (ICE) table in moles, divide by V for Kc or multiply P_total by mole fraction for Kp.",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["9 Chemical Equilibria"],
        "trigger_cues": [
            "Given initial moles and degree of dissociation α (or equilibrium pressure), calculate Kc or Kp.",
            "Predict and explain the effect of changing temperature, pressure, or adding an inert gas at constant V vs constant P.",
        ],
        "step_by_step": [
            "Step 1 — Construct ICE table strictly in MOLES using stoichiometry (e.g. −x, +2x).",
            "Step 2 — For Kc: divide equilibrium moles by vessel volume V (dm³); omit pure solids/liquids. For Kp: compute total gas moles n_tot, then P_i = (n_i / n_tot) P_tot.",
            "Step 3 — Le Chatelier template: 'When [stress] is imposed, by Le Chatelier's Principle, position of equilibrium shifts [left/right] to [counteract stress], favouring the [endo/exo or fewer/more gas moles] reaction.'",
            "Step 4 — Remember: ONLY temperature changes the numerical value of Kc / Kp!",
        ],
        "mark_scheme_rules": [
            "State exact units of Kc (e.g. mol dm⁻³) or Kp (e.g. atm or Pa) whenever Δn_gas ≠ 0.",
            "For inert gas addition: constant V → no change in partial pressures → no shift; constant P → volume increases → shifts toward MORE gas moles.",
        ],
        "common_traps": [
            "Plugging moles directly into Kc without dividing by V when Δn ≠ 0!",
            "Claiming pressure or a catalyst changes the value of Kp.",
        ],
        "examples": [
            make_example(
                "S04-E1", "DHS 2024 Prelim P2 Q3", "DHS", 2024, "P2", 3, "Chemical Equilibria", 4,
                "1.00 mol of N₂O₄(g) is heated in a closed vessel at total pressure 2.00 atm until 40% dissociates: N₂O₄(g) ⇌ 2NO₂(g). Calculate Kp with units.",
                [
                    "ICE (mol): Initial N₂O₄ = 1.00, NO₂ = 0; Equil: N₂O₄ = 0.60, NO₂ = 0.80; n_tot = 1.40 mol. [M1]",
                    "Partial pressures: P(N₂O₄) = (0.60/1.40)×2.00 = 0.8571 atm; P(NO₂) = (0.80/1.40)×2.00 = 1.1429 atm. [M1]",
                    "Kp = P(NO₂)² / P(N₂O₄) = (1.1429)² / 0.8571 = 1.52 atm. [M1 A1]",
                ],
                "Kp = 1.52 atm",
                "Notice you do NOT need vessel volume V to find Kp when total pressure P_tot is given."
            ),
            make_example(
                "S04-E2", "EJC 2025 Prelim P1 Q11", "EJC", 2025, "P1", 11, "Chemical Equilibria", 1,
                "For N₂(g) + 3H₂(g) ⇌ 2NH₃(g) (ΔH < 0), which change increases BOTH the rate of forward reaction AND the equilibrium yield of NH₃?",
                [
                    "Increasing total pressure increases gas concentrations (faster forward rate) AND shifts equilibrium to the side with fewer gas moles (4 → 2, higher NH₃ yield). [B1]",
                ],
                "Increasing total pressure at constant temperature",
                "Increasing T speeds up the rate but lowers NH₃ yield (exothermic); a catalyst speeds up rate without changing yield."
            ),
        ],
    },
    {
        "id": "S05", "pillar": "inorganic", "title": "Structure–Bonding–Property & VSEPR Argument Template",
        "tagline": "Every physical-property explanation MUST follow the 4-part chain: Structure → Type of bonds/IMFs broken → Energy comparison → Melting/boiling point.",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["1 Atomic Structure", "2 Chemical Bonding"],
        "trigger_cues": [
            "Explain anomalies in 1st IE (Be/B, N/O), deduce shape & bond angle of an unfamiliar molecule/ion.",
            "Account for the difference in boiling point, melting point, or solubility of two substances.",
        ],
        "step_by_step": [
            "Step 1 — VSEPR: count bond pairs (bp) and lone pairs (lp) around the central atom; state 'electron pairs arrange as far apart as possible to minimise repulsion', with lp–lp > lp–bp > bp–bp.",
            "Step 2 — Structure-Property 4-step chain: (1) State structure (giant ionic/covalent/metallic vs simple molecular), (2) Name exact bonds/IMFs overcome (id–id, pd–pd, H-bonds, ionic, covalent), (3) Compare strength (electron cloud size / extensiveness of H-bonds / |q⁺q⁻|/(r⁺+r⁻)), (4) Conclude more/less energy needed to overcome.",
            "Step 3 — 1st IE anomalies: Group 2→13 (np electron further/higher energy than ns); Group 15→16 (inter-electronic repulsion between paired electrons in same np orbital).",
        ],
        "mark_scheme_rules": [
            "NEVER say 'covalent bonds are broken' when melting/boiling simple molecular substances like I₂, H₂O, or ethanol!",
            "For H₂O vs HF boiling point, cite AVERAGE number of H-bonds per molecule (2 for H₂O vs 1 for HF), not just polarity.",
        ],
        "common_traps": [
            "Using 'van der Waals forces' vaguely instead of specifying instantaneous dipole–induced dipole (id–id) or permanent dipole–permanent dipole (pd–pd).",
            "Forgetting to subtract/add electrons for polyatomic ion charge (e.g. ICl₄⁻ has 7 + 4 + 1 = 12 e⁻ → 4 bp, 2 lp → square planar).",
        ],
        "examples": [
            make_example(
                "S05-E1", "A-Level 2023 P2 Q1", "A-Level", 2023, "P2", 1, "Chemical Bonding", 3,
                "State and explain the shape and bond angle of XeF₄.",
                [
                    "Xe (Group 18) has 8 valence e⁻; 4 used in Xe–F single bonds, leaving 4 bp + 2 lp = 6 electron pairs (octahedral electron geometry). [B1]",
                    "To minimise lp–lp repulsion (lp–lp > lp–bp > bp–bp), the 2 lone pairs occupy opposite (trans) axial positions. [B1]",
                    "Hence XeF₄ is square planar with F–Xe–F bond angle 90°. [B1]",
                ],
                "Square planar; 90°",
                "Always state the number of bond pairs AND lone pairs explicitly before naming the molecular shape."
            ),
            make_example(
                "S05-E2", "RI 2025 Prelim P2 Q2", "RI", 2025, "P2", 2, "Atomic Structure", 3,
                "Explain why the first ionisation energy of sulfur (1000 kJ mol⁻¹) is lower than that of phosphorus (1012 kJ mol⁻¹).",
                [
                    "P has [Ne]3s²3p³ (three unpaired 3p electrons); S has [Ne]3s²3p⁴ (one pair of electrons in a 3p orbital). [B1]",
                    "Inter-electronic repulsion between the paired electrons in the same 3p orbital of S [B1] makes it easier (requires less energy) to remove one 3p electron from S than from P. [B1]",
                ],
                "Paired 3p-electron inter-electronic repulsion in S lowers 1st IE",
                "Specify 'paired electrons in the SAME 3p orbital' — vague mentions of 'more electrons' earn 0 marks."
            ),
        ],
    },
    {
        "id": "S06", "pillar": "inorganic", "title": "Aqueous Equilibria: Buffers, Titration Curves & Ksp",
        "tagline": "Identify the exact species present in the flask FIRST (pure weak acid, buffer, salt hydrolysis, or excess strong base) before choosing the pH equation.",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["10.1 Acid-Base Equilibria", "10.2 Solubility Equilibria"],
        "trigger_cues": [
            "Calculate pH at initial, half-equivalence, equivalence, or buffer point; explain how a buffer resists pH change.",
            "Calculate molar solubility in water vs in a common-ion solution, or test whether a precipitate forms (IP vs Ksp).",
        ],
        "step_by_step": [
            "Step 1 — Run stoichiometry first (moles of HA and OH⁻) to classify the flask: (a) HA only → [H⁺] = √(Ka·c); (b) HA + A⁻ → Henderson-Hasselbalch pH = pKa + lg([A⁻]/[HA]); (c) A⁻ only (equiv. pt) → Kb = Kw/Ka, [OH⁻] = √(Kb·c_salt).",
            "Step 2 — Buffer action explanation: write BOTH ionic equations (A⁻ + H⁺ → HA and HA + OH⁻ → A⁻ + H₂O) and note large reservoirs keep [A⁻]/[HA] ≈ constant.",
            "Step 3 — Ksp & Precipitation: recalculate [ion] AFTER mixing total volume V_tot = V₁ + V₂, compute Ionic Product (IP), and compare IP > Ksp (precipitate forms) vs IP ≤ Ksp.",
        ],
        "mark_scheme_rules": [
            "In titration curve sketches, mark all 4 anchor coordinates: initial pH, Max Buffer Capacity (½V_eq, pH = pKa), Equivalence Point (V_eq, pH), and excess asymptote.",
            "Always state the approximation [HA]_eqm ≈ [HA]_init when using [H⁺] = √(Ka·c).",
        ],
        "common_traps": [
            "Forgetting to divide moles by the NEW TOTAL VOLUME (V₁ + V₂) at the equivalence point or in Ksp mixing questions!",
            "Using pKa instead of pKb = 14 − pKa for salt hydrolysis of A⁻ at equivalence.",
        ],
        "examples": [
            make_example(
                "S06-E1", "A-Level 2024 P3 Q2", "A-Level", 2024, "P3", 2, "Acid-Base Equilibria", 5,
                "25.0 cm³ of 0.100 mol dm⁻³ CH₃COOH (Ka = 1.80 × 10⁻⁵ mol dm⁻³) is titrated with 0.100 mol dm⁻³ NaOH. Calculate the pH after adding (a) 12.5 cm³ and (b) 25.0 cm³ of NaOH.",
                [
                    "(a) At 12.5 cm³ (half-equivalence): n(HA) = n(A⁻) ⇒ maximum buffer capacity, so pH = pKa = −lg(1.80 × 10⁻⁵) = 4.74. [M1 A1]",
                    "(b) At 25.0 cm³ (equivalence): total volume = 50.0 cm³, so [CH₃COO⁻] = (0.00250)/(0.0500) = 0.0500 mol dm⁻³. [B1]",
                    "Kb = Kw / Ka = 1.0×10⁻¹⁴ / 1.80×10⁻⁵ = 5.56 × 10⁻¹⁰ ⇒ [OH⁻] = √(5.56×10⁻¹⁰ × 0.0500) = 5.27 × 10⁻⁶ mol dm⁻³. [M1]",
                    "pOH = 5.28 ⇒ pH = 14.00 − 5.28 = 8.72 (> 7, use phenolphthalein). [A1]",
                ],
                "(a) pH = 4.74; (b) pH = 8.72",
                "Remember to halve [salt] when equal volumes of equimolar acid and base are mixed!",
                diagram_id="chem_titration_buffer"
            ),
            make_example(
                "S06-E2", "HCI 2024 Prelim P2 Q4", "HCI", 2024, "P2", 4, "Solubility Equilibria", 3,
                "Ksp of Ag₂CrO₄ is 1.1 × 10⁻¹² mol³ dm⁻⁹. Calculate its molar solubility in 0.10 mol dm⁻³ AgNO₃(aq).",
                [
                    "Let solubility be s mol dm⁻³ ⇒ [Ag⁺] = 0.10 + 2s ≈ 0.10 mol dm⁻³ (common ion effect), [CrO₄²⁻] = s. [M1]",
                    "Ksp = [Ag⁺]²[CrO₄²⁻] ⇒ 1.1 × 10⁻¹² = (0.10)²(s). [M1]",
                    "s = 1.1 × 10⁻¹⁰ mol dm⁻³ (far lower than in pure water!). [A1]",
                ],
                "s = 1.1 × 10⁻¹⁰ mol dm⁻³",
                "Common-ion assumption (0.10 + 2s ≈ 0.10) is valid whenever s ≪ 0.10."
            ),
        ],
    },
    {
        "id": "S07", "pillar": "inorganic", "title": "Electrochemistry: E°cell Feasibility & Faraday Electrolysis",
        "tagline": "Compute E°cell = E°(red) − E°(ox) > 0 for spontaneity, remember kinetic/non-standard caveats, and use Q = It = n(e⁻)F for electrolysis.",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["12 Electrochemistry"],
        "trigger_cues": [
            "Use Data Booklet E° values to predict whether a redox reaction is spontaneous; explain why a feasible reaction may not occur.",
            "Calculate mass of metal deposited or volume of gas evolved during electrolysis with current I and time t.",
        ],
        "step_by_step": [
            "Step 1 — Select the exact reduction and oxidation half-equations from the Data Booklet; compute E°cell = E°(cathode/red) − E°(anode/ox).",
            "Step 2 — If E°cell > 0, reaction is thermodynamically feasible under standard conditions (298 K, 1 bar, 1.0 mol dm⁻³); if no reaction is observed, cite high activation energy (kinetically slow) or non-standard conditions.",
            "Step 3 — For electrolysis selective discharge: at cathode, species with MOST POSITIVE E° is reduced; at anode, species with MOST NEGATIVE E° is oxidised (watch for conc. Cl⁻ overpotential!).",
            "Step 4 — Faraday quantitative chain: Q = It → n(e⁻) = Q / 96500 → n(product) = n(e⁻) / z.",
        ],
        "mark_scheme_rules": [
            "Never multiply E° values by stoichiometric coefficients when balancing electrons!",
            "Always quote E° values to 2 decimal places with sign (e.g. +0.77 V, −0.44 V) from the Data Booklet.",
        ],
        "common_traps": [
            "Multiplying E° by 2 when doubling a half-equation (E° is an intensive property!).",
            "Swapping anode and cathode polarity between galvanic cells (Anode −) and electrolytic cells (Anode +).",
        ],
        "examples": [
            make_example(
                "S07-E1", "A-Level 2023 P3 Q3", "A-Level", 2023, "P3", 3, "Electrochemistry", 4,
                "A current of 2.50 A is passed through aqueous CuSO₄ for 32.0 minutes using inert graphite electrodes. Calculate the mass of copper deposited at the cathode (A_r(Cu) = 63.5, F = 96500 C mol⁻¹).",
                [
                    "Q = I × t = 2.50 × (32.0 × 60) = 4800 C. [M1]",
                    "n(e⁻) = Q / F = 4800 / 96500 = 0.04974 mol. [M1]",
                    "Cathode: Cu²⁺ + 2e⁻ → Cu ⇒ n(Cu) = 0.04974 / 2 = 0.02487 mol. [M1]",
                    "Mass of Cu = 0.02487 × 63.5 = 1.58 g (3 s.f.). [A1]",
                ],
                "1.58 g of Cu",
                "Convert minutes to seconds (×60) and divide n(e⁻) by 2 for Cu²⁺.",
                diagram_id="chem_electrochem_cell"
            ),
            make_example(
                "S07-E2", "TJC 2025 Prelim P2 Q4", "TJC", 2025, "P2", 4, "Electrochemistry", 3,
                "Using E°(Fe³⁺/Fe²⁺) = +0.77 V and E°(I₂/I⁻) = +0.54 V, predict whether Fe³⁺ oxidises I⁻ to I₂ and write the balanced ionic equation.",
                [
                    "Reduction: Fe³⁺ + e⁻ → Fe²⁺ (+0.77 V); Oxidation: 2I⁻ → I₂ + 2e⁻ (+0.54 V). [B1]",
                    "E°cell = +0.77 − (+0.54) = +0.23 V > 0 ⇒ thermodynamically feasible (spontaneous). [M1]",
                    "Overall equation: 2Fe³⁺(aq) + 2I⁻(aq) → 2Fe²⁺(aq) + I₂(aq). [A1]",
                ],
                "E°cell = +0.23 V > 0 (spontaneous); 2Fe³⁺ + 2I⁻ → 2Fe²⁺ + I₂",
                "Always state 'E°cell > 0, hence thermodynamically feasible' explicitly."
            ),
        ],
    },
    {
        "id": "S08", "pillar": "inorganic", "title": "Periodicity (P3/G2/G17) & Transition Element Complexes",
        "tagline": "Anchor Period 3/Group 2 trends on charge density (q/r) and polarising power; anchor Transition Element colours on partially filled 3d splitting and d–d transitions.",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["5 The Periodic Table", "13 Transition Elements"],
        "trigger_cues": [
            "Explain pH of Period 3 chlorides/oxides in water, thermal stability of Group 2 carbonates/nitrates, or Group 17 halide reactions with conc. H₂SO₄.",
            "Explain why a transition metal complex is coloured (or why Zn²⁺/Sc³⁺ is colourless), ligand exchange, or Fe²⁺/Fe³⁺ catalysis of S₂O₈²⁻ + I⁻.",
        ],
        "step_by_step": [
            "Step 1 — Group 2 thermal stability: down Group 2, ionic radius r(M²⁺) increases → charge density & polarising power decrease → distorts CO₃²⁻/NO₃⁻ electron cloud less → C–O/N–O bonds weakened less → decomposition T increases.",
            "Step 2 — Period 3 chlorides: NaCl (pH 7, hydration only), MgCl₂ (pH ~6.5, slight hydrolysis), AlCl₃ (pH ~3, high charge density Al³⁺ polarises H₂O O–H bond), SiCl₄/PCl₅ (pH ~1–2, complete hydrolysis giving HCl).",
            "Step 3 — Transition metal colour (4-point script): (1) Partially filled 3d subshell; (2) Ligands split degenerate 3d orbitals into two energy levels with gap ΔE; (3) Electron absorbs visible light (ΔE = hc/λ) to undergo d–d transition; (4) Complementary colour is transmitted/observed.",
            "Step 4 — Homogeneous catalysis (e.g. Fe²⁺/Fe³⁺ on S₂O₈²⁻ + I⁻): show BOTH steps have E°cell > 0 and involve oppositely charged ions (lower E_a than two anions repelling!).",
        ],
        "mark_scheme_rules": [
            "For Zn²⁺ (3d¹⁰) or Sc³⁺ (3d⁰) colourlessness, explicitly state 'completely filled / empty 3d subshell, so NO d–d transition is possible'.",
            "In Group 2 thermal stability, always specify that the C–O bond inside CO₃²⁻ is weakened (NOT the ionic bond!).",
        ],
        "common_traps": [
            "Writing 'emits complementary colour' instead of 'transmits / reflects complementary colour'.",
            "Claiming Group 2 carbonates become less stable down the group (the OPPOSITE is true!).",
        ],
        "examples": [
            make_example(
                "S08-E1", "A-Level 2022 P3 Q4", "A-Level", 2022, "P3", 4, "Transition Elements", 4,
                "Explain why [Cu(H₂O)₆]²⁺ is pale blue whereas [Cu(NH₃)₄(H₂O)₂]²⁺ is deep blue, and why Cu⁺(aq) compounds are typically white.",
                [
                    "Cu²⁺ is [Ar]3d⁹ (partially filled 3d); ligands split 3d orbitals into two levels separated by ΔE. [B1]",
                    "A 3d electron absorbs visible light (ΔE = hc/λ) for a d–d transition, transmitting the complementary colour. [B1]",
                    "NH₃ is a stronger-field ligand than H₂O, causing a different ΔE split, so a different wavelength λ is absorbed and a deeper blue is observed. [B1]",
                    "Cu⁺ is [Ar]3d¹⁰ (completely filled 3d subshell), so d–d transition is impossible ⇒ white/colourless. [B1]",
                ],
                "Different ligand-field ΔE shifts absorbed λ; Cu⁺ (3d¹⁰) has no d–d transition",
                "Never omit 'partially filled 3d' and 'complementary colour transmitted'.",
                diagram_id="chem_d_orbital_splitting"
            ),
            make_example(
                "S08-E2", "RI 2024 Prelim P2 Q3", "RI", 2024, "P2", 3, "The Periodic Table", 3,
                "Explain why MgCO₃ decomposes at a lower temperature than BaCO₃.",
                [
                    "Mg²⁺ has a smaller ionic radius than Ba²⁺ with the same 2+ charge, hence higher charge density and greater polarising power. [B1]",
                    "Mg²⁺ distorts the electron cloud of the large CO₃²⁻ anion to a greater extent, [B1] weakening the covalent C–O bond more, so less thermal energy is needed for decomposition. [B1]",
                ],
                "Higher charge density of Mg²⁺ polarises CO₃²⁻ more strongly, weakening C–O bond",
                "Keywords required: charge density, polarising power, distort electron cloud, weaken C–O bond."
            ),
        ],
    },
    {
        "id": "S09", "pillar": "organic", "title": "Core Organic Mechanisms (FRS, EA, ES, SN1/SN2, NA)",
        "tagline": "Every mechanism mark depends on exact curly arrows (full-headed for 2e⁻, half-headed for 1e⁻), dipoles (δ+/δ−), slow/fast labels, and intermediate charges.",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["11.3 Organic Mechanisms", "11.4–11.7 Core Functional Groups"],
        "trigger_cues": [
            "'Outline the mechanism for the reaction of...' (alkane + Br₂/UV, alkene + HBr, benzene + HNO₃/H₂SO₄, R–X + OH⁻, aldehyde + HCN/trace NaOH).",
            "Explain major/minor product (Markovnikov) or stereochemical outcome (racemic vs inversion).",
        ],
        "step_by_step": [
            "Step 1 — Identify mechanism class by substrate: Alkane → FRS; Alkene → EA; Arene → ES; 1° RX → SN2 (1-step inversion); 3° RX → SN1 (2-step planar carbocation, racemic); Aldehyde/Ketone + HCN → NA (CN⁻ attacks δ+ C=O).",
            "Step 2 — Draw curly arrows strictly starting from a lone pair or covalent bond and pointing precisely to the receiving atom (or forming bond).",
            "Step 3 — Label 'slow' on the rate-determining step, show all formal charges, dipoles (δ+/δ−), and lone pairs on nucleophiles.",
            "Step 4 — For ES of benzene: show electrophile generation (e.g. NO₂⁺), draw the horseshoe-shaped carbocation covering 5 carbons with '+' inside, then H⁺ loss restoring aromaticity.",
        ],
        "mark_scheme_rules": [
            "In Free Radical Substitution (FRS), draw HALF-HEADED (fishhook) arrows and explicitly label Initiation, Propagation, Termination.",
            "In SN2, show the pentavalent transition state inside square brackets with dashed partial C⋯OH and C⋯X bonds and overall '−' charge.",
        ],
        "common_traps": [
            "Starting a curly arrow from a '+' charge instead of a bond or lone pair!",
            "Forgetting trace NaOH/NaCN catalyst in Nucleophilic Addition of HCN (needed to generate strong nucleophile :CN⁻).",
        ],
        "examples": [
            make_example(
                "S09-E1", "A-Level 2023 P2 Q5", "A-Level", 2023, "P2", 5, "Halogen Derivatives", 4,
                "Outline the SN1 mechanism for the hydrolysis of 2-bromo-2-methylpropane with aqueous NaOH, and explain why an optically active 3° halogenoalkane gives a racemic mixture.",
                [
                    "Step 1 (slow): Heterolytic fission of C(δ+)–Br(δ−) bond (arrow from C–Br bond to Br) forming trigonal planar (CH₃)₃C⁺ carbocation + Br⁻. [M1 M1]",
                    "Step 2 (fast): Lone pair on :OH⁻ attacks the planar carbocation to form (CH₃)₃COH. [M1]",
                    "Because the carbocation intermediate is trigonal planar, :OH⁻ attacks equally from above and below the plane → 50:50 racemic mixture (optically inactive). [B1]",
                ],
                "2-step SN1 via trigonal planar carbocation → racemic mixture",
                "Always label 'slow' on C–Br cleavage and 'fast' on nucleophilic attack.",
                diagram_id="chem_sn1_sn2_profile"
            ),
            make_example(
                "S09-E2", "HCI 2025 Prelim P3 Q3", "HCI", 2025, "P3", 3, "Carbonyl Compounds", 4,
                "Outline the nucleophilic addition mechanism of propanal with HCN and trace NaCN.",
                [
                    "Step 1 (slow): Lone pair on :CN⁻ attacks δ+ carbonyl carbon of CH₃CH₂C(δ+)=O(δ−); π-bond electrons shift onto O to form tetrahedral alkoxide intermediate CH₃CH₂CH(CN)O⁻. [M1 M1]",
                    "Step 2 (fast): Lone pair on O⁻ abstracts H⁺ from H–CN (bond breaks to CN⁻) forming 2-hydroxybutanenitrile + regenerated :CN⁻ catalyst. [M1 A1]",
                ],
                "2-step nucleophilic addition forming racemic 2-hydroxybutanenitrile",
                "Note: propanal has a trigonal planar C=O, so CN⁻ attacks equally from both faces giving a racemic mixture!"
            ),
        ],
    },
    {
        "id": "S10", "pillar": "organic", "title": "Acidity, Basicity & Electronic Effects (Inductive vs Resonance)",
        "tagline": "Judge acidity by conjugate-base anion stability (dispersal of − charge); judge basicity by availability of the nitrogen lone pair to accept H⁺.",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["11.6 Hydroxy", "11.8 Carboxylic Acids", "11.9 Nitrogen Compounds"],
        "trigger_cues": [
            "Compare acidity of carboxylic acid > phenol > water > ethanol, or substituted benzoic acids/phenols.",
            "Compare basicity of aliphatic amine > NH₃ > phenylamine > amide, or draw amino acid species at pH 2, pI, pH 12.",
        ],
        "step_by_step": [
            "Step 1 — Acidity template: compare stability of conjugate base R–O⁻. Electron-withdrawing groups (–Cl, –NO₂) or π-delocalisation disperse negative charge → stabilise anion → stronger acid.",
            "Step 2 — Carboxylic acid > Phenol > H₂O > Ethanol: RCOO⁻ delocalises − over TWO electronegative O atoms; phenoxide delocalises − into benzene ring; ethoxide has electron-donating alkyl group intensifying − charge.",
            "Step 3 — Basicity template: compare availability of N lone pair. Alkyl groups donate e⁻ inductively (more available); in phenylamine/amides, N lone pair delocalises into benzene ring / C=O π-system (less available → amides are neutral!).",
            "Step 4 — Amino acids: at low pH (< pI) fully protonated (+); at pI zwitterion (0); at high pH (> pI) fully deprotonated (−).",
        ],
        "mark_scheme_rules": [
            "Specify 'lone pair on N atom is delocalised into the benzene ring / C=O π-electron cloud, making it LESS AVAILABLE to accept a proton (H⁺)'.",
            "Never confuse 'charge is delocalised' with 'electron-donating alkyl group intensifies negative charge on O⁻'.",
        ],
        "common_traps": [
            "Claiming phenol is more acidic than ethanoic acid (pKa: RCOOH ~4.8, phenol ~10, H₂O ~15.7, EtOH ~16).",
            "Forgetting that amides are NEUTRAL (do not react with dilute HCl at room temperature!).",
        ],
        "examples": [
            make_example(
                "S10-E1", "A-Level 2024 P2 Q4", "A-Level", 2024, "P2", 4, "Hydroxy Compounds", 3,
                "Arrange ethanol, water, and phenol in order of increasing acidity and explain your answer.",
                [
                    "Order of increasing acidity: ethanol < water < phenol. [B1]",
                    "In phenoxide (C₆H₅O⁻), the lone pair on O delocalises into the benzene π-ring, dispersing the negative charge and stabilising the anion ⇒ phenol dissociates most readily. [B1]",
                    "In ethoxide (CH₃CH₂O⁻), the electron-donating ethyl group intensifies the negative charge on O, destabilising the anion relative to OH⁻ ⇒ ethanol is weakest. [B1]",
                ],
                "Ethanol < Water < Phenol",
                "Always frame acidity in terms of stability of the CONJUGATE BASE (anion)."
            ),
            make_example(
                "S10-E2", "VJC 2024 Prelim P3 Q4", "VJC", 2024, "P3", 4, "Nitrogen Compounds", 3,
                "Explain why ethylamine is a stronger base than phenylamine, while ethanamide is neutral.",
                [
                    "In ethylamine, the electron-donating ethyl group increases electron density on N, making the N lone pair more available to accept H⁺. [B1]",
                    "In phenylamine, the N lone pair delocalises into the benzene ring π-system, reducing its availability to accept H⁺. [B1]",
                    "In ethanamide, the N lone pair delocalises extensively into the strongly electronegative C=O group, making it unavailable to accept H⁺ (neutral). [B1]",
                ],
                "Ethylamine > Phenylamine > Ethanamide (neutral)",
                "Use the exact phrase 'availability of the lone pair on the nitrogen atom to accept a proton'."
            ),
        ],
    },
    {
        "id": "S11", "pillar": "organic", "title": "Distinguishing Chemical Tests & Positive/Negative Observations",
        "tagline": "State exact reagents + conditions (heat/warm/r.t.), give BOTH the positive observation AND the negative observation ('no visible change') for the second compound.",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["11.4–11.9 Functional Group Tests"],
        "trigger_cues": [
            "'Suggest a simple chemical test to distinguish between compound X and compound Y.'",
            "Identifying CH₃CO– / CH₃CH(OH)– (iodoform), aldehyde vs ketone (Tollens'/Fehling's), phenol (FeCl₃ / Br₂(aq)), or R–Cl vs Ar–Cl (AgNO₃).",
        ],
        "step_by_step": [
            "Step 1 — Pick the cleanest, single-step visual test that reacts with ONE compound and gives NO reaction with the other.",
            "Step 2 — Memorise the Big 8: (1) C=C: Br₂(aq)/CCl₄ decolourises; (2) Aldehyde/Ketone: 2,4-DNPH orange ppt; (3) Aldehyde only: Tollens' silver mirror (aliphatic also gives Fehling's brick-red ppt); (4) CH₃CO– / CH₃CH(OH)–: I₂(aq), NaOH(aq), warm → pale yellow ppt CHI₃; (5) Phenol: neutral FeCl₃(aq) violet complex OR Br₂(aq) white ppt; (6) RCOOH: Na₂CO₃(aq) effervescence (CO₂ gives white ppt with limewater); (7) R–X: NaOH(aq) heat, acidify HNO₃, AgNO₃(aq) → AgCl white / AgBr cream / AgI yellow ppt; (8) 1°/2° alcohol: K₂Cr₂O₇/H₂SO₄ heat → orange to green.",
            "Step 3 — Write BOTH observations explicitly: 'Compound A gives [observation]; Compound B gives no [observation] / remains [initial colour].'",
        ],
        "mark_scheme_rules": [
            "For AgNO₃ halide test after NaOH(aq) hydrolysis, you MUST include 'acidify with excess dilute HNO₃' (to prevent Ag₂O brown ppt!).",
            "Always state 'warm' for Tollens', Fehling's, and iodoform tests.",
        ],
        "common_traps": [
            "Using Fehling's solution to test benzaldehyde (aromatic aldehydes do NOT react with Fehling's—use Tollens'!).",
            "Omitting the negative observation for the second compound (costs 1 full mark).",
        ],
        "examples": [
            make_example(
                "S11-E1", "RI 2024 Prelim P2 Q5", "RI", 2024, "P2", 5, "Carbonyl Compounds", 2,
                "State a simple chemical test to distinguish between pentan-2-one and pentan-3-one, stating the observations for each.",
                [
                    "Reagent & condition: Add aqueous I₂ and aqueous NaOH, and warm (iodoform test). [B1]",
                    "Observations: Pentan-2-one (contains CH₃CO–) forms a pale yellow precipitate of CHI₃; pentan-3-one gives no pale yellow precipitate. [B1]",
                ],
                "Warm I₂(aq) + NaOH(aq): pentan-2-one → pale yellow ppt; pentan-3-one → no ppt",
                "Both are ketones so 2,4-DNPH fails (both orange ppt) and Tollens' fails (both negative) — iodoform is uniquely selective!"
            ),
            make_example(
                "S11-E2", "DHS 2025 Prelim P2 Q4", "DHS", 2025, "P2", 4, "Halogen Derivatives", 2,
                "Describe a chemical test to distinguish between chloroethane and chlorobenzene.",
                [
                    "Reagent & condition: Heat with NaOH(aq), cool, acidify with excess dilute HNO₃(aq), then add AgNO₃(aq). [B1]",
                    "Observations: Chloroethane forms a white precipitate (AgCl); chlorobenzene gives no white precipitate (C–Cl has partial double bond character). [B1]",
                ],
                "NaOH(aq) heat → excess HNO₃ → AgNO₃(aq): chloroethane gives white ppt; chlorobenzene gives no ppt",
                "Skipping the HNO₃ acidification step forfeits the reagent mark because OH⁻ precipitates brown Ag₂O."
            ),
        ],
    },
    {
        "id": "S12", "pillar": "organic", "title": "Stereoisomerism, Chiral Centres & Hybridisation Counting",
        "tagline": "Count stereoisomers systematically via 2ⁿ (subtracting meso symmetries!), verify BOTH cis-trans conditions, and match sp³/sp²/sp to 4/3/2 σ-domains.",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["11.1 Introduction", "11.2 Isomerism"],
        "trigger_cues": [
            "'State the total number of stereoisomers of compound X' or 'Draw the pair of enantiomers in 3D wedge-dash form.'",
            "State hybridisation and bond angles of labelled carbons in a complex drug/biomolecule.",
        ],
        "step_by_step": [
            "Step 1 — Chiral centre check: carbon bonded to 4 DIFFERENT groups (never double-bonded C, never –CH₂– or –CH₃!).",
            "Step 2 — Cis-trans check: restricted rotation (C=C or ring) AND each C of the C=C bonded to two DIFFERENT groups.",
            "Step 3 — Total stereoisomers = 2^(chiral + cis-trans), minus any internal plane-of-symmetry meso duplicates!",
            "Step 4 — Hybridisation: 4 σ-bonds (0 π) → sp³ (109.5°); 3 σ-bonds (1 π) → sp² (120°); 2 σ-bonds (2 π) → sp (180°).",
        ],
        "mark_scheme_rules": [
            "When drawing 3D enantiomers, show a dashed mirror plane, exact wedge/dash bonds, and connect bonds directly to the bonded atom (e.g. HO–C, not OH–C on the left).",
        ],
        "common_traps": [
            "Counting a C=C in a small ring (≤ 7 carbons) as showing cis-trans isomerism (trans-cyclohexene is too strained!).",
            "Missing an internal plane of symmetry in symmetrical diols like tartaric acid (3 stereoisomers, NOT 4!).",
        ],
        "examples": [
            make_example(
                "S12-E1", "NYJC 2025 Prelim P1 Q20", "NYJC", 2025, "P1", 20, "Organic Intro & Isomerism", 1,
                "How many stereoisomers exist for CH₃CH=CHCH(OH)CH₃?",
                [
                    "C2=C3 has two different groups on C2 (H, CH₃) and on C3 (H, CH(OH)CH₃) → 1 cis-trans unit. [B1]",
                    "C4 is bonded to H, OH, CH₃, and –CH=CHCH₃ (4 different groups) → 1 chiral centre. No internal symmetry ⇒ 2^(1+1) = 4 stereoisomers. [A1]",
                ],
                "4 stereoisomers",
                "Always check BOTH C=C units AND chiral centres in the same molecule!"
            ),
            make_example(
                "S12-E2", "SAJC 2024 Prelim P2 Q5", "SAJC", 2024, "P2", 5, "Organic Intro & Isomerism", 2,
                "State the hybridisation and bond angle around the nitrile carbon in CH₃C≡N and the carbonyl carbon in CH₃CHO.",
                [
                    "In CH₃C≡N, the nitrile C has 2 σ-bonds and 2 π-bonds ⇒ sp hybridised, linear (180°). [B1]",
                    "In CH₃CHO, the carbonyl C has 3 σ-bonds and 1 π-bond ⇒ sp² hybridised, trigonal planar (120°). [B1]",
                ],
                "–C≡N: sp (180°); –CHO: sp² (120°)",
                "Count σ-bonds + lone pairs to determine hybridisation instantly."
            ),
        ],
    },
    {
        "id": "S13", "pillar": "synthesis", "title": "Organic Structure Elucidation (DBE + Clue-to-Fragment Matrix)",
        "tagline": "Compute Degree of Unsaturation (DBE) first to spot benzene rings immediately, then map every reagent clue to a structural fragment before assembling.",
        "papers": ["P2", "P3"], "notes_chapters": ["11.4–11.9 Cross-Topic Organic Elucidation"],
        "trigger_cues": [
            "'Compound A, C₉H₁₀O₂, reacts with...' — deduce structures of A, B, C, D and explain every reaction.",
            "Hot acidified KMnO₄ oxidative cleavage giving CO₂ + ketone + carboxylic acid.",
        ],
        "step_by_step": [
            "Step 1 — Calculate DBE = C + 1 − (H + X − N)/2. DBE ≥ 4 with high C:H ratio strongly signals a benzene ring (DBE = 4).",
            "Step 2 — Build a 2-column deduction table: [Experimental Clue] → [Reaction Type + Functional Group Deduced].",
            "Step 3 — Decode hot acidified KMnO₄ cleavage products backwards: CO₂ ← =CH₂; RCOOH ← =CHR; R₂C=O ← =CR₂; benzoic acid ← alkylbenzene side-chain.",
            "Step 4 — Assemble fragments, then verify EVERY molecular formula, chiral centre, and reaction observation against your proposed structure!",
        ],
        "mark_scheme_rules": [
            "In 'explain the reactions' elucidation questions, name BOTH the type of reaction (e.g. alkaline hydrolysis, electrophilic substitution) AND the functional group present.",
            "Draw unambiguous structural/skeletal formulae matching the exact molecular formula given.",
        ],
        "common_traps": [
            "Forgetting that NaOH(aq) reacts with BOTH –COOH and phenolic –OH, whereas Na₂CO₃(aq) reacts ONLY with –COOH!",
            "Overlooking that CO₂ from hot KMnO₄ can come from either terminal =CH₂ OR ethanedioic acid (HOOC–COOH) oxidation.",
        ],
        "examples": [
            make_example(
                "S13-E1", "A-Level 2023 P3 Q5", "A-Level", 2023, "P3", 5, "Hydrocarbons", 5,
                "Alkene X (C₆H₁₂) undergoes oxidative cleavage with hot acidified KMnO₄ to yield propanone (CH₃COCH₃) and propanoic acid (CH₃CH₂COOH) as the only organic products. Deduce the structure of X and state whether it exhibits cis-trans isomerism.",
                [
                    "C₆H₁₂ has DBE = 6 + 1 − 6 = 1 (one C=C double bond, acyclic). [B1]",
                    "Propanone (CH₃)₂C=O comes from (CH₃)₂C= fragment; propanoic acid CH₃CH₂COOH comes from =CHCH₂CH₃ fragment. [M1 M1]",
                    "Join fragments: X is (CH₃)₂C=CHCH₂CH₃ (2-methylpent-2-ene). [A1]",
                    "Since C2 carries two identical –CH₃ groups, X does NOT exhibit cis-trans isomerism. [B1]",
                ],
                "X = (CH₃)₂C=CHCH₂CH₃ (2-methylpent-2-ene); no cis-trans isomerism",
                "Verify total carbons: 3 + 3 = 6 carbons, formula C₆H₁₂ — exact match!"
            ),
            make_example(
                "S13-E2", "RI 2025 Prelim P3 Q4", "RI", 2025, "P3", 4, "Carboxylic Acids & Derivatives", 5,
                "Compound P (C₈H₈O₂) is insoluble in Na₂CO₃(aq) but dissolves in hot NaOH(aq). Acidification of the cooled mixture yields phenol (C₆H₅OH) and ethanoic acid (CH₃COOH). Deduce P and explain all observations.",
                [
                    "DBE = 8 + 1 − 4 = 5 (benzene ring = 4 + one C=O = 1). [B1]",
                    "Insoluble in Na₂CO₃(aq) ⇒ no –COOH group. [B1]",
                    "Alkaline hydrolysis with hot NaOH(aq) followed by acidification gives phenol + ethanoic acid ⇒ P is an ester (phenyl ethanoate, CH₃COOC₆H₅). [M1 A1]",
                    "Note: phenyl ethanoate is synthesised from CH₃COCl + phenol (NOT directly from CH₃COOH + phenol). [B1]",
                ],
                "P = CH₃COOC₆H₅ (phenyl ethanoate)",
                "Hot NaOH(aq) converts both products to phenoxide and ethanoate salts, which are protonated upon acidification."
            ),
        ],
    },
    {
        "id": "S14", "pillar": "synthesis", "title": "Multi-Step Organic Synthesis & Directing-Group Routing",
        "tagline": "Work retrosynthetically from target to starting material; check carbon-chain length change (+1C → KCN / HCN) and benzene directing order FIRST!",
        "papers": ["P2", "P3"], "notes_chapters": ["11.4–11.9 Organic Synthesis"],
        "trigger_cues": [
            "'Suggest a 3-step synthesis of [target] from [starting material], stating all reagents, conditions, and intermediates.'",
            "Disubstituted benzene synthesis where order of nitration/bromination/oxidation determines 2,4- vs 3-isomer.",
        ],
        "step_by_step": [
            "Step 1 — Count carbons! +1 carbon? Route through R–Br + KCN (ethanolic, heat) → R–CN (then H⁺/heat → RCOOH or LiAlH₄ → RCH₂NH₂), OR carbonyl + HCN → cyanohydrin.",
            "Step 2 — For benzene derivatives, check directing effects: –CH₃, –OH, –NH₂, –Cl are 2,4-directing; –NO₂, –COOH, –CHO, –CN are 3-directing. Sequence steps so the existing group directs the incoming electrophile to the RIGHT position!",
            "Step 3 — Protect/avoid unwanted side reactions: e.g. use NaBH₄ (selective for C=O, spares C=C and –COOR) vs LiAlH₄ (reduces almost everything except C=C!).",
            "Step 4 — Write exact reagents, solvent, and temperature for EVERY arrow (e.g. 'conc. HNO₃, conc. H₂SO₄, 55 °C').",
        ],
        "mark_scheme_rules": [
            "Never use H₂/Ni when you need to preserve a C=C or benzene ring while reducing a ketone—use NaBH₄ in ethanol/water!",
            "Do NOT oxidise –CH₃ to –COOH BEFORE nitrating if you want the 4-nitro isomer (nitrate methylbenzene FIRST, then oxidise!).",
        ],
        "common_traps": [
            "Forgetting 'ethanolic' for KCN/NaOH elimination or 'dry ether' for LiAlH₄.",
            "Attempting direct esterification of phenol + RCOOH (must convert RCOOH → RCOCl with SOCl₂/PCl₅ first!).",
        ],
        "examples": [
            make_example(
                "S14-E1", "A-Level 2024 P3 Q4", "A-Level", 2024, "P3", 4, "Hydrocarbons", 4,
                "Outline a 2-step synthesis of 3-nitrobenzoic acid from methylbenzene, vs 4-nitrobenzoic acid from methylbenzene.",
                [
                    "For 3-nitrobenzoic acid: Step 1: Hot acidified KMnO₄ (reflux) oxidises –CH₃ → –COOH (3-directing!). [M1]",
                    "Step 2: Conc. HNO₃, conc. H₂SO₄, heat (reflux) nitrates benzoic acid at the 3-position → 3-nitrobenzoic acid. [A1]",
                    "For 4-nitrobenzoic acid: REVERSE the order! Step 1: Conc. HNO₃, conc. H₂SO₄, 30 °C nitrates methylbenzene (–CH₃ is 2,4-directing) → 4-nitromethylbenzene (separate isomer). [M1]",
                    "Step 2: Hot acidified KMnO₄ (reflux) oxidises –CH₃ → –COOH → 4-nitrobenzoic acid. [A1]",
                ],
                "3-isomer: Oxidise → Nitrate; 4-isomer: Nitrate → Oxidise",
                "Controlling substituent order is the single highest-yield synthesis trick in H2 Chemistry."
            ),
            make_example(
                "S14-E2", "HCI 2024 Prelim P3 Q5", "HCI", 2024, "P3", 5, "Halogen Derivatives", 3,
                "Suggest a 2-step synthesis of propanoic acid (CH₃CH₂COOH) from bromoethane (CH₃CH₂Br).",
                [
                    "Notice carbon chain increases by +1 (2C → 3C) ⇒ use nitrile intermediate! [B1]",
                    "Step 1: CH₃CH₂Br + KCN in ethanol, heat under reflux → CH₃CH₂CN (propanenitrile). [M1]",
                    "Step 2: CH₃CH₂CN + dilute H₂SO₄(aq), heat under reflux → CH₃CH₂COOH. [A1]",
                ],
                "Step 1: ethanolic KCN, heat; Step 2: dilute H₂SO₄(aq), heat under reflux",
                "Never write 'aqueous KCN' (OH⁻ would cause hydrolysis to ethanol instead of substitution!)."
            ),
        ],
    },
    {
        "id": "S15", "pillar": "synthesis", "title": "Acyl Derivative Reactivity, Hydrolysis & Peptide Cleavage",
        "tagline": "Rank C–Cl hydrolysis speed (Acyl > Alkyl > Aryl) by δ+ on C and p–π overlap; hydrolyse esters/amides/peptides cleanly into exact acidic vs alkaline salt forms.",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["11.8 Carboxylic Acids & Derivatives", "11.9 Nitrogen Compounds"],
        "trigger_cues": [
            "Explain relative ease of hydrolysis of ethanoyl chloride, chloroethane, and chlorobenzene.",
            "Draw products of acid vs alkaline hydrolysis of an ester, amide, or tripeptide.",
        ],
        "step_by_step": [
            "Step 1 — C–Cl hydrolysis ranking: Acyl chloride (most rapid: C bonded to two electronegative atoms O & Cl → very δ+ C, sp² less sterically hindered) > Alkyl chloride (moderate: polar C–Cl) > Aryl chloride (inert: Cl lone pair delocalises into benzene ring → partial double bond character + ring repels nucleophile).",
            "Step 2 — Acid hydrolysis (H₂SO₄/HCl, heat): esters → RCOOH + R'OH; amides/peptides → RCOOH + R'NH₃⁺ (protonated amine!).",
            "Step 3 — Alkaline hydrolysis (NaOH(aq), heat): esters → RCOO⁻Na⁺ + R'OH (phenols become ArO⁻Na⁺!); amides/peptides → RCOO⁻Na⁺ + R'NH₂ (neutral amine!).",
        ],
        "mark_scheme_rules": [
            "ALWAYS check the pH of the hydrolysis medium and protonate/deprotonate EVERY acidic (–COOH, ArOH) and basic (–NH₂) group accordingly!",
        ],
        "common_traps": [
            "Drawing neutral –COOH in alkaline hydrolysis or neutral –NH₂ in acid hydrolysis (loses 1 mark every time!).",
            "Forgetting that phenolic –OH is also deprotonated to –O⁻ in NaOH(aq).",
        ],
        "examples": [
            make_example(
                "S15-E1", "A-Level 2022 P2 Q6", "A-Level", 2022, "P2", 6, "Carboxylic Acids & Derivatives", 3,
                "Explain why ethanoyl chloride hydrolyses violently with cold water, chloroethane requires heating with NaOH(aq), and chlorobenzene does not hydrolyse under either condition.",
                [
                    "Ethanoyl chloride: carbonyl C is bonded to two highly electronegative atoms (O and Cl), making it strongly δ+ and trigonal planar (less sterically hindered) ⇒ rapid nucleophilic attack by H₂O. [B1]",
                    "Chloroethane: C is bonded to only one electronegative Cl atom (less δ+ than acyl C) ⇒ slower SN2 hydrolysis requiring OH⁻ and heat. [B1]",
                    "Chlorobenzene: lone pair on Cl delocalises into the benzene ring, giving the C–Cl bond partial double bond character (stronger) and electron-rich ring repels nucleophiles ⇒ inert. [B1]",
                ],
                "Acyl chloride > Alkyl chloride > Aryl chloride",
                "All 3 structural reasons (strongly δ+ C, single δ+ C, partial double bond character) are required for full marks."
            ),
            make_example(
                "S15-E2", "EJC 2025 Prelim P2 Q5", "EJC", 2025, "P2", 5, "Nitrogen Compounds", 3,
                "Draw the organic products formed when the dipeptide H₂N–CH(CH₃)–CONH–CH₂–COOH is heated under reflux with (a) excess HCl(aq) and (b) excess NaOH(aq).",
                [
                    "Hydrolysis cleaves the peptide (–CONH–) bond into alanine and glycine. [M1]",
                    "(a) In excess HCl(aq) (acidic): both amine groups are protonated ⇒ H₃N⁺–CH(CH₃)–COOH and H₃N⁺–CH₂–COOH. [A1]",
                    "(b) In excess NaOH(aq) (alkaline): both acid groups are deprotonated ⇒ H₂N–CH(CH₃)–COO⁻ and H₂N–CH₂–COO⁻. [A1]",
                ],
                "(a) +H₃N–CH(CH₃)–COOH & +H₃N–CH₂–COOH; (b) H₂N–CH(CH₃)–COO⁻ & H₂N–CH₂–COO⁻",
                "Never draw the zwitterion form in strongly acidic or strongly alkaline hydrolysis!"
            ),
        ],
    },
    {
        "id": "S16", "pillar": "synthesis", "title": "Polymers: Addition vs Condensation, Monomers & Recycling (9476)",
        "tagline": "Inspect the polymer backbone FIRST: all-carbon chain → Addition polymer (break C–C to restore C=C); ester/amide links in backbone → Condensation polymer (biodegradable via hydrolysis).",
        "papers": ["P1", "P2", "P3"], "notes_chapters": ["11.10 Polymers (9476 Syllabus)"],
        "trigger_cues": [
            "Given a polymer repeat unit, deduce the monomer(s) and type of polymerisation (addition vs condensation).",
            "Compare biodegradability, intermolecular forces (e.g. Kevlar/Nylon H-bonds vs LDPE/HDPE), and mechanical vs chemical recycling.",
        ],
        "step_by_step": [
            "Step 1 — Backbone check: purely –C–C– backbone ⇒ Addition polymer (collapse 2 adjacent backbone carbons back into C=C). Contains –COO– (polyester) or –CONH– (polyamide) ⇒ Condensation polymer (cleave C–O or C–N and restore H₂O/HCl!).",
            "Step 2 — Properties via IMFs: HDPE (unbranched, close packing → stronger id–id, higher m.p.) vs LDPE (branched); Nylon/Kevlar (extensive intermolecular H-bonds between C=O and N–H → high tensile strength).",
            "Step 3 — Biodegradability: polyesters and polyamides have polar C–O / C–N links susceptible to acid/base/enzymatic hydrolysis; poly(alkenes) have strong non-polar C–C / C–H bonds ⇒ non-biodegradable.",
            "Step 4 — Recycling (9476): mechanical recycling (melt & remould thermoplastics; degrades chain length) vs chemical recycling (depolymerise back to monomers/feedstock).",
        ],
        "mark_scheme_rules": [
            "When drawing a polymer repeat unit, ALWAYS include the trailing extension bonds passing through the square brackets with subscript 'n'.",
            "Name the exact small molecule eliminated in condensation polymerisation (H₂O for diacid + diol/diamine; HCl for diacyl chloride).",
        ],
        "common_traps": [
            "Drawing an extra C atom or missing a trailing bond on a repeat unit.",
            "Claiming addition polymers like poly(ethene) are biodegradable via hydrolysis.",
        ],
        "examples": [
            make_example(
                "S16-E1", "RI 2026 Prelim P2 Q6", "RI", 2026, "P2", 6, "Polymers", 3,
                "Nylon-6,6 is made from hexane-1,6-diamine and hexanedioic acid. Draw one repeat unit of Nylon-6,6, state the type of polymerisation, and explain why it is biodegradable.",
                [
                    "Type: Condensation polymerisation (eliminating H₂O). [B1]",
                    "Repeat unit: –[NH–(CH₂)₆–NH–CO–(CH₂)₄–CO]– (with trailing bonds outside brackets). [B1]",
                    "Biodegradability: Contains polar amide (–CONH–) linkages that can undergo hydrolysis (by acids, alkalis, or enzymes) into smaller soluble monomers. [B1]",
                ],
                "–[NH(CH₂)₆NHCO(CH₂)₄CO]–; condensation; amide links undergo hydrolysis",
                "High-priority 2026 Syllabus 9476 addition — always link biodegradability directly to hydrolysis of ester/amide bonds."
            ),
            make_example(
                "S16-E2", "HCI 2026 Prelim P1 Q28", "HCI", 2026, "P1", 28, "Polymers", 1,
                "Which statement correctly explains why Kevlar has much higher tensile strength than poly(ethene)?",
                [
                    "Kevlar chains are rigid (para-substituted benzene rings) and pack closely, forming extensive intermolecular hydrogen bonds between –NH– and –C=O groups, whereas poly(ethene) only has weaker id–id interactions. [B1]",
                ],
                "Extensive intermolecular hydrogen bonding between rigid polyamide chains",
                "Connect polymer mechanical strength back to the exact Chemical Bonding IMF vocabulary!"
            ),
        ],
    },
]


STRATEGY_PAPERS = {spec["id"]: set(spec["papers"]) for spec in STRATEGIES_SPEC}


def classify_question_strategies(text: str, paper: str, topic_id: int | None = None):
    """Classify a question into paper-scoped strategies (zero paper-scope leakage)."""
    scores = {}
    for sid, rxs in COMPILED_PATTERNS.items():
        if paper not in STRATEGY_PAPERS[sid]:
            continue
        hits = sum(1 for rx in rxs if rx.search(text))
        if hits > 0:
            scores[sid] = hits
    if scores:
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        return ranked[0][0], [sid for sid, _ in ranked[:2]], False
    fb = TOPIC_FALLBACK_STRATEGY.get(topic_id, "S01")
    if paper not in STRATEGY_PAPERS[fb]:
        fb = "S01"
    return fb, [fb], True


def resolve_example_files(manifest: list, school: str, year: int, paper: str):
    """Resolve real downloaded QP and Ans rel_paths from manifest.json."""
    ok = [
        m for m in manifest
        if m.get("status") == "ok"
        and m["school"] == school
        and m["year"] == year
        and m["paper"] in (paper, "P1-3", "Combined")
        and (PAPERS_DIR / m["rel_path"]).is_file()
    ]
    if not ok:
        ok = [
            m for m in manifest
            if m.get("status") == "ok"
            and m["school"] == school
            and m["paper"] in (paper, "P1-3", "Combined")
            and (PAPERS_DIR / m["rel_path"]).is_file()
        ]
    qp_pref = [m for m in ok if m["kind"] == "QP"] + [m for m in ok if m["kind"] == "QP_Ans"] + ok
    ans_pref = [m for m in ok if m["kind"].startswith("Ans")] + [m for m in ok if m["kind"] == "QP_Ans"] + ok
    qp_rel = qp_pref[0]["rel_path"] if qp_pref else ""
    ans_rel = ans_pref[0]["rel_path"] if ans_pref else qp_rel
    return qp_rel, ans_rel


def main():
    with open(MANIFEST_PATH) as f:
        manifest = json.load(f)
    ok_by_rel = {m["rel_path"]: m for m in manifest if m.get("status") == "ok"}

    # Read canonical (school, year, paper) -> rel_path directly from analytics.json
    # so total_questions_scanned matches analytics.json total_questions 1-to-1.
    analytics_path = BASE_DIR / "web" / "src" / "data" / "analytics.json"
    analytics = json.loads(analytics_path.read_text(encoding="utf-8"))

    primary_counts = Counter()
    appear_counts = Counter()
    by_paper = {sid: Counter() for sid in STRATEGY_PATTERNS}
    by_source = {sid: Counter() for sid in STRATEGY_PATTERNS}
    topic_counts = {sid: Counter() for sid in STRATEGY_PATTERNS}

    total_scanned = 0
    direct_matched = 0
    canonical_slots = 0
    page_cache = {}

    for school, sobj in analytics["schools"].items():
        for pcode in ("P1", "P2", "P3"):
            for yr, yd in sorted(sobj["papers"][pcode]["by_year"].items()):
                rel = yd["rel_path"]
                it = ok_by_rel.get(rel)
                if not it:
                    continue
                canonical_slots += 1
                if rel not in page_cache:
                    pages = extract_pdf_pages(PAPERS_DIR / rel)
                    page_cache[rel] = split_combined_pages(pages, it["paper"])
                txt = page_cache[rel].get(pcode, "")
                qs = segment_questions(txt, pcode)
                for q in qs:
                    tid, _ = classify_question(q["text"], pcode)
                    if tid is None:
                        continue
                    total_scanned += 1
                    best_sid, actives, is_fb = classify_question_strategies(q["text"], pcode, tid)
                    if not is_fb:
                        direct_matched += 1
                    primary_counts[best_sid] += 1
                    for sid in actives:
                        appear_counts[sid] += 1
                        by_paper[sid][pcode] += 1
                        by_source[sid]["alevel" if school == "A-Level" else "jc"] += 1
                        topic_counts[sid][TOPIC_BY_ID[tid]["name"]] += 1

    strategies_out = []
    unique_schools = set()
    for spec in STRATEGIES_SPEC:
        sid = spec["id"]
        pil = PILLAR_BY_ID[spec["pillar"]]
        resolved_examples = []
        for ex in spec["examples"]:
            unique_schools.add(ex["school"])
            qp_rel, ans_rel = resolve_example_files(manifest, ex["school"], ex["year"], ex["paper"])
            resolved_examples.append({**ex, "qp_file": qp_rel, "ans_file": ans_rel})
        top_t = [
            {"name": nm, "count": cnt}
            for nm, cnt in topic_counts[sid].most_common(3)
        ]
        strategies_out.append(
            {
                **spec,
                "examples": resolved_examples,
                "pillar_name": pil["name"],
                "pillar_roman": pil["roman"],
                "pillar_color": pil["color"],
                "stats": {
                    "primary_count": primary_counts[sid],
                    "appearance_count": appear_counts[sid],
                    "share_pct": round((appear_counts[sid] / max(1, total_scanned)) * 100.0, 1),
                    "by_paper": {
                        "P1": by_paper[sid]["P1"],
                        "P2": by_paper[sid]["P2"],
                        "P3": by_paper[sid]["P3"],
                    },
                    "by_source": {"alevel": by_source[sid]["alevel"], "jc": by_source[sid]["jc"]},
                    "top_topics": top_t,
                },
            }
        )

    out = {
        "meta": {
            "total_strategies": len(strategies_out),
            "total_examples": sum(len(s["examples"]) for s in strategies_out),
            "total_questions_scanned": total_scanned,
            "direct_match_pct": round((direct_matched / max(1, total_scanned)) * 100.0, 1),
            "canonical_exam_sets": canonical_slots,
            "notes_chapters_mined": 20,
            "unique_example_schools": len(unique_schools),
            "note": "Empirical strategy census scanned across all canonical H2 Chemistry (9729 & 9476) Paper 1, Paper 2 & Paper 3 exam questions (2021–2025 A-Level & 2022–2026 JC prelims).",
        },
        "pillars": PILLARS,
        "strategies": strategies_out,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2))
    print(f"Wrote {OUT_JSON} ({OUT_JSON.stat().st_size/1024:.1f} KB): {total_scanned} Qs scanned, {out['meta']['direct_match_pct']}% direct match, {len(strategies_out)} strategies, {out['meta']['total_examples']} examples.")


if __name__ == "__main__":
    main()
