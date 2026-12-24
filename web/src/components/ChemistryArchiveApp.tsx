"use client";

import React, { useMemo, useState } from "react";
import { ArrowUpRight, BookOpen, Info, Search, SlidersHorizontal } from "lucide-react";
import type { AnalyticsDataset, PaperCode } from "@/types/analytics";
import type { StrategiesDataset } from "@/types/strategies";
import { AnsweringStrategiesSection } from "./AnsweringStrategiesSection";
import { PaperClosenessPanel } from "./PaperClosenessPanel";
import { SchoolSection } from "./SchoolSection";

interface ChemistryArchiveAppProps {
  data: AnalyticsDataset;
  strategies: StrategiesDataset;
}

type SortKey =
  | "default"
  | "p1_close"
  | "p2_close"
  | "p3_close"
  | "p1_hard"
  | "p2_hard"
  | "p3_hard"
  | "alpha";

export function ChemistryArchiveApp({ data, strategies }: ChemistryArchiveAppProps) {
  const [granularity, setGranularity] = useState<"themes" | "topics">("themes");
  const [closenessTab, setClosenessTab] = useState<"ALL" | PaperCode>("ALL");
  const [searchQuery, setSearchQuery] = useState("");
  const [sortBy, setSortBy] = useState<SortKey>("default");

  const alevel = data.schools["A-Level"];
  const jcCodes = useMemo(
    () => data.school_order.filter((c) => c !== "A-Level"),
    [data.school_order]
  );

  const filteredJcs = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const list = jcCodes.filter((code) => {
      if (!q) return true;
      const sc = data.schools[code];
      return (
        sc.code.toLowerCase().includes(q) || sc.name.toLowerCase().includes(q)
      );
    });

    if (sortBy === "default") return list;
    return [...list].sort((a, b) => {
      const sa = data.schools[a];
      const sb = data.schools[b];
      if (sortBy === "alpha") return a.localeCompare(b);
      if (sortBy === "p1_close") {
        return (
          (sb.papers.P1.closeness_to_alevel?.combined_closeness ?? 0) -
          (sa.papers.P1.closeness_to_alevel?.combined_closeness ?? 0)
        );
      }
      if (sortBy === "p2_close") {
        return (
          (sb.papers.P2.closeness_to_alevel?.combined_closeness ?? 0) -
          (sa.papers.P2.closeness_to_alevel?.combined_closeness ?? 0)
        );
      }
      if (sortBy === "p3_close") {
        return (
          (sb.papers.P3.closeness_to_alevel?.combined_closeness ?? 0) -
          (sa.papers.P3.closeness_to_alevel?.combined_closeness ?? 0)
        );
      }
      if (sortBy === "p1_hard") {
        return (sb.papers.P1.difficulty.mean ?? 0) - (sa.papers.P1.difficulty.mean ?? 0);
      }
      if (sortBy === "p2_hard") {
        return (sb.papers.P2.difficulty.mean ?? 0) - (sa.papers.P2.difficulty.mean ?? 0);
      }
      if (sortBy === "p3_hard") {
        return (sb.papers.P3.difficulty.mean ?? 0) - (sa.papers.P3.difficulty.mean ?? 0);
      }
      return 0;
    });
  }, [jcCodes, searchQuery, sortBy, data.schools]);

  const jumpToSchool = (code: string) => {
    const el = document.getElementById(`school-${code}`);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  const visibleClosenessPapers: PaperCode[] =
    closenessTab === "ALL" ? ["P1", "P2", "P3"] : [closenessTab];

  return (
    <div className="min-h-screen bg-[var(--bg)] text-[var(--ink)]">
      {/* Sticky Minimalist Archival Header (gparchive.vercel.app style) */}
      <header className="sticky top-0 z-40 border-b border-[var(--line)] bg-[var(--bg)]/92 backdrop-blur-md">
        <div className="mx-auto flex max-w-[1320px] items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <a href="#top" className="flex shrink-0 items-center gap-2">
            <span className="h-2.5 w-2.5 shrink-0 rounded-full bg-[var(--accent)]" />
            <span className="font-display whitespace-nowrap text-base font-semibold tracking-tight text-[var(--ink)] sm:text-lg">
              The H2 Chemistry Archive
            </span>
            <span className="hidden rounded-full border border-[var(--line)] bg-[var(--tint)] px-2 py-0.5 font-mono text-[10px] font-medium text-[var(--ink-2)] md:inline-block">
              Syllabus {data.meta.syllabus}
            </span>
          </a>

          <nav className="flex items-center gap-3 text-xs font-medium text-[var(--ink-2)] sm:gap-5 sm:text-sm">
            <a href="#closeness" className="hidden whitespace-nowrap transition-colors hover:text-[var(--accent)] sm:inline">
              Closeness (P1–P3)
            </a>
            <a href="#school-A-Level" className="whitespace-nowrap transition-colors hover:text-[var(--accent)]">
              A-Level
            </a>
            <a href="#schools" className="hidden whitespace-nowrap transition-colors hover:text-[var(--accent)] md:inline">
              JC Directory
            </a>
            <a
              href="#methodology"
              className="hidden whitespace-nowrap transition-colors hover:text-[var(--accent)] lg:inline"
            >
              Methodology
            </a>
            <a
              href="#strategies"
              className="whitespace-nowrap rounded-full border border-[var(--accent)]/35 bg-[var(--accent-tint)] px-2.5 py-0.5 font-medium text-[var(--accent-ink)] transition-colors hover:bg-[var(--accent)] hover:text-white"
            >
              Strategies
            </a>
          </nav>
        </div>
      </header>

      <main id="top" className="mx-auto max-w-[1320px] px-4 pt-10 pb-24 sm:px-6">
        {/* Editorial Hero Section */}
        <section className="max-w-3xl">
          <p className="font-mono text-xs uppercase tracking-[0.14em] text-[var(--accent)]">
            Singapore–Cambridge GCE A-Level · H2 Chemistry Analytics
          </p>
          <h1 className="font-display mt-3 text-4xl leading-[1.06] font-semibold tracking-tight text-[var(--ink)] sm:text-6xl">
            Five years of
            <br />
            <em className="font-normal text-[var(--accent)] italic">H2 Chemistry papers.</em>
          </h1>
          <p className="font-serif-editorial mt-4 text-lg leading-relaxed text-[var(--ink-2)] sm:text-xl">
            Topic representation, difficulty calibration, and per-paper closeness analytics across
            all {data.meta.jc_count} Singapore Junior Colleges ({data.meta.years_jc[0]}–
            {data.meta.years_jc[data.meta.years_jc.length - 1]} prelims) benchmarked against GCE
            A-Level H2 Chemistry ({data.meta.years_alevel[0]}–
            {data.meta.years_alevel[data.meta.years_alevel.length - 1]}). Every Paper 1, Paper 2,
            and Paper 3 extracted directly from local PDFs.
          </p>
        </section>

        {/* KPI Ribbon */}
        <section className="mt-8 grid grid-cols-2 gap-3 sm:grid-cols-4">
          {[
            {
              label: "Papers Archived",
              value: `${data.meta.total_pdfs}`,
              sub: `${data.meta.readable_pdfs} text-parsed PDFs`,
            },
            {
              label: "Questions Classified",
              value: data.meta.total_questions.toLocaleString(),
              sub: "Across 20 H2 topics",
            },
            {
              label: "Institutions",
              value: `${data.meta.jc_count} JCs + A-Lvl`,
              sub: "Full P1, P2 & P3 coverage",
            },
            {
              label: "Canonical Exam Sets",
              value: `${data.meta.canonical_papers}`,
              sub: "School × Year × Paper",
            },
          ].map((stat) => (
            <div
              key={stat.label}
              className="rounded-xl border border-[var(--line)] bg-[var(--surface)] px-4 py-3.5"
            >
              <div className="font-mono text-[10px] uppercase tracking-wider text-[var(--ink-3)]">
                {stat.label}
              </div>
              <div className="font-display mt-1 text-2xl font-semibold text-[var(--ink)]">
                {stat.value}
              </div>
              <div className="mt-0.5 text-xs text-[var(--ink-2)]">{stat.sub}</div>
            </div>
          ))}
        </section>

        {/* 2026 A-Level Transparency Notice */}
        <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-[var(--line)] bg-[var(--tint)]/75 px-4 py-3 text-xs leading-relaxed text-[var(--ink-2)]">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-[var(--accent)]" />
          <div>
            <strong className="text-[var(--ink)]">Coverage note (2026 A-Level): </strong>
            {data.meta.alevel_2026_note}
          </div>
        </div>

        {/* Theme Legend & Global Granularity Control Bar */}
        <section className="mt-8 flex flex-col gap-3 rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-[var(--ink-3)]">
              5 Syllabus Themes:
            </span>
            {data.themes.map((th) => (
              <span
                key={th.id}
                className="inline-flex items-center gap-1.5 text-xs text-[var(--ink-2)]"
              >
                <span
                  className="h-2.5 w-2.5 rounded-xs"
                  style={{ backgroundColor: th.color }}
                />
                {th.name}
              </span>
            ))}
          </div>

          <div className="flex items-center gap-2 self-start lg:self-auto">
            <span className="text-xs text-[var(--ink-3)]">Bar view:</span>
            <div
              className="inline-flex rounded-lg border border-[var(--line)] bg-[var(--bg)] p-0.5 text-xs"
              role="group"
              aria-label="Topic breakdown granularity"
            >
              <button
                type="button"
                onClick={() => setGranularity("themes")}
                className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                  granularity === "themes"
                    ? "bg-[var(--ink)] text-white"
                    : "text-[var(--ink-2)] hover:text-[var(--ink)]"
                }`}
              >
                5 Super-Themes
              </button>
              <button
                type="button"
                onClick={() => setGranularity("topics")}
                className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                  granularity === "topics"
                    ? "bg-[var(--ink)] text-white"
                    : "text-[var(--ink-2)] hover:text-[var(--ink)]"
                }`}
              >
                All 20 Topics
              </button>
            </div>
          </div>
        </section>

        {/* Quick-Jump School Directory Pills */}
        <section className="mt-4 flex flex-wrap items-center gap-1.5">
          <span className="mr-1 font-mono text-[11px] uppercase tracking-wider text-[var(--ink-3)]">
            Jump to:
          </span>
          {data.school_order.map((code) => (
            <button
              key={code}
              type="button"
              onClick={() => jumpToSchool(code)}
              className={`rounded-full border px-2.5 py-0.5 font-mono text-xs transition-colors ${
                code === "A-Level"
                  ? "border-[var(--accent)] bg-[var(--accent)] font-semibold text-white hover:bg-[var(--accent-ink)]"
                  : "border-[var(--line)] bg-[var(--surface)] text-[var(--ink-2)] hover:border-[var(--accent)] hover:text-[var(--accent)]"
              }`}
            >
              {code}
            </button>
          ))}
        </section>

        {/* ================================================================
            SECTION 1: PER-PAPER CLOSENESS ANALYTICS (SEPARATE P1, P2, P3)
           ================================================================ */}
        <section id="closeness" className="mt-14 scroll-mt-24">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="font-mono text-xs uppercase tracking-[0.14em] text-[var(--accent)]">
                01 · Closeness Analytics — Separate Graph per Paper
              </p>
              <h2 className="font-display mt-1 text-3xl font-semibold tracking-tight text-[var(--ink)]">
                Closeness to A-Level &amp; Each Other
              </h2>
              <p className="mt-1 max-w-2xl text-sm text-[var(--ink-2)]">
                Dedicated difficulty calibration, 20-topic similarity, and school-to-school
                proximity graphs computed independently for Paper 1, Paper 2, and Paper 3.
              </p>
            </div>

            {/* Paper View Filter Tabs */}
            <div
              className="inline-flex self-start rounded-xl border border-[var(--line)] bg-[var(--surface)] p-1 text-xs sm:self-auto"
              role="tablist"
              aria-label="Closeness paper filter"
            >
              {(
                [
                  ["ALL", "All 3 Papers"],
                  ["P1", "Paper 1"],
                  ["P2", "Paper 2"],
                  ["P3", "Paper 3"],
                ] as const
              ).map(([tab, label]) => (
                <button
                  key={tab}
                  type="button"
                  role="tab"
                  aria-selected={closenessTab === tab}
                  onClick={() => setClosenessTab(tab)}
                  className={`rounded-lg px-3 py-1.5 font-medium transition-colors ${
                    closenessTab === tab
                      ? "bg-[var(--accent)] text-white"
                      : "text-[var(--ink-2)] hover:text-[var(--ink)]"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-6 space-y-6">
            {visibleClosenessPapers.map((pcode) => (
              <PaperClosenessPanel
                key={pcode}
                bundle={data.closeness_by_paper[pcode]}
                onJumpToSchool={jumpToSchool}
              />
            ))}
          </div>
        </section>

        {/* ================================================================
            SECTION 2: GCE A-LEVEL BENCHMARK (P1, P2, P3)
           ================================================================ */}
        <section className="mt-16">
          <div className="mb-5">
            <p className="font-mono text-xs uppercase tracking-[0.14em] text-[var(--accent)]">
              02 · National Exam Benchmark
            </p>
            <h2 className="font-display mt-1 text-3xl font-semibold tracking-tight text-[var(--ink)]">
              GCE A-Level H2 Chemistry (2021–2025)
            </h2>
            <p className="mt-1 text-sm text-[var(--ink-2)]">
              Paper 1, Paper 2, and Paper 3 topic distributions across years, used as the baseline
              (Difficulty = 50.0) for all Junior College comparisons below.
            </p>
          </div>

          <SchoolSection
            school={alevel}
            alevel={alevel}
            themes={data.themes}
            topics={data.topics}
            granularity={granularity}
          />
        </section>

        {/* ================================================================
            SECTION 3: ALL 17 SINGAPORE JUNIOR COLLEGES (SEPARATE SECTIONS)
           ================================================================ */}
        <section id="schools" className="mt-16 scroll-mt-24">
          <div className="flex flex-col gap-4 border-b border-[var(--line)] pb-5 md:flex-row md:items-end md:justify-between">
            <div>
              <p className="font-mono text-xs uppercase tracking-[0.14em] text-[var(--accent)]">
                03 · School-by-School Breakdown
              </p>
              <h2 className="font-display mt-1 text-3xl font-semibold tracking-tight text-[var(--ink)]">
                All {data.meta.jc_count} Singapore Junior Colleges
              </h2>
              <p className="mt-1 text-sm text-[var(--ink-2)]">
                Each school has its own section showing Paper 1, Paper 2, and Paper 3 distributions
                across years, with crimson A-Level benchmark ticks on every topic bar.
              </p>
            </div>

            {/* Search & Sort Controls */}
            <div className="flex flex-wrap items-center gap-2">
              <div className="relative">
                <Search className="pointer-events-none absolute top-1/2 left-3 h-3.5 w-3.5 -translate-y-1/2 text-[var(--ink-3)]" />
                <input
                  type="search"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Filter school (e.g. RI, HCI)…"
                  aria-label="Filter junior colleges"
                  className="w-52 rounded-lg border border-[var(--line)] bg-[var(--surface)] py-1.5 pr-3 pl-8 text-xs text-[var(--ink)] placeholder:text-[var(--ink-3)] focus:border-[var(--accent)] focus:outline-none"
                />
              </div>

              <div className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--line)] bg-[var(--surface)] px-2.5 py-1.5 text-xs">
                <SlidersHorizontal className="h-3.5 w-3.5 text-[var(--ink-3)]" />
                <select
                  value={sortBy}
                  onChange={(e) => setSortBy(e.target.value as SortKey)}
                  aria-label="Sort junior colleges"
                  className="bg-transparent text-xs font-medium text-[var(--ink)] focus:outline-none"
                >
                  <option value="default">Archive Order</option>
                  <option value="p1_close">Closest to A-Level (P1)</option>
                  <option value="p2_close">Closest to A-Level (P2)</option>
                  <option value="p3_close">Closest to A-Level (P3)</option>
                  <option value="p1_hard">Hardest Prelim (P1)</option>
                  <option value="p2_hard">Hardest Prelim (P2)</option>
                  <option value="p3_hard">Hardest Prelim (P3)</option>
                  <option value="alpha">Alphabetical (A–Z)</option>
                </select>
              </div>
            </div>
          </div>

          <div className="mt-6 space-y-6">
            {filteredJcs.length > 0 ? (
              filteredJcs.map((code) => (
                <SchoolSection
                  key={code}
                  school={data.schools[code]}
                  alevel={alevel}
                  themes={data.themes}
                  topics={data.topics}
                  granularity={granularity}
                />
              ))
            ) : (
              <div className="archive-panel p-10 text-center text-sm text-[var(--ink-2)]">
                No Junior Colleges match “{searchQuery}”.
              </div>
            )}
          </div>
        </section>

        {/* ================================================================
            SECTION 4: METHODOLOGY & LOCAL REPOSITORY STRUCTURE
           ================================================================ */}
        <section id="methodology" className="mt-16 scroll-mt-24">
          <div className="archive-panel p-6">
            <div className="flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-[var(--accent)]" />
              <h2 className="font-display text-xl font-semibold text-[var(--ink)]">
                Methodology &amp; Local Archive Provenance
              </h2>
            </div>

            <div className="mt-4 grid grid-cols-1 gap-5 text-sm leading-relaxed text-[var(--ink-2)] md:grid-cols-3">
              <div>
                <h3 className="font-mono text-xs font-semibold uppercase tracking-wider text-[var(--ink)]">
                  Difficulty Calibration
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed">{data.meta.methodology.difficulty}</p>
                <p className="mt-2 text-xs leading-relaxed">
                  To eliminate verbosity bias between Question Papers (QP) and Worked Solutions
                  (Ans), empirical paired <code className="font-mono">Ans − QP</code> feature
                  offsets are measured across 50+ matched JC exam pairs per paper and subtracted
                  from Ans-only records before z-scoring.
                </p>
              </div>

              <div>
                <h3 className="font-mono text-xs font-semibold uppercase tracking-wider text-[var(--ink)]">
                  Per-Paper Closeness Metrics
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed">{data.meta.methodology.closeness}</p>
              </div>

              <div>
                <h3 className="font-mono text-xs font-semibold uppercase tracking-wider text-[var(--ink)]">
                  Local Workspace Organization
                </h3>
                <ul className="mt-1.5 space-y-1 font-mono text-[11px] text-[var(--ink-2)]">
                  <li>
                    • <strong>syllabus/</strong> — Official SEAB 9729 &amp; 9476 (2026+) PDFs
                  </li>
                  <li>
                    • <strong>papers/A-Level/2021–2025/</strong> — P1, P2, P3 &amp; Ans keys
                  </li>
                  <li>
                    • <strong>papers/JCs/&lt;JC&gt;/2022–2026/</strong> — 17 JCs × P1–P3 + Ans
                  </li>
                  <li>
                    • <strong>scripts/analyze_papers.py</strong> — Reproducible PyMuPDF pipeline
                  </li>
                  <li>
                    • <strong>scripts/analyze_strategies.py</strong> — 16-strategy census &amp; verified playbook
                  </li>
                </ul>
              </div>
            </div>
          </div>
        </section>

        {/* ================================================================
            SECTION 5 (APPENDED AT BOTTOM): COLLATED ANSWERING STRATEGIES
           ================================================================ */}
        <AnsweringStrategiesSection data={strategies} />

        {/* Footer */}
        <footer className="mt-12 flex flex-col items-center justify-between gap-2 border-t border-[var(--line)] pt-6 text-xs text-[var(--ink-3)] sm:flex-row">
          <span>
            The H2 Chemistry Archive · Personal Study Analytics · Built with Next.js &amp; Tailwind
          </span>
          <a
            href="#top"
            className="inline-flex items-center gap-1 font-mono text-[var(--ink-2)] hover:text-[var(--accent)]"
          >
            Back to top <ArrowUpRight className="h-3 w-3" />
          </a>
        </footer>
      </main>
    </div>
  );
}
