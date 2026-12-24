#!/usr/bin/env python3
"""
H2 Chemistry (9729 / 9476) PDF Extraction & Analytics Pipeline.
Reads all downloaded JC prelim and GCE A-Level PDFs from papers/manifest.json,
extracts text per paper (P1, P2, P3), segments questions, classifies them across
the 20 official H2 Chemistry syllabus topics, computes difficulty & closeness metrics
separately for Paper 1, Paper 2, and Paper 3, and outputs web/src/data/analytics.json.
"""
import concurrent.futures
import json
import math
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import fitz  # PyMuPDF

BASE_DIR = Path("/Users/abc/Desktop/Study & School/H2_Chemistry")
PAPERS_DIR = BASE_DIR / "papers"
MANIFEST_PATH = PAPERS_DIR / "manifest.json"
OUT_JSON = BASE_DIR / "web" / "src" / "data" / "analytics.json"

SCHOOL_NAMES = {
    "A-Level": "GCE A-Level (SEAB / Cambridge)",
    "ACJC": "Anglo-Chinese Junior College",
    "ASRJC": "Anderson Serangoon Junior College",
    "CJC": "Catholic Junior College",
    "DHS": "Dunman High School",
    "EJC": "Eunoia Junior College",
    "HCI": "Hwa Chong Institution",
    "JPJC": "Jurong Pioneer Junior College",
    "MI": "Millennia Institute",
    "NJC": "National Junior College",
    "NYJC": "Nanyang Junior College",
    "RI": "Raffles Institution",
    "RVHS": "River Valley High School",
    "SAJC": "St. Andrew's Junior College",
    "TJC": "Temasek Junior College",
    "TMJC": "Tampines Meridian Junior College",
    "VJC": "Victoria Junior College",
    "YIJC": "Yishun Innova Junior College",
}

SCHOOL_ORDER = [
    "A-Level",
    "RI", "HCI", "NYJC", "VJC", "EJC", "NJC", "DHS", "RVHS",
    "TJC", "ACJC", "SAJC", "ASRJC", "CJC", "TMJC", "JPJC", "YIJC", "MI",
]

THEMES = [
    {"id": "matter", "name": "Matter, Bonding & Stoichiometry", "color": "#BE5A33"},
    {"id": "physical", "name": "Physical & Aqueous Chemistry", "color": "#1F7A9E"},
    {"id": "inorganic", "name": "Inorganic & Transition Elements", "color": "#B08A2E"},
    {"id": "organic_core", "name": "Organic Core & Hydrocarbons", "color": "#5C8534"},
    {"id": "organic_fg", "name": "Functional Groups & Polymers", "color": "#8A5BA6"},
]

TOPICS = [
    {"id": 1, "code": "T01", "name": "Atomic Structure", "theme": "matter", "color": "#D97B54"},
    {"id": 2, "code": "T02", "name": "Chemical Bonding", "theme": "matter", "color": "#C96640"},
    {"id": 3, "code": "T03", "name": "The Gaseous State", "theme": "matter", "color": "#AE4F2B"},
    {"id": 4, "code": "T04", "name": "Mole Concept & Stoichiometry", "theme": "matter", "color": "#8F3D1E"},
    {"id": 5, "code": "T05", "name": "Chemical Energetics", "theme": "physical", "color": "#3494BA"},
    {"id": 6, "code": "T06", "name": "Reaction Kinetics", "theme": "physical", "color": "#2682A8"},
    {"id": 7, "code": "T07", "name": "Chemical Equilibria", "theme": "physical", "color": "#1F7A9E"},
    {"id": 8, "code": "T08", "name": "Acid-Base Equilibria", "theme": "physical", "color": "#186787"},
    {"id": 9, "code": "T09", "name": "Solubility Equilibria", "theme": "physical", "color": "#125470"},
    {"id": 10, "code": "T10", "name": "Electrochemistry", "theme": "physical", "color": "#0C4159"},
    {"id": 11, "code": "T11", "name": "The Periodic Table", "theme": "inorganic", "color": "#C99F38"},
    {"id": 12, "code": "T12", "name": "Transition Elements", "theme": "inorganic", "color": "#9C7922"},
    {"id": 13, "code": "T13", "name": "Organic Intro & Isomerism", "theme": "organic_core", "color": "#74A146"},
    {"id": 14, "code": "T14", "name": "Hydrocarbons", "theme": "organic_core", "color": "#5C8534"},
    {"id": 15, "code": "T15", "name": "Halogen Derivatives", "theme": "organic_core", "color": "#446624"},
    {"id": 16, "code": "T16", "name": "Hydroxy Compounds", "theme": "organic_fg", "color": "#A372C2"},
    {"id": 17, "code": "T17", "name": "Carbonyl Compounds", "theme": "organic_fg", "color": "#8A5BA6"},
    {"id": 18, "code": "T18", "name": "Carboxylic Acids & Derivatives", "theme": "organic_fg", "color": "#734691"},
    {"id": 19, "code": "T19", "name": "Nitrogen Compounds", "theme": "organic_fg", "color": "#5D337A"},
    {"id": 20, "code": "T20", "name": "Polymers", "theme": "organic_fg", "color": "#482361"},
]

TOPIC_BY_ID = {t["id"]: t for t in TOPICS}

# Weighted keyword/regex lexicon grounded in BOTH SEAB H2 Chemistry syllabuses (9729 & 9476)
TOPIC_PATTERNS = {
    1: [
        (r"\bionisation\s+energ(?:y|ies)\b|\bfirst\s+ionisation\b|\bsuccessive\s+ionisation\b", 6),
        (r"\belectronic\s+configuration\b|\bsubshell\b|\borbital(?:s)?\b|\bprincipal\s+quantum\b", 6),
        (r"\belectric\s+field\b.*\b(?:proton|neutron|electron|deflect)\b|\bangle\s+of\s+deflection\b", 6),
        (r"\b(?:1s2|2s2|2p6|3s2|3p6|3d\d|4s\d)\b|\bisotope(?:s)?\b|\bnucleon\s+number\b|\bproton\s+number\b", 5),
        (r"\beffective\s+nuclear\s+charge\b|\bshielding\s+effect\b|\bpaired\s+electron\b|\bunpaired\s+electron", 5),
    ],
    2: [
        (r"\bvsepr\b|\blone\s+pair(?:s)?\b|\bbond\s+pair(?:s)?\b|\bbond\s+angle(?:s)?\b", 6),
        (r"\bdot[- ]and[- ]cross\b|\bdative\s+(?:covalent\s+)?bond\b|\bco[- ]?ordinate\s+bond\b", 6),
        (r"\bhydrogen\s+bond(?:ing|s)?\b|\bpermanent\s+dipole\b|\binstantaneous\s+dipole\b|\bid[- ]id\b|\bpd[- ]pd\b|\bvan\s+der\s+waals\b", 6),
        (r"\b(?:trigonal\s+planar|trigonal\s+pyramidal|tetrahedral|octahedral|seesaw|square\s+planar|bent|t[- ]shaped|linear\s+shape)\b", 5),
        (r"\bgiant\s+(?:ionic|covalent|metallic)\b|\bsimple\s+(?:molecular|covalent)\b|\belectronegativity\b|\bpolar\s+bond\b|\bpolar\s+molecule\b", 5),
        (r"\bsigma\s+bond\b|\bpi\s+bond\b|\blattice\s+structure\b|\bintermolecular\s+forces?\b", 4),
    ],
    3: [
        (r"\bideal\s+gas(?:es)?\b|\bpv\s*=\s*nrt\b|\bgeneral\s+gas\s+equation\b|\bmolar\s+gas\s+constant\b", 6),
        (r"\bdalton'?s\s+law\b|\bpartial\s+pressure(?:s)?\b|\bmole\s+fraction\b", 6),
        (r"\bdeviat(?:e|es|ion)\s+from\s+ideal\b|\breal\s+gas(?:es)?\b|\bcompressibility\b|\bpv/rt\b", 6),
        (r"\bboyle'?s\s+law\b|\bcharles'?s\s+law\b|\bavogadro'?s\s+law\b|\bnegligible\s+volume\b|\bintermolecular\s+attraction", 5),
        (r"\b(?:kpa|atm|dm3|cm3)\b.*\b(?:kelvin|temperature|pressure)\b.*\b(?:gas|vapour)\b", 4),
    ],
    4: [
        (r"\bback\s+titration\b|\bredox\s+titration\b|\bvolumetric\s+analysis\b|\bstandard\s+solution\b", 6),
        (r"\boxidation\s+(?:number|state)\b|\bdisproportionation\b|\bcomproportionation\b|\bhalf[- ]equation\b", 6),
        (r"\bempirical\s+formula\b|\bmolecular\s+formula\b|\bpercentage\s+(?:purity|yield|by\s+mass)\b|\blimiting\s+reagent\b", 6),
        (r"\b(?:kmno4|mno4-|cr2o72-|s2o32-|thiosulfate|manganate\(vii\)|dichromate\(vi\))\b.*\b(?:titrat|mol|cm3|oxid)\b", 6),
        (r"\bavogadro\s+constant\b|\bstoichiometr(?:y|ic)\b|\bpipette\b|\bburette\b|\bvolumetric\s+flask\b", 4),
    ],
    5: [
        (r"\benthalpy\s+change\s+of\s+(?:formation|combustion|neutralisation|atomisation|solution|hydration|reaction)\b", 6),
        (r"\bborn[- ]haber\b|\blattice\s+energy\b|\bhess'?s\s+law\b|\benergy\s+cycle\b|\benergy\s+level\s+diagram\b", 6),
        (r"\bgibbs\s+free\s+energy\b|\bentropy\b|[Δ∆]\s*g\s*[°o⊖]?|[Δ∆]\s*s\s*[°o⊖]?|[Δ∆]\s*h\s*[°o⊖]?", 6),
        (r"\bbond\s+(?:dissociation\s+)?energ(?:y|ies)\b|\bcalorimet(?:ry|er)\b|\bm\s*c\s*[Δ∆]\s*t\b|\bspecific\s+heat\s+capacity\b", 6),
        (r"\belectron\s+affinity\b|\bspontaneous\b|\bthermodynamically\s+(?:feasible|spontaneous)\b|\bexothermic\b|\bendothermic\b", 5),
    ],
    6: [
        (r"\brate\s+equation\b|\brate\s+constant\b|\border\s+of\s+reaction\b|\bhalf[- ]life\b|\binitial\s+rate\b", 6),
        (r"\brate[- ]determining\s+step\b|\bactivation\s+energy\b|\bboltzmann\s+distribution\b|\bmaxwell[- ]boltzmann\b", 6),
        (r"\b(?:homogeneous|heterogeneous|auto)\s*catalys(?:is|t)\b|\benzyme[- ]catalysed\b|\bactive\s+site\b", 6),
        (r"\b(?:zero|first|second)[- ]order\b|\bpseudo[- ]first\b|\bt1/2\b|\bln\s*2\s*/\s*k\b|\bcollision\s+theory\b", 6),
        (r"\bfrequency\s+of\s+effective\s+collisions\b|\bconcentration[- ]time\b|\brate[- ]concentration\b|\biode?ine\s+clock\b", 5),
    ],
    7: [
        (r"\bchemical\s+equilibri(?:um|a)\b|\bdynamic\s+equilibrium\b|\ble\s+chatelier'?s?\b", 6),
        (r"\bequilibrium\s+constant\b|\bkc\b|\bkp\b|\bdegree\s+of\s+dissociation\b|\bice\s+table\b", 6),
        (r"\bposition\s+of\s+equilibrium\b|\bhaber\s+process\b|\bcontact\s+process\b|\breversible\s+reaction\b", 6),
        (r"\bforward\s+reaction\b.*\bbackward\s+reaction\b|\bpartial\s+pressure\b.*\bequilibrium\b", 5),
    ],
    8: [
        (r"\bbuffer\s+solution\b|\bmaximum\s+buffer\s+capacity\b|\bhenderson[- ]hasselbalch\b|\bocean\s+acidification\b", 6),
        (r"\bbr[oø]nsted[- ]lowry\b|\bconjugate\s+(?:acid|base)\b|\blewis\s+(?:acid|base)\b|\bionic\s+product\s+of\s+water\b", 6),
        (r"\bacid\s+dissociation\s+constant\b|\bbase\s+dissociation\s+constant\b|\bka\b|\bkb\b|\bpka\b|\bpkb\b|\bkw\b", 6),
        (r"\btitration\s+curve\b|\bequivalence\s+point\b|\bhalf[- ]equivalence\b|\bmethyl\s+orange\b|\bphenolphthalein\b|\bsalt\s+hydrolysis\b", 6),
        (r"\bweak\s+acid\b|\bweak\s+base\b|\bstrong\s+acid\b|\bph\s+of\s+(?:the\s+)?(?:solution|mixture|buffer)\b", 5),
    ],
    9: [
        (r"\bsolubility\s+product\b|\bksp\b|\bionic\s+product\b.*\bksp\b", 6),
        (r"\bcommon\s+ion\s+effect\b|\bsparingly\s+soluble\b|\bmolar\s+solubility\b", 6),
        (r"\bselective\s+precipitation\b|\bprecipitate\s+(?:will\s+)?form(?:s|ed)?\b.*\bsolubility\b|\bsaturated\s+solution\b", 6),
        (r"\bi\.?p\.?\s*[><]\s*k\s*sp\b|\bsolubility\s+in\s+(?:water|mol\s*dm)\b", 5),
    ],
    10: [
        (r"\bstandard\s+electrode\s+potential\b|\bstandard\s+hydrogen\s+electrode\b|\be[°o⊖]\s*(?:cell)?\b|\be\s*cell\b", 6),
        (r"\belectrolysis\b|\belectrolytic\s+cell\b|\bgalvanic\s+cell\b|\bvoltaic\s+cell\b|\bfuel\s+cell\b|\bsalt\s+bridge\b", 6),
        (r"\bfaraday'?s\s+law\b|\bfaraday\s+constant\b|\bq\s*=\s*it\b|\b96\s*500\b|\banodising\b|\belectroplating\b", 6),
        (r"\banode\b|\bcathode\b|\breducing\s+agent\b.*\be[°o⊖]\b|\boxidising\s+agent\b.*\be[°o⊖]\b|\bnernst\b", 5),
        (r"\belectrode\s+potential\b|\bhalf[- ]cell\b|\bplatinum\s+electrode\b|\boverpotential\b", 5),
    ],
    11: [
        (r"\bperiod\s+3\b|\bthird\s+period\b|\bperiodicity\b|\bdiagonal\s+relationship\b", 6),
        (r"\bgroup\s+(?:2|ii|17|vii)\b|\balkaline\s+earth\b|\bhalogens?\b|\bhalide\s+ions?\b", 6),
        (r"\bthermal\s+(?:stability|decomposition)\s+of\s+(?:group\s+2\s+)?(?:carbonates?|nitrates?)\b|\bcharge\s+density\b.*\bpolarising\s+power\b", 6),
        (r"\b(?:na2o|mgo|al2o3|sio2|p4o10|so2|so3|nacl|mgcl2|alcl3|sicl4|pcl5)\b.*\b(?:water|ph|oxide|chloride|amphoteric)\b", 6),
        (r"\bamphoteric\b|\bacidic\s+oxide\b|\bbasic\s+oxide\b|\bsilver\s+nitrate\b.*\b(?:agcl|agbr|agi)\b|\bconc(?:entrated)?\s+h2so4\b.*\bhalide", 5),
    ],
    12: [
        (r"\btransition\s+(?:element|metal)s?\b|\bd[- ]block\b|\bd[- ]orbital\s+splitting\b|\bcrystal\s+field\b", 6),
        (r"\bligand(?:s)?\b|\bligand\s+exchange\b|\bco[- ]?ordination\s+(?:number|complex)\b|\bcomplex\s+ion\b|\bchelate\b|\bbidentate\b|\bpolydentate\b|\bedta\b", 6),
        (r"\bd[- ]d\s+transition\b|\bcomplementary\s+colour\b|\bcoloured\s+complex\b|\bvariable\s+oxidation\s+states?\b", 6),
        (r"\b(?:cu\(h2o\)6|fe\(h2o\)6|cr\(h2o\)6|co\(h2o\)6|\[cu\(nh3\)4|\[fe\(cn\)6|haemoglobin|cisplatin)\b", 6),
        (r"\b(?:scandium|titanium|vanadium|chromium|manganese|cobalt|nickel)\b|\bperoxodisulfate\b|\bs2o82-\b", 5),
    ],
    13: [
        (r"\b(?:sp3|sp2|sp)\s+hybridis(?:ed|ation)\b|\bhybrid\s+orbital\b", 6),
        (r"\bchiral\s+(?:centre|carbon|atom)\b|\benantiomer(?:s)?\b|\boptical\s+isomer(?:s|ism)?\b|\bracemic\s+mixture\b|\bplane[- ]polarised\s+light\b", 6),
        (r"\bcis[- ]trans\s+isomer(?:s|ism)?\b|\bgeometrical\s+isomer(?:s|ism)?\b|\bstereoisomer(?:s|ism)?\b|\bstructural\s+isomer(?:s|ism)?\b|\bmeso\s+compound\b", 6),
        (r"\bhomolytic\s+fission\b|\bheterolytic\s+fission\b|\belectrophile\b|\bnucleophile\b|\bfree\s+radical\b|\bcarbocation\b", 5),
        (r"\bdisplayed\s+formula\b|\bskeletal\s+formula\b|\bfunctional\s+group\s+isomer\b|\bchain\s+isomer\b", 4),
    ],
    14: [
        (r"\bfree\s+radical\s+substitution\b|\binitiation\b.*\bpropagation\b.*\btermination\b", 6),
        (r"\belectrophilic\s+addition\b|\bmarkovnikov\b|\bcarbocation\s+intermediate\b|\balkene(?:s)?\b|\balkane(?:s)?\b", 6),
        (r"\belectrophilic\s+substitution\b|\bdelocalised\s+(?:pi|π)\s+(?:electron|ring|system)\b|\bbenzene\b|\barene(?:s)?\b|\bfriedel[- ]crafts\b", 6),
        (r"\b(?:2,4[- ]directing|3[- ]directing|ring[- ]activating|ring[- ]deactivating)\b|\bnitration\s+of\s+benzene\b|\bno2\+\b", 6),
        (r"\boxidative\s+cleavage\b|\bhot\s+acidified\s+kmno4\b|\bcracking\b|\bcatalytic\s+converter\b|\bgreenhouse\s+gas\b", 5),
    ],
    15: [
        (r"\bhalogenoalkane(?:s)?\b|\bhaloalkane(?:s)?\b|\bhalogenoarene(?:s)?\b|\balkyl\s+halide\b|\baryl\s+halide\b", 6),
        (r"\bsn1\b|\bsn2\b|\bnucleophilic\s+substitution\b|\binversion\s+of\s+configuration\b|\bwalden\s+inversion\b", 6),
        (r"\belimination\s+reaction\b|\bethanolic\s+(?:naoh|koh)\b|\baqueous\s+(?:naoh|koh|agno3)\b.*\b(?:chloro|bromo|iodo)\b", 6),
        (r"\bcfcs?\b|\bchlorofluoroalkane\b|\bozone\s+(?:layer|depletion)\b|\bhfc\b|\bhcfc\b", 6),
        (r"\bpartial\s+double\s+bond\s+character\b.*\b(?:c[- ]cl|c[- ]br|chlorobenzene)\b|\bsteric\s+hindrance\b.*\bsn2\b", 5),
    ],
    16: [
        (r"\bphenol(?:s|ic)?\b|\bphenoxide\b|\b2,4,6[- ]tribromophenol\b|\bneutral\s+fecl3\b|\bviolet\s+complex\b", 6),
        (r"\b(?:primary|secondary|tertiary)\s+alcohol(?:s)?\b|\bhydroxy\s+compound\b|\balkoxide\b", 6),
        (r"\biodoform\s+(?:test|reaction)\b|\btri[- ]iodomethane\b|\bchi3\b|\bch3ch\(oh\)\b", 6),
        (r"\bdehydration\s+of\s+(?:an\s+)?alcohol\b|\bexcess\s+conc(?:entrated)?\s+h2so4\b|\bpcl5\b|\bsocl2\b|\bpbr3\b", 5),
        (r"\brelative\s+acidit(?:y|ies)\s+of\s+(?:water|phenol|ethanol)\b|\bdistil(?:lation)?\s+with\s+acidified\s+k2cr2o7\b", 6),
    ],
    17: [
        (r"\bcarbonyl\s+compound(?:s)?\b|\baldehyde(?:s)?\b|\bketone(?:s)?\b", 6),
        (r"\bnucleophilic\s+addition\b|\bcyanohydrin\b|\bhcn\b.*\b(?:nacn|kcn|trace\s+base)\b", 6),
        (r"\b2,4[- ]dnph\b|\b2,4[- ]dinitrophenylhydrazine\b|\bbrady'?s\s+reagent\b|\borange\s+precipitate\b", 6),
        (r"\btollens'?\s+reagent\b|\bsilver\s+mirror\b|\bfehling'?s\s+(?:reagent|solution)\b|\bbrick[- ]red\s+precipitate\b", 6),
        (r"\bnabh4\b|\bsodium\s+borohydride\b|\bch3co[- ]\s*group\b", 5),
    ],
    18: [
        (r"\bcarboxylic\s+acid(?:s)?\b|\bacyl\s+chloride(?:s)?\b|\bacid\s+chloride(?:s)?\b|\bester(?:s|ification)?\b", 6),
        (r"\bcarboxylate\s+(?:ion|anion)\b|\bdelocalisation\s+of\s+negative\s+charge\b.*\bacid\b", 6),
        (r"\bease\s+of\s+hydrolysis\b.*\bacyl\s+chloride\b|\bcondensation\s+reaction\b|\bphenyl\s+benzoate\b", 6),
        (r"\blialh4\b.*\b(?:carboxylic|ester)\b|\bacid\s+hydrolysis\s+of\s+ester\b|\bbase\s+hydrolysis\s+of\s+ester\b|\bsaponification\b", 6),
        (r"\b(?:ethanoic|benzoic|methanoic|propanoic)\s+acid\b|\bethanoyl\s+chloride\b|\bbenzoyl\s+chloride\b|\bsodium\s+carbonate\b.*\beffervescence\b", 5),
    ],
    19: [
        (r"\bamine(?:s)?\b|\bamide(?:s)?\b|\bamino\s+acid(?:s)?\b|\bzwitterion(?:s)?\b|\bisoelectric\s+point\b", 6),
        (r"\bphenylamine\b|\baniline\b|\bethylamine\b|\bmethylamine\b|\brelative\s+basicit(?:y|ies)\b", 6),
        (r"\bpeptide\s+bond\b|\bpolypeptide\b|\bprotein(?:s)?\b|\b(?:primary|secondary|tertiary|quaternary)\s+structure\b|\bdisulfide\s+bond\b", 6),
        (r"\bnitrile(?:s)?\b.*\b(?:hydrolysis|reduction|amine)\b|\balkylammonium\b|\bamide\s+hydrolysis\b", 5),
    ],
    20: [
        (r"\baddition\s+polymer(?:s|isation)?\b|\bcondensation\s+polymer(?:s|isation)?\b|\bpolymerisation\b", 6),
        (r"\bpolyamide(?:s)?\b|\bpolyester(?:s)?\b|\bnylon\b|\bterylene\b|\bkevlar\b|\bpoly\(ethene\)\b|\bpoly\(propene\)\b|\bpvc\b|\bptfe\b", 6),
        (r"\bmonomer(?:s)?\b|\brepeat\s+unit\b|\bbiodegradable\s+polymer\b|\bphotodegradable\b|\bthermoplastic\b|\bthermosetting\b", 6),
        (r"\bpolymer\s+chain(?:s)?\b|\bcross[- ]link(?:ing|ed|s)?\b|\bplastic(?:s)?\s+recycling\b|\bmechanical\s+recycling\b|\bchemical\s+recycling\b", 6),
    ],
}

COMPILED_TOPIC_PATTERNS = {
    tid: [(re.compile(pat, re.IGNORECASE), w) for pat, w in pats]
    for tid, pats in TOPIC_PATTERNS.items()
}

HIGHER_ORDER_PATTERNS = [
    re.compile(p, re.IGNORECASE) for p in [
        r"\bshow\s+that\b",
        r"\bdeduce\b",
        r"\bderive\b",
        r"\bexplain\s+why\b",
        r"\bstate\s+and\s+explain\b",
        r"\bsuggest\s+(?:why|how|one|two|a\s+reason|the\s+structure|a\s+mechanism|reagents)\b",
        r"\bhence\b",
        r"\bsketch\b",
        r"\bjustify\b",
        r"\bpropose\b",
        r"\bpredict\b",
        r"\bcompare\b",
        r"\baccount\s+for\b",
        r"\bdescribe\s+the\s+mechanism\b",
        r"\bwhich\s+(?:statements?|combinations?)\s+(?:is|are)\s+correct\b",
    ]
]

SYMBOLIC_PATTERNS = [
    re.compile(p, re.IGNORECASE) for p in [
        r"\b(?:mol\s*dm|g\s*mol|kJ\s*mol|J\s*mol|s\s*[-−]1|dm\s*3)\b",
        r"\b(?:pH|pKa|pKb|Ka|Kb|Kw|Ksp|Kc|Kp|ΔH|ΔG|ΔS|E°)\b",
        r"\b(?:ln|log|lg)\b",
        r"[×x]\s*10\s*[\-−–]?\d+",
        r"[αβγδεθλμπρστωφΩΔ⊖°]",
        r"\b(?:ratio\s+of|percentage\s+(?:yield|purity|dissociation|change)|stoichiometric)\b",
    ]
]

PAPER_HEADER_RE = [
    ("P1", re.compile(r"(?:^|\n)\s*(?:H2\s+Chem(?:istry)?[^\n]{0,40})?(?:paper\s*1\b|9729\s*/\s*0?1\b|9476\s*/\s*0?1\b)[^\n]{0,60}", re.IGNORECASE)),
    ("P2", re.compile(r"(?:^|\n)\s*(?:H2\s+Chem(?:istry)?[^\n]{0,40})?(?:paper\s*2\b|9729\s*/\s*0?2\b|9476\s*/\s*0?2\b)[^\n]{0,60}", re.IGNORECASE)),
    ("P3", re.compile(r"(?:^|\n)\s*(?:H2\s+Chem(?:istry)?[^\n]{0,40})?(?:paper\s*3\b|9729\s*/\s*0?3\b|9476\s*/\s*0?3\b)[^\n]{0,60}", re.IGNORECASE)),
]


def is_boilerplate_page(page_text: str, page_idx: int) -> bool:
    low = page_text.lower()
    # Periodic table / Data booklet pages
    if "the periodic table of elements" in low or ("lanthanoids" in low and "actinoids" in low):
        return True
    if "important values, constants and standards" in low and "molar gas constant" in low:
        return True
    if "bond energies" in low and "standard electrode" in low and "ionisation energies" in low:
        return True
    if page_idx <= 1 and (
        "read these instructions first" in low
        or "candidates answer on the question paper" in low
        or "candidates answer on the multiple choice answer sheet" in low
        or ("this document consists of" in low and "printed pages" in low and "(a)" not in low)
    ):
        return True
    if "blank page" in low and len(page_text.strip()) < 250:
        return True
    return False


def strip_page_noise(page_text: str) -> str:
    lines = page_text.splitlines()
    out = []
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        low = s.lower()
        if any(
            skip in low
            for skip in [
                "do not write in this",
                "turn over",
                "blank page",
                "for examiner's use",
                "candidates answer on",
                "read these instructions first",
                "copyright",
                "this document consists of",
                "data booklet is provided",
            ]
        ):
            continue
        out.append(s)
    if len(out) >= 2 and re.fullmatch(r"\d{1,2}", out[0]):
        nxt = out[1].lower()
        if not (nxt.startswith("(a)") or nxt.startswith("section")):
            out = out[1:]
    if len(out) >= 2 and re.fullmatch(r"\d{1,2}", out[-1]):
        out = out[:-1]
    return "\n".join(out)


def extract_pdf_pages(pdf_path: Path):
    pages = []
    try:
        doc = fitz.open(str(pdf_path))
        for page in doc:
            pages.append(page.get_text("text") or "")
        doc.close()
    except Exception:
        return []
    return pages


def split_combined_pages(pages, declared_paper: str):
    if declared_paper in ("P1", "P2", "P3"):
        cleaned_pages = [
            strip_page_noise(p) for idx, p in enumerate(pages)
            if not is_boilerplate_page(p, idx)
        ]
        return {declared_paper: "\n".join(cleaned_pages)}

    cleaned_pages = [
        strip_page_noise(p) for idx, p in enumerate(pages)
        if not is_boilerplate_page(p, idx)
    ]
    full_text = "\n".join(cleaned_pages)
    if not full_text.strip():
        return {}

    anchors = {}
    search_from = 0
    for pcode, rx in PAPER_HEADER_RE:
        for m in rx.finditer(full_text, search_from):
            line = m.group(0).strip()
            if len(line) > 85:
                continue
            if re.search(r"\b(?:from|in|see|refer\s+to|of)\s+paper\s*[123]\b", line, re.IGNORECASE):
                continue
            anchors[pcode] = m.start()
            search_from = m.end()
            break

    if len(anchors) >= 2:
        ordered = sorted(anchors.items(), key=lambda kv: kv[1])
        result = {}
        for i, (pcode, start) in enumerate(ordered):
            end = ordered[i + 1][1] if i + 1 < len(ordered) else len(full_text)
            chunk = full_text[start:end].strip()
            if len(chunk) >= 250:
                result[pcode] = chunk
        if result:
            return result

    if len(anchors) == 1:
        only_pcode = next(iter(anchors))
        return {only_pcode: full_text}

    n = len(cleaned_pages)
    if declared_paper == "P1-3" and n >= 6:
        i1 = max(1, int(n * 0.25))
        i2 = max(i1 + 1, int(n * 0.62))
        return {
            "P1": "\n".join(cleaned_pages[:i1]),
            "P2": "\n".join(cleaned_pages[i1:i2]),
            "P3": "\n".join(cleaned_pages[i2:]),
        }
    return {"P1": full_text}


def segment_questions(text: str, paper: str):
    cleaned = re.sub(r"\n[ \t]*\n+", "\n\n", text.strip())
    if len(cleaned) < 250:
        return []

    max_q = 30 if paper == "P1" else 8
    if paper == "P1":
        q_re = re.compile(
            r"(?:^|\n)[ \t]*(?:"
            r"(?:Question[ \t]+|Q[ \t]*)(\d{1,2})(?=[ \t]*[\.\)\(a\n]|[ \t]+[A-Za-z])"
            r"|(\d{1,2})(?:"
            r"[ \t]*[\.\)]\s+"
            r"|[ \t]+\([A-D]\)"
            r"|[ \t]+(?=[A-Z][a-z]+|A[ \t]+[a-z]|[A-D]\b[ \t]+[A-Z])"
            r"|(?=\n+[ \t]*(?:[A-Z][a-z]+|A[ \t]+[a-z]|\([A-D]\)|[A-D](?:[ \t]+(?=[A-Za-z])|[ \t]*\n)))"
            r")"
            r")"
        )
    else:
        q_re = re.compile(
            r"(?:^|\n)[ \t]*(?:"
            r"(?:Question[ \t]+|Q[ \t]*)(\d{1,2})(?=[ \t]*[\.\)\(a\n]|[ \t]+[A-Za-z])"
            r"|(\d{1,2})(?:"
            r"[ \t]*[\.\)]\s+(?=[A-Z][a-z]+|A[ \t]+[a-z]|\(a\))"
            r"|[ \t]*\(a\)"
            r"|[ \t]+(?=[A-Z][a-z]+|A[ \t]+[a-z])"
            r"|(?=\n+[ \t]*(?:\(a\)|[A-Z][a-z]+|A[ \t]+[a-z]))"
            r")"
            r")"
        )

    matches = []
    for m in q_re.finditer(cleaned):
        qnum = int(next(g for g in m.groups() if g is not None))
        if 1 <= qnum <= max_q:
            matches.append((qnum, m.start()))

    best_seq = []
    best_score = -1.0
    start_indices = [idx for idx, (qnum, _) in enumerate(matches) if qnum <= 2]
    if not start_indices and matches:
        start_indices = [0]

    min_avg_len = 80 if paper == "P1" else 250
    max_gap = 7500 if paper == "P1" else 14000

    for s_idx in start_indices[:20]:
        seq = []
        expected = matches[s_idx][0]
        for qnum, pos in matches[s_idx:]:
            if seq and (pos - seq[-1][1]) > max_gap:
                break
            if expected <= qnum <= min(expected + 3, max_q):
                if seq and (pos - seq[-1][1]) < (35 if paper == "P1" else 140):
                    continue
                seq.append((qnum, pos))
                expected = qnum + 1
        if not seq:
            continue
        span_len = (seq[-1][1] - seq[0][1]) + min(1500, len(cleaned) - seq[-1][1])
        avg_len = span_len / len(seq)
        len_factor = min(1.35, avg_len / min_avg_len) if avg_len >= min_avg_len else 0.4
        quality = len(seq) * len_factor
        if quality > best_score:
            best_score = quality
            best_seq = seq

    questions = []
    if len(best_seq) >= (10 if paper == "P1" else 3):
        last_start = best_seq[-1][1]
        min_tail = 120 if paper == "P1" else 350
        tail_end = len(cleaned)
        end_marker_re = re.compile(
            r"(?:^|\n)[ \t]*(?:End\s+of\s+Paper|Mark\s+Scheme|Suggested\s+Solutions?|Answer\s+Key|Worked\s+Solutions?|Solutions?\s+to\s+Paper)\b",
            re.IGNORECASE,
        )
        m_end = end_marker_re.search(cleaned, last_start + min_tail)
        if m_end:
            tail_end = min(tail_end, m_end.start())
        for qnum, pos in matches:
            if pos >= last_start + min_tail and qnum <= 2:
                tail_end = min(tail_end, pos)
                break

        for i, (num, start) in enumerate(best_seq):
            end = best_seq[i + 1][1] if i + 1 < len(best_seq) else tail_end
            chunk = cleaned[start:end].strip()
            if len(chunk) >= (45 if paper == "P1" else 100):
                questions.append({"num": num, "text": chunk})
    else:
        target_n = 30 if paper == "P1" else (6 if paper == "P2" else 5)
        chunk_len = max(250, len(cleaned) // target_n)
        for i in range(0, len(cleaned), chunk_len):
            chunk = cleaned[i : i + chunk_len].strip()
            if len(chunk) >= 80:
                questions.append({"num": len(questions) + 1, "text": chunk})

    return questions


def classify_question(q_text: str, paper: str = "P2"):
    scores = {}
    for tid, pats in COMPILED_TOPIC_PATTERNS.items():
        s = 0
        for rx, weight in pats:
            hits = len(rx.findall(q_text))
            if hits:
                s += weight * min(hits, 3)
        if s > 0:
            scores[tid] = s

    if not scores:
        return None, []

    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    primary_id, primary_score = ranked[0]
    min_score = 3 if paper == "P1" else 4
    if primary_score < min_score:
        return None, []

    secondaries = [
        tid for tid, sc in ranked[1:4]
        if sc >= 4 and sc >= primary_score * 0.45
    ]
    return primary_id, secondaries


def extract_question_difficulty_features(q_text: str, paper: str, is_cross_topic: bool):
    words = len(re.findall(r"[A-Za-z0-9]+", q_text))
    higher_hits = sum(1 for rx in HIGHER_ORDER_PATTERNS if rx.search(q_text))
    sym_hits = sum(1 for rx in SYMBOLIC_PATTERNS if rx.search(q_text))
    subparts = len(re.findall(r"\([a-f]\)|\((?:i|ii|iii|iv)\)", q_text))
    marks = sum(int(m) for m in re.findall(r"\[(\d{1,2})\]", q_text))
    return {
        "words": min(words, 600),
        "higher_hits": min(higher_hits, 8),
        "sym_hits": min(sym_hits, 8),
        "subparts": min(subparts, 15),
        "marks": min(marks, 25),
        "cross_topic": 1.0 if is_cross_topic else 0.0,
    }


def process_manifest_item(item):
    pdf_path = PAPERS_DIR / item["rel_path"]
    if not pdf_path.exists():
        return None
    pages = extract_pdf_pages(pdf_path)
    total_chars = sum(len(p.strip()) for p in pages)
    if total_chars < 250:
        return {"item": item, "readable": False, "chars": total_chars, "splits": {}}
    splits = split_combined_pages(pages, item["paper"])
    return {"item": item, "readable": True, "chars": total_chars, "splits": splits}


def cosine_sim(v1, v2):
    num = sum(a * b for a, b in zip(v1, v2))
    d1 = math.sqrt(sum(a * a for a in v1))
    d2 = math.sqrt(sum(b * b for b in v2))
    return 0.0 if (d1 == 0 or d2 == 0) else num / (d1 * d2)


def jensen_shannon_sim(p, q):
    sp, sq = sum(p), sum(q)
    if sp == 0 or sq == 0:
        return 0.0
    pn = [x / sp for x in p]
    qn = [x / sq for x in q]
    m = [0.5 * (a + b) for a, b in zip(pn, qn)]
    js = 0.0
    for a, b, c in zip(pn, qn, m):
        if a > 0 and c > 0:
            js += 0.5 * a * math.log2(a / c)
        if b > 0 and c > 0:
            js += 0.5 * b * math.log2(b / c)
    return max(0.0, min(1.0, 1.0 - math.sqrt(max(0.0, js))))


def classical_mds_2d(sim_matrix):
    n = len(sim_matrix)
    if n == 0:
        return []
    d2 = [[(1.0 - sim_matrix[i][j]) ** 2 for j in range(n)] for i in range(n)]
    row_means = [sum(row) / n for row in d2]
    total_mean = sum(row_means) / n
    B = [
        [-0.5 * (d2[i][j] - row_means[i] - row_means[j] + total_mean) for j in range(n)]
        for i in range(n)
    ]

    def mat_vec(M, v):
        return [sum(M[i][j] * v[j] for j in range(n)) for i in range(n)]

    def power_iter(M, seed_offset=1):
        v = [math.sin((i + 1) * 1.7 + seed_offset) + 0.1 for i in range(n)]
        for _ in range(80):
            w = mat_vec(M, v)
            norm = math.sqrt(sum(x * x for x in w))
            if norm < 1e-12:
                return 0.0, [0.0] * n
            v = [x / norm for x in w]
        w = mat_vec(M, v)
        eig = sum(v[i] * w[i] for i in range(n))
        return max(0.0, eig), v

    eig1, v1 = power_iter(B, 1)
    B2 = [[B[i][j] - eig1 * v1[i] * v1[j] for j in range(n)] for i in range(n)]
    eig2, v2 = power_iter(B2, 3)

    s1, s2 = math.sqrt(eig1), math.sqrt(eig2)
    coords = [(v1[i] * s1, v2[i] * s2) for i in range(n)]
    max_x = max((abs(c[0]) for c in coords), default=1.0) or 1.0
    max_y = max((abs(c[1]) for c in coords), default=1.0) or 1.0
    return [(round(c[0] / max_x, 4), round(c[1] / max_y, 4)) for c in coords]


def main():
    with open(MANIFEST_PATH) as f:
        manifest = json.load(f)

    ok_items = [m for m in manifest if m.get("status") == "ok"]
    print(f"Processing {len(ok_items)} downloaded PDFs...")

    extracted = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(process_manifest_item, ok_items):
            if res is not None:
                extracted.append(res)

    readable_count = sum(1 for r in extracted if r["readable"])
    print(f"Readable text PDFs: {readable_count}/{len(extracted)}")

    KIND_PRIORITY = {"QP": 5, "QP_Ans": 4, "Ans": 3, "Ans_RI": 2, "Ans_NJC": 2}
    slots = defaultdict(list)
    for r in extracted:
        if not r["readable"]:
            continue
        it = r["item"]
        for pcode, txt in r["splits"].items():
            if pcode not in ("P1", "P2", "P3"):
                continue
            if len(txt.strip()) < 250:
                continue
            slots[(it["school"], it["year"], pcode)].append(
                {
                    "priority": KIND_PRIORITY.get(it["kind"], 1),
                    "chars": len(txt),
                    "kind": it["kind"],
                    "rel_path": it["rel_path"],
                    "title": it["title"],
                    "text": txt,
                }
            )

    def analyze_text_chunk(txt: str, paper: str):
        questions = segment_questions(txt, paper)
        topic_counts = Counter()
        multi_topic_counts = Counter()
        feat_rows = []
        samples = []
        for q in questions:
            primary, secondaries = classify_question(q["text"], paper)
            if primary is None:
                continue
            topic_counts[primary] += 1
            multi_topic_counts[primary] += 1
            for s in secondaries:
                multi_topic_counts[s] += 1
            feats = extract_question_difficulty_features(
                q["text"], paper, is_cross_topic=len(secondaries) > 0
            )
            feat_rows.append(feats)
            if len(samples) < 3:
                snippet = re.sub(r"\s+", " ", q["text"])[:180].strip()
                samples.append(
                    {
                        "num": q["num"],
                        "topic_id": primary,
                        "topic_name": TOPIC_BY_ID[primary]["name"],
                        "cross_topics": [TOPIC_BY_ID[s]["name"] for s in secondaries],
                        "snippet": snippet,
                    }
                )
        if not feat_rows:
            return None
        n_q = len(feat_rows)
        return {
            "question_count": n_q,
            "topic_counts": dict(topic_counts),
            "multi_topic_counts": dict(multi_topic_counts),
            "raw_features": {
                "words": sum(r["words"] for r in feat_rows) / n_q,
                "higher_hits": sum(r["higher_hits"] for r in feat_rows) / n_q,
                "sym_hits": sum(r["sym_hits"] for r in feat_rows) / n_q,
                "subparts": sum(r["subparts"] for r in feat_rows) / n_q,
                "cross_topic": sum(r["cross_topic"] for r in feat_rows) / n_q,
            },
            "samples": samples,
        }

    def looks_like_ans_key(txt: str) -> bool:
        head = txt[:4000]
        ms_hits = len(
            re.findall(
                r"\b(?:[MBAC][12]|ECF|OWTTE|Mark\s+scheme|Examiners['’]\s+Report|Suggested\s+Solutions?)\b",
                head,
            )
        )
        return ms_hits >= 4

    paired_deltas = {p: defaultdict(list) for p in ("P1", "P2", "P3")}
    paper_records = []
    total_questions = 0

    for (school, year, paper), candidates in sorted(slots.items()):
        analyzed = []
        for cand in candidates:
            c_res = analyze_text_chunk(cand["text"], paper)
            if c_res is not None:
                analyzed.append((cand, c_res))
        if not analyzed:
            continue

        min_healthy_q = 18 if paper == "P1" else 4

        def cand_rank(pair):
            cand, c_res = pair
            q_cnt = c_res["question_count"]
            is_qp = cand["kind"] == "QP" and not looks_like_ans_key(cand["text"])
            is_qp_ans = cand["kind"] == "QP_Ans"
            healthy = 1 if q_cnt >= min_healthy_q else 0
            tier = 3 if (is_qp and healthy) else (2 if (is_qp_ans and healthy) else (1 if healthy else 0))
            return (tier, min(q_cnt, 30 if paper == "P1" else 8), cand["priority"], cand["chars"])

        analyzed.sort(key=cand_rank, reverse=True)
        best, res = analyzed[0]

        qp_pairs = [(c, r) for c, r in analyzed if c["kind"] == "QP" and not looks_like_ans_key(c["text"])]
        ans_pairs = [(c, r) for c, r in analyzed if c["kind"].startswith("Ans")]
        if qp_pairs and ans_pairs:
            qp_res = qp_pairs[0][1]
            ans_res = ans_pairs[0][1]
            for fk in qp_res["raw_features"]:
                paired_deltas[paper][fk].append(ans_res["raw_features"][fk] - qp_res["raw_features"][fk])

        total_questions += res["question_count"]
        is_ans = best["kind"].startswith("Ans") or (
            best["kind"] == "QP" and looks_like_ans_key(best["text"])
        )
        paper_records.append(
            {
                "school": school,
                "year": year,
                "paper": paper,
                "rel_path": best["rel_path"],
                "kind": best["kind"],
                "is_ans_only": is_ans,
                "question_count": res["question_count"],
                "topic_counts": res["topic_counts"],
                "multi_topic_counts": res["multi_topic_counts"],
                "raw_features": res["raw_features"],
                "samples": res["samples"],
            }
        )

    for paper in ("P1", "P2", "P3"):
        offsets = {
            fk: statistics.mean(vals) if vals else 0.0
            for fk, vals in paired_deltas[paper].items()
        }
        qp_recs = [r for r in paper_records if r["paper"] == paper and not r["is_ans_only"]]
        qp_means = {
            fk: statistics.mean(r["raw_features"][fk] for r in qp_recs) if qp_recs else 0.0
            for fk in ("words", "higher_hits", "sym_hits", "subparts", "cross_topic")
        }
        print(
            f"Paired (Ans - QP) bias correction for {paper} (n={len(paired_deltas[paper].get('words', []))}): "
            + ", ".join(f"{k}={v:+.2f}" for k, v in offsets.items())
        )
        for r in paper_records:
            if r["paper"] == paper and r["is_ans_only"]:
                # Detect stem-less TYS worked-solution booklets (which omit question stems,
                # so words & command verbs are inherently much lower than QP, either raw
                # or after subtracting the paired Ans-QP offset).
                is_stemless = (
                    r["raw_features"]["words"] < qp_means["words"] * 0.85
                    or (r["raw_features"]["words"] - offsets.get("words", 0.0)) < qp_means["words"] * 0.75
                )
                if is_stemless:
                    # Impute stem-dependent features (words, higher_hits) at the QP corpus mean
                    # so stem-less A-Level solutions are not artificially penalised as "easier",
                    # while preserving structural features (sym_hits, subparts, cross_topic).
                    r["raw_features"]["words"] = qp_means["words"]
                    r["raw_features"]["higher_hits"] = qp_means["higher_hits"]
                else:
                    for fk, bias in offsets.items():
                        r["raw_features"][fk] = max(0.0, r["raw_features"][fk] - bias)

    print(f"Canonical (school, year, paper) records: {len(paper_records)}, classified questions: {total_questions}")

    for paper in ("P1", "P2", "P3"):
        recs = [r for r in paper_records if r["paper"] == paper]
        if not recs:
            continue
        feat_weights = (
            {"higher_hits": 0.30, "cross_topic": 0.25, "sym_hits": 0.25, "words": 0.20}
            if paper == "P1"
            else {"higher_hits": 0.30, "cross_topic": 0.25, "sym_hits": 0.20, "subparts": 0.15, "words": 0.10}
        )
        stats = {}
        for k in feat_weights:
            vals = [r["raw_features"][k] for r in recs]
            stats[k] = (statistics.mean(vals), statistics.pstdev(vals) or 1.0)

        raw_z = []
        for r in recs:
            z = sum(w * ((r["raw_features"][k] - stats[k][0]) / stats[k][1]) for k, w in feat_weights.items())
            r["_z"] = z
            raw_z.append(z)

        alevel_zs = [r["_z"] for r in recs if r["school"] == "A-Level"]
        anchor_z = statistics.mean(alevel_zs) if alevel_zs else statistics.mean(raw_z)
        spread_z = statistics.pstdev(raw_z) or 1.0

        for r in recs:
            score = 50.0 + ((r["_z"] - anchor_z) / spread_z) * 12.0
            r["difficulty"] = round(max(18.0, min(92.0, score)), 1)

    schools_data = {}
    for sc in SCHOOL_ORDER:
        sc_recs = [r for r in paper_records if r["school"] == sc]
        sc_pdfs = [m for m in ok_items if m["school"] == sc]
        years_present = sorted({r["year"] for r in sc_recs})

        papers_obj = {}
        for pcode in ("P1", "P2", "P3"):
            precs = [r for r in sc_recs if r["paper"] == pcode]
            overall_counts = Counter()
            overall_multi = Counter()
            by_year = {}
            diff_vals = []
            diff_by_year = {}
            feat_agg = defaultdict(list)
            sample_list = []

            for r in sorted(precs, key=lambda x: x["year"]):
                yr = str(r["year"])
                for tid_k, cnt in r["topic_counts"].items():
                    overall_counts[int(tid_k)] += cnt
                for tid_k, cnt in r["multi_topic_counts"].items():
                    overall_multi[int(tid_k)] += cnt
                diff_vals.append(r["difficulty"])
                diff_by_year[yr] = r["difficulty"]
                for fk, fv in r["raw_features"].items():
                    feat_agg[fk].append(fv)

                yr_total = sum(r["topic_counts"].values()) or 1
                yr_theme_counts = Counter()
                for tid_k, cnt in r["topic_counts"].items():
                    yr_theme_counts[TOPIC_BY_ID[int(tid_k)]["theme"]] += cnt

                by_year[yr] = {
                    "year": r["year"],
                    "question_count": r["question_count"],
                    "difficulty": r["difficulty"],
                    "rel_path": r["rel_path"],
                    "topics": {str(t["id"]): r["topic_counts"].get(t["id"], 0) for t in TOPICS},
                    "themes": {th["id"]: yr_theme_counts.get(th["id"], 0) for th in THEMES},
                    "total": yr_total,
                }
                if len(sample_list) < 4:
                    for s in r["samples"][:2]:
                        sample_list.append({**s, "year": r["year"]})

            total_q = sum(overall_counts.values())
            theme_counts = Counter()
            for tid, cnt in overall_counts.items():
                theme_counts[TOPIC_BY_ID[tid]["theme"]] += cnt

            topic_vec = [overall_counts.get(t["id"], 0) for t in TOPICS]
            topic_pcts = [round((c / total_q) * 100.0, 2) if total_q else 0.0 for c in topic_vec]

            papers_obj[pcode] = {
                "paper": pcode,
                "years_covered": sorted({r["year"] for r in precs}),
                "paper_count": len(precs),
                "question_count": total_q,
                "topic_counts": {str(t["id"]): overall_counts.get(t["id"], 0) for t in TOPICS},
                "topic_pcts": {str(t["id"]): topic_pcts[i] for i, t in enumerate(TOPICS)},
                "multi_topic_counts": {str(t["id"]): overall_multi.get(t["id"], 0) for t in TOPICS},
                "theme_counts": {th["id"]: theme_counts.get(th["id"], 0) for th in THEMES},
                "theme_pcts": {
                    th["id"]: round((theme_counts.get(th["id"], 0) / total_q) * 100.0, 2) if total_q else 0.0
                    for th in THEMES
                },
                "by_year": by_year,
                "difficulty": {
                    "mean": round(statistics.mean(diff_vals), 1) if diff_vals else None,
                    "min": round(min(diff_vals), 1) if diff_vals else None,
                    "max": round(max(diff_vals), 1) if diff_vals else None,
                    "by_year": diff_by_year,
                    "features": {fk: round(statistics.mean(fv), 2) for fk, fv in feat_agg.items()},
                },
                "samples": sample_list[:4],
                "_vec": topic_vec,
            }

        schools_data[sc] = {
            "code": sc,
            "name": SCHOOL_NAMES[sc],
            "is_alevel": sc == "A-Level",
            "pdf_count": len(sc_pdfs),
            "years_covered": years_present,
            "total_questions": sum(papers_obj[p]["question_count"] for p in ("P1", "P2", "P3")),
            "papers": papers_obj,
        }

    closeness_by_paper = {}
    for pcode in ("P1", "P2", "P3"):
        active_schools = [sc for sc in SCHOOL_ORDER if schools_data[sc]["papers"][pcode]["question_count"] > 0]
        alevel_vec = schools_data["A-Level"]["papers"][pcode]["_vec"]
        alevel_diff = schools_data["A-Level"]["papers"][pcode]["difficulty"]["mean"] or 50.0

        rankings = []
        for sc in active_schools:
            pobj = schools_data[sc]["papers"][pcode]
            vec = pobj["_vec"]
            diff = pobj["difficulty"]["mean"] or 50.0
            cos_sim = cosine_sim(vec, alevel_vec) * 100.0
            js_sim = jensen_shannon_sim(vec, alevel_vec) * 100.0
            topic_sim = round(0.5 * cos_sim + 0.5 * js_sim, 1)
            diff_delta = round(diff - alevel_diff, 1)
            diff_closeness = round(100.0 * math.exp(-abs(diff_delta) / 18.0), 1)
            combined = round(0.5 * topic_sim + 0.5 * diff_closeness, 1)

            entry = {
                "school": sc,
                "name": SCHOOL_NAMES[sc],
                "is_alevel": sc == "A-Level",
                "question_count": pobj["question_count"],
                "years_count": len(pobj["years_covered"]),
                "difficulty": diff,
                "difficulty_delta": diff_delta,
                "difficulty_closeness": diff_closeness,
                "topic_similarity": topic_sim,
                "cosine_similarity": round(cos_sim, 1),
                "js_similarity": round(js_sim, 1),
                "combined_closeness": combined,
            }
            pobj["closeness_to_alevel"] = entry
            rankings.append(entry)

        n = len(active_schools)
        sim_mat = [[1.0] * n for _ in range(n)]
        for i in range(n):
            si = active_schools[i]
            vi = schools_data[si]["papers"][pcode]["_vec"]
            di = schools_data[si]["papers"][pcode]["difficulty"]["mean"] or 50.0
            for j in range(i + 1, n):
                sj = active_schools[j]
                vj = schools_data[sj]["papers"][pcode]["_vec"]
                dj = schools_data[sj]["papers"][pcode]["difficulty"]["mean"] or 50.0
                t_sim = 0.5 * cosine_sim(vi, vj) + 0.5 * jensen_shannon_sim(vi, vj)
                d_sim = math.exp(-abs(di - dj) / 18.0)
                pair_sim = round(0.6 * t_sim + 0.4 * d_sim, 4)
                sim_mat[i][j] = pair_sim
                sim_mat[j][i] = pair_sim

        mds_coords = classical_mds_2d(sim_mat)
        mds_points = []
        for idx, sc in enumerate(active_schools):
            r_entry = next(r for r in rankings if r["school"] == sc)
            peers = sorted(
                [
                    {"school": active_schools[j], "similarity": round(sim_mat[idx][j] * 100.0, 1)}
                    for j in range(n)
                    if j != idx
                ],
                key=lambda x: -x["similarity"],
            )[:3]
            mds_points.append(
                {
                    "school": sc,
                    "name": SCHOOL_NAMES[sc],
                    "is_alevel": sc == "A-Level",
                    "x": mds_coords[idx][0],
                    "y": mds_coords[idx][1],
                    "difficulty": r_entry["difficulty"],
                    "difficulty_delta": r_entry["difficulty_delta"],
                    "topic_similarity": r_entry["topic_similarity"],
                    "combined_closeness": r_entry["combined_closeness"],
                    "nearest_peers": peers,
                }
            )

        closeness_by_paper[pcode] = {
            "paper": pcode,
            "alevel_difficulty": alevel_diff,
            "schools": active_schools,
            "rankings": sorted(rankings, key=lambda x: (-x["combined_closeness"], x["school"])),
            "matrix": [[round(v * 100.0, 1) for v in row] for row in sim_mat],
            "mds_points": mds_points,
        }

    for sc in schools_data.values():
        for pcode in ("P1", "P2", "P3"):
            sc["papers"][pcode].pop("_vec", None)

    output = {
        "meta": {
            "title": "The H2 Chemistry Archive",
            "syllabus": "9729 / 9476",
            "total_pdfs": len(ok_items),
            "readable_pdfs": readable_count,
            "canonical_papers": len(paper_records),
            "total_questions": total_questions,
            "jc_count": len(SCHOOL_ORDER) - 1,
            "years_jc": [2022, 2023, 2024, 2025, 2026],
            "years_alevel": [2021, 2022, 2023, 2024, 2025],
            "alevel_2026_note": (
                "Official 2026 GCE A-Level H2 Chemistry (9476) papers are copyright-restricted by SEAB/Cambridge "
                "and not yet publicly released in full; 2021–2025 A-Level solutions and 2022–2026 JC prelims "
                "(17 Singapore JCs, covering both 9729 and 2026 9476 syllabuses) are indexed."
            ),
            "methodology": {
                "difficulty": (
                    "Composite difficulty index (0–100) calibrated separately per paper (P1, P2, P3) with "
                    "A-Level anchored at 50.0. Derived from higher-order cognitive verbs (deduce, propose, account for, "
                    "explain why, suggest, describe the mechanism, hence), cross-topic synthesis rate, quantitative/chemical "
                    "density, and structural sub-part depth."
                ),
                "closeness": (
                    "Computed separately for Paper 1, Paper 2, and Paper 3. Topic Closeness averages Cosine "
                    "and Jensen-Shannon similarity across the 20 syllabus topics. Difficulty Closeness uses "
                    "exp(-|Δdifficulty|/18). Overall Closeness combines both 50/50. School-to-school proximity "
                    "uses 60% topic similarity + 40% difficulty proximity projected via Classical MDS."
                ),
            },
        },
        "themes": THEMES,
        "topics": TOPICS,
        "school_order": SCHOOL_ORDER,
        "schools": schools_data,
        "closeness_by_paper": closeness_by_paper,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w") as f:
        json.dump(output, f, indent=2)

    print(f"\nWrote {OUT_JSON} ({OUT_JSON.stat().st_size / 1024:.1f} KB)")
    for pcode in ("P1", "P2", "P3"):
        top3 = [r for r in closeness_by_paper[pcode]["rankings"] if not r["is_alevel"]][:3]
        hardest = sorted(
            [r for r in closeness_by_paper[pcode]["rankings"] if not r["is_alevel"]],
            key=lambda x: -x["difficulty"],
        )[:3]
        print(f"\n=== {pcode} SUMMARY ===")
        print("  Closest to A-Level:", [(r["school"], r["combined_closeness"], f"diff={r['difficulty']}") for r in top3])
        print("  Hardest JCs:       ", [(r["school"], r["difficulty"], f"Δ={r['difficulty_delta']:+.1f}") for r in hardest])


if __name__ == "__main__":
    main()
