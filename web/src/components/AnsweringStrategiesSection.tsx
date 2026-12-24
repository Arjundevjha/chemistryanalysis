"use client";

import React, { useMemo, useState } from "react";
import {
  AlertTriangle,
  BookMarked,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Compass,
  Eye,
  EyeOff,
  FileCheck2,
  Lightbulb,
  ListChecks,
  Search,
  Sparkles,
} from "lucide-react";
import type { PaperCode } from "@/types/analytics";
import type {
  AnsweringStrategy,
  PillarId,
  StrategiesDataset,
  StrategyExample,
} from "@/types/strategies";
import { StrategyDiagram } from "./StrategyDiagrams";

interface AnsweringStrategiesSectionProps {
  data: StrategiesDataset;
}

const MARK_TAG_RE = /(\[(?:[BMAC]\d(?:[\s,/]+[BMAC]\d)*)\])/g;
const MARK_TAG_EXACT_RE = /^\[[BMAC]\d(?:[\s,/]+[BMAC]\d)*\]$/;

/** Render text with SEAB mark-scheme tags ([B1], [M1], [M1 A1], etc.) styled as subtle monospace pills. */
function renderWithMarkTags(text: string): React.ReactNode {
  const parts = text.split(MARK_TAG_RE);
  return parts.map((part, idx) => {
    if (MARK_TAG_EXACT_RE.test(part)) {
      return (
        <span
          key={idx}
          className="mx-0.5 inline-block rounded border border-[var(--accent)]/25 bg-[var(--accent-tint)] px-1 py-0 font-mono text-[10px] font-semibold text-[var(--accent-ink)] align-baseline"
        >
          {part}
        </span>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

interface ExampleCardProps {
  example: StrategyExample;
  index: number;
  isSolutionOpen: boolean;
  onToggleSolution: () => void;
}

function ExampleCard({
  example,
  index,
  isSolutionOpen,
  onToggleSolution,
}: ExampleCardProps) {
  return (
    <article className="flex flex-col rounded-xl border border-[var(--line)] bg-[var(--bg)]/85 p-4 transition-colors hover:border-[var(--line-2)]">
      {/* Example Provenance Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line)] pb-2.5">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="rounded bg-[var(--ink)] px-2 py-0.5 font-mono text-[10px] font-bold tracking-wide text-white">
            EX {index + 1}
          </span>
          <span className="font-mono text-[11px] font-semibold text-[var(--ink)]">
            {example.source}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <span className="rounded-full border border-[var(--line)] bg-[var(--surface)] px-2 py-0.5 font-mono text-[10px] text-[var(--ink-2)]">
            {example.topic}
          </span>
          <span className="rounded-full bg-[var(--accent-tint)] px-2 py-0.5 font-mono text-[10px] font-semibold text-[var(--accent-ink)]">
            {example.marks} {example.marks === 1 ? "mark" : "marks"}
          </span>
        </div>
      </div>

      {/* Verbatim / Self-Contained Question Stem */}
      <div className="mt-3 rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3.5">
        <div className="font-mono text-[10px] font-semibold uppercase tracking-wider text-[var(--ink-3)]">
          Question
        </div>
        {example.diagram_id && <StrategyDiagram id={example.diagram_id} />}
        <p className="font-serif-editorial mt-1.5 whitespace-pre-line text-[13.5px] leading-relaxed text-[var(--ink)]">
          {example.question}
        </p>
      </div>

      {/* Reveal / Hide Worked Solution Control */}
      <div className="mt-3 flex items-center justify-between gap-2">
        <button
          type="button"
          onClick={onToggleSolution}
          aria-expanded={isSolutionOpen}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--line)] bg-[var(--surface)] px-2.5 py-1 font-mono text-[11px] font-medium text-[var(--accent-ink)] transition-colors hover:border-[var(--accent)] hover:bg-[var(--accent-tint)]"
        >
          {isSolutionOpen ? (
            <>
              <ChevronUp className="h-3.5 w-3.5" />
              Hide Worked Solution
            </>
          ) : (
            <>
              <ChevronDown className="h-3.5 w-3.5" />
              Reveal Worked Solution
            </>
          )}
        </button>

        <span
          className="truncate font-mono text-[10px] text-[var(--ink-3)]"
          title={`QP: papers/${example.qp_file} | Ans: papers/${example.ans_file}`}
        >
          {example.school} {example.year} {example.paper} Q{example.question_num}
        </span>
      </div>

      {/* Worked Solution Body */}
      {isSolutionOpen && (
        <div className="mt-3 space-y-2.5 rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3.5">
          <div className="flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-[var(--accent)]">
            <FileCheck2 className="h-3.5 w-3.5" />
            Worked Solution (Mark-Scheme Aligned)
          </div>

          {example.diagram_solution_id && (
            <StrategyDiagram id={example.diagram_solution_id} />
          )}

          <ol className="space-y-2 text-xs leading-relaxed text-[var(--ink-2)]">
            {example.solution_steps.map((step, sIdx) => (
              <li key={sIdx} className="flex items-start gap-2">
                <span className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-[var(--tint)] font-mono text-[10px] font-semibold text-[var(--ink)]">
                  {sIdx + 1}
                </span>
                <span className="min-w-0 flex-1 break-words text-[var(--ink)]">
                  {renderWithMarkTags(step)}
                </span>
              </li>
            ))}
          </ol>

          {/* Final Answer Banner */}
          <div className="rounded-md border border-[var(--accent)]/25 bg-[var(--accent-tint)]/70 px-3 py-2 text-xs">
            <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-[var(--accent-ink)]">
              Final Answer:{" "}
            </span>
            <span className="font-medium text-[var(--ink)]">
              {example.final_answer}
            </span>
          </div>

          {/* Examiner / Strategy Note */}
          <div className="flex items-start gap-2 rounded-md border border-[var(--line)] bg-[var(--tint)]/65 px-3 py-2 text-[11.5px] leading-relaxed text-[var(--ink-2)]">
            <Lightbulb className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--accent)]" />
            <span>
              <strong className="text-[var(--ink)]">Strategy &amp; Marker Note: </strong>
              {example.examiner_note}
            </span>
          </div>

          {/* Local File Provenance */}
          <div className="break-words pt-0.5 font-mono text-[9.5px] text-[var(--ink-3)]">
            Verified from: <span className="text-[var(--ink-2)]">papers/{example.qp_file}</span> &amp;{" "}
            <span className="text-[var(--ink-2)]">papers/{example.ans_file}</span>
          </div>
        </div>
      )}
    </article>
  );
}

interface StrategyCardProps {
  strategy: AnsweringStrategy;
  hiddenSolutions: Record<string, boolean>;
  onToggleSolution: (exampleId: string) => void;
}

function StrategyCard({
  strategy,
  hiddenSolutions,
  onToggleSolution,
}: StrategyCardProps) {
  return (
    <section
      id={`strategy-${strategy.id}`}
      className="archive-panel scroll-mt-24 p-5 sm:p-6"
    >
      {/* Card Header */}
      <div className="flex flex-col gap-3 border-b border-[var(--line)] pb-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="max-w-3xl">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className="inline-flex items-center rounded-md px-2.5 py-0.5 font-mono text-xs font-bold tracking-wide text-white"
              style={{ backgroundColor: strategy.pillar_color }}
            >
              {strategy.id}
            </span>
            <span className="rounded-full border border-[var(--line)] bg-[var(--tint)] px-2.5 py-0.5 font-mono text-[10.5px] font-medium text-[var(--ink-2)]">
              Pillar {strategy.pillar_roman} · {strategy.pillar_name}
            </span>
            <div className="flex items-center gap-1">
              {strategy.papers.map((p) => (
                <span
                  key={p}
                  className="rounded border border-[var(--line)] bg-[var(--bg)] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[var(--ink)]"
                >
                  {p}
                </span>
              ))}
            </div>
          </div>

          <h3 className="font-display mt-2 text-2xl font-semibold tracking-tight text-[var(--ink)]">
            {strategy.title}
          </h3>
          <p className="font-serif-editorial mt-1 text-sm leading-relaxed text-[var(--ink-2)] sm:text-[15px]">
            {strategy.tagline}
          </p>
        </div>

        {/* Empirical Prevalence Metrics */}
        <div className="flex shrink-0 flex-col items-start gap-1.5 lg:items-end">
          <div className="inline-flex items-baseline gap-2 rounded-xl border border-[var(--line)] bg-[var(--bg)] px-3 py-1.5">
            <span className="font-display text-xl font-semibold text-[var(--ink)]">
              {strategy.stats.appearance_count}
            </span>
            <span className="font-mono text-[11px] text-[var(--ink-2)]">
              qns ({strategy.stats.share_pct.toFixed(1)}% of corpus)
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-1.5 font-mono text-[10.5px] text-[var(--ink-3)]">
            <span className="rounded bg-[var(--tint)] px-1.5 py-0.5 text-[var(--ink-2)]">
              P1: {strategy.stats.by_paper.P1}
            </span>
            <span className="rounded bg-[var(--tint)] px-1.5 py-0.5 text-[var(--ink-2)]">
              P2: {strategy.stats.by_paper.P2}
            </span>
            <span className="rounded bg-[var(--tint)] px-1.5 py-0.5 text-[var(--ink-2)]">
              P3: {strategy.stats.by_paper.P3}
            </span>
          </div>
        </div>
      </div>

      {/* Top Chapters & RI Notes Grounding Bar */}
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[11px] text-[var(--ink-2)]">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="font-mono text-[10px] font-semibold uppercase tracking-wider text-[var(--ink-3)]">
            Highest-Yield Chapters:
          </span>
          {strategy.stats.top_topics.map((tp) => (
            <span
              key={tp.name}
              className="rounded-full border border-[var(--line)] bg-[var(--bg)] px-2 py-0.5 font-mono text-[10px] text-[var(--ink-2)]"
            >
              {tp.name} ({tp.count})
            </span>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="font-mono text-[10px] font-semibold uppercase tracking-wider text-[var(--ink-3)]">
            Syllabus Scope:
          </span>
          <span className="font-mono text-[10.5px] text-[var(--ink-2)]">
            {strategy.notes_chapters.join(" · ")}
          </span>
        </div>
      </div>

      {/* 3-Column Strategy Blueprint */}
      <div className="mt-5 grid grid-cols-1 gap-4 lg:grid-cols-3">
        {/* Col 1: Trigger Cues */}
        <div className="rounded-xl border border-[var(--line)] bg-[var(--bg)]/60 p-4">
          <div className="flex items-center gap-1.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-[var(--ink)]">
            <Compass className="h-3.5 w-3.5 text-[var(--accent)]" />
            1. Trigger Cues (Spot It)
          </div>
          <ul className="mt-2.5 space-y-2 text-xs leading-relaxed text-[var(--ink-2)]">
            {strategy.trigger_cues.map((cue, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <span
                  className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full"
                  style={{ backgroundColor: strategy.pillar_color }}
                />
                <span>{cue}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Col 2: Answering Algorithm */}
        <div className="rounded-xl border border-[var(--line)] bg-[var(--bg)]/60 p-4">
          <div className="flex items-center gap-1.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-[var(--ink)]">
            <ListChecks className="h-3.5 w-3.5 text-[var(--accent)]" />
            2. Step-by-Step Algorithm
          </div>
          <ol className="mt-2.5 space-y-2 text-xs leading-relaxed text-[var(--ink-2)]">
            {(() => {
              let stepNum = 0;
              return strategy.step_by_step.map((rawStep, idx) => {
                const isSubItem = /^\s{2,}(?:•|\d+\.)\s*/.test(rawStep);
                if (isSubItem) {
                  const subText = rawStep.replace(/^\s{2,}(?:•\s*)?/, "");
                  return (
                    <li key={idx} className="flex items-start gap-2 pl-4 text-[11.5px] text-[var(--ink-2)]">
                      <span className="mt-0.5 font-mono text-[10px] font-semibold text-[var(--ink-3)]">
                        ›
                      </span>
                      <span>{subText}</span>
                    </li>
                  );
                }
                stepNum += 1;
                const cleaned = rawStep.replace(/^Step\s+\d+\s*(?:[—–-]\s*)?/i, "");
                return (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="mt-0.5 font-mono text-[10px] font-bold text-[var(--accent)]">
                      {String(stepNum).padStart(2, "0")}.
                    </span>
                    <span className="text-[var(--ink)]">{cleaned}</span>
                  </li>
                );
              });
            })()}
          </ol>
        </div>

        {/* Col 3: Mark-Scheme Rules + Common Examiner Traps */}
        <div className="flex flex-col gap-3">
          <div className="rounded-xl border border-[#5C8534]/25 bg-[#f4f7ef] p-3.5">
            <div className="flex items-center gap-1.5 font-mono text-[10.5px] font-semibold uppercase tracking-wider text-[#38541e]">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Mark-Scheme Non-Negotiables
            </div>
            <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-[#2c3b1e]">
              {strategy.mark_scheme_rules.map((rule, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <span className="mt-1 font-bold">•</span>
                  <span>{rule}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-xl border border-[var(--accent)]/25 bg-[var(--accent-tint)]/55 p-3.5">
            <div className="flex items-center gap-1.5 font-mono text-[10.5px] font-semibold uppercase tracking-wider text-[var(--accent-ink)]">
              <AlertTriangle className="h-3.5 w-3.5" />
              Common Examiner Traps
            </div>
            <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-[#4f1721]">
              {strategy.common_traps.map((trap, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <span className="mt-1 font-bold">×</span>
                  <span>{trap}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>

      {/* 2 Worked Examples Grid */}
      <div className="mt-5 border-t border-[var(--line)] pt-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-[var(--ink)]">
            <BookMarked className="h-3.5 w-3.5 text-[var(--accent)]" />
            2 Worked Example Questions &amp; Official-Key Solutions
          </div>
          <span className="font-mono text-[10.5px] text-[var(--ink-3)]">
            Verified directly against local QP &amp; Answer Key PDFs
          </span>
        </div>

        <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
          {strategy.examples.map((ex, idx) => (
            <ExampleCard
              key={ex.id}
              example={ex}
              index={idx}
              isSolutionOpen={!hiddenSolutions[ex.id]}
              onToggleSolution={() => onToggleSolution(ex.id)}
            />
          ))}
        </div>
      </div>
    </section>
  );
}

export function AnsweringStrategiesSection({ data }: AnsweringStrategiesSectionProps) {
  const [selectedPillar, setSelectedPillar] = useState<"ALL" | PillarId>("ALL");
  const [selectedPaper, setSelectedPaper] = useState<"ALL" | PaperCode>("ALL");
  const [query, setQuery] = useState("");
  const [hiddenSolutions, setHiddenSolutions] = useState<Record<string, boolean>>({});
  const [hoveredBarId, setHoveredBarId] = useState<string | null>(null);

  const allExampleIds = useMemo(
    () => data.strategies.flatMap((s) => s.examples.map((e) => e.id)),
    [data.strategies]
  );

  const hiddenCount = useMemo(
    () => allExampleIds.filter((id) => hiddenSolutions[id]).length,
    [allExampleIds, hiddenSolutions]
  );
  const allHidden = hiddenCount === allExampleIds.length && allExampleIds.length > 0;

  const toggleAllSolutions = () => {
    if (allHidden) {
      setHiddenSolutions({});
    } else {
      const next: Record<string, boolean> = {};
      for (const id of allExampleIds) {
        next[id] = true;
      }
      setHiddenSolutions(next);
    }
  };

  const toggleSingleSolution = (exampleId: string) => {
    setHiddenSolutions((prev) => ({
      ...prev,
      [exampleId]: !prev[exampleId],
    }));
  };

  const barValue = (st: AnsweringStrategy) =>
    selectedPaper === "ALL"
      ? st.stats.appearance_count
      : st.stats.by_paper[selectedPaper];

  const sortedByPrevalence = useMemo(
    () =>
      [...data.strategies].sort((a, b) => {
        const diff =
          (selectedPaper === "ALL"
            ? b.stats.appearance_count
            : b.stats.by_paper[selectedPaper]) -
          (selectedPaper === "ALL"
            ? a.stats.appearance_count
            : a.stats.by_paper[selectedPaper]);
        return diff !== 0 ? diff : a.id.localeCompare(b.id);
      }),
    [data.strategies, selectedPaper]
  );

  const maxCount = useMemo(
    () =>
      Math.max(
        1,
        ...data.strategies.map((s) =>
          selectedPaper === "ALL"
            ? s.stats.appearance_count
            : s.stats.by_paper[selectedPaper]
        )
      ),
    [data.strategies, selectedPaper]
  );

  const hasActiveFilters =
    selectedPillar !== "ALL" || selectedPaper !== "ALL" || query.trim() !== "";

  const resetFilters = () => {
    setSelectedPillar("ALL");
    setSelectedPaper("ALL");
    setQuery("");
  };

  const filteredStrategies = useMemo(() => {
    const q = query.trim().toLowerCase();
    return data.strategies.filter((st) => {
      if (selectedPillar !== "ALL" && st.pillar !== selectedPillar) return false;
      if (selectedPaper !== "ALL" && !st.papers.includes(selectedPaper)) return false;
      if (!q) return true;
      const haystack = [
        st.id,
        st.title,
        st.tagline,
        st.pillar_name,
        ...st.trigger_cues,
        ...st.step_by_step,
        ...st.mark_scheme_rules,
        ...st.common_traps,
        ...st.notes_chapters,
        ...st.stats.top_topics.map((t) => t.name),
        ...st.examples.flatMap((e) => [
          e.source,
          e.school,
          e.topic,
          e.question,
          e.final_answer,
          ...e.solution_steps,
        ]),
      ]
        .join(" ")
        .toLowerCase();
      return haystack.includes(q);
    });
  }, [data.strategies, selectedPillar, selectedPaper, query]);

  const jumpToStrategy = (sid: string) => {
    setSelectedPillar("ALL");
    setSelectedPaper("ALL");
    setQuery("");
    // Wait two animation frames so cleared filters commit to DOM before scrolling
    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        const el = document.getElementById(`strategy-${sid}`);
        if (el) {
          el.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
    });
  };

  return (
    <section id="strategies" className="mt-16 scroll-mt-24">
      {/* Editorial Section Heading */}
      <div className="border-t-2 border-[var(--ink)] pt-8">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-3xl">
            <p className="font-mono text-xs uppercase tracking-[0.14em] text-[var(--accent)]">
              05 · Answering Strategies Playbook — Notes, Questions &amp; Answer Keys
            </p>
            <h2 className="font-display mt-1.5 text-3xl font-semibold tracking-tight text-[var(--ink)] sm:text-4xl">
              {data.meta.total_strategies} H2 Chemistry Answering Strategies
            </h2>
            <p className="font-serif-editorial mt-2 text-base leading-relaxed text-[var(--ink-2)]">
              An orthogonal, technique-first taxonomy distilled from SEAB Syllabuses 9729 &amp; 9476,{" "}
              {data.meta.total_questions_scanned.toLocaleString()} archived questions, and matched
              official answer keys across Paper 1, Paper 2, and Paper 3. Every strategy includes exact
              trigger cues, a repeatable answering algorithm, mark-scheme rules, examiner pitfalls,
              and <strong className="font-semibold text-[var(--ink)]">2 verified worked examples</strong>.
            </p>
          </div>

          {/* Study Mode vs Self-Test Mode Button */}
          <button
            type="button"
            onClick={toggleAllSolutions}
            className={`inline-flex shrink-0 items-center gap-2 self-start rounded-xl border px-3.5 py-2 font-mono text-xs font-medium transition-colors lg:self-auto ${
              allHidden
                ? "border-[var(--accent)] bg-[var(--accent)] text-white hover:bg-[var(--accent-ink)]"
                : "border-[var(--line)] bg-[var(--surface)] text-[var(--ink)] hover:border-[var(--accent)] hover:text-[var(--accent)]"
            }`}
          >
            {allHidden ? (
              <>
                <Eye className="h-3.5 w-3.5" />
                Show All {data.meta.total_examples} Solutions (Study Mode)
              </>
            ) : (
              <>
                <EyeOff className="h-3.5 w-3.5" />
                Hide All Solutions
                {hiddenCount > 0
                  ? ` (${hiddenCount}/${data.meta.total_examples} hidden)`
                  : " (Self-Test Mode)"}
              </>
            )}
          </button>
        </div>

        {/* 4-Card Strategy KPI Strip */}
        <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
          {[
            {
              label: "Answering Strategies",
              value: `${data.meta.total_strategies}`,
              sub: "4 Pillars × 4 core playbooks",
            },
            {
              label: "Worked Examples",
              value: `${data.meta.total_examples}`,
              sub: `2 per strategy · ${data.meta.unique_example_schools} JCs`,
            },
            {
              label: "Corpus Audited",
              value: data.meta.total_questions_scanned.toLocaleString(),
              sub: `${data.meta.direct_match_pct}% direct pattern match`,
            },
            {
              label: "Grounded Sources",
              value: `${data.meta.notes_chapters_mined} Topics`,
              sub: `${data.meta.canonical_exam_sets} canonical exam sets`,
            },
          ].map((stat) => (
            <div
              key={stat.label}
              className="rounded-xl border border-[var(--line)] bg-[var(--surface)] px-4 py-3"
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
        </div>
      </div>

      {/* Empirical Corpus Prevalence Distribution Chart */}
      <div className="archive-panel mt-6 p-5 sm:p-6">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <div className="flex items-center gap-1.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-[var(--accent)]">
              <Sparkles className="h-3.5 w-3.5" />
              Empirical Strategy Prevalence{" "}
              {selectedPaper === "ALL"
                ? `Across All ${data.meta.total_questions_scanned.toLocaleString()} Questions`
                : `— ${selectedPaper} Breakdown`}
            </div>
            <p className="mt-1 text-xs leading-relaxed text-[var(--ink-2)]">
              Click any bar to jump directly to its full playbook and 2 worked examples. Multi-part
              Paper 2 &amp; Paper 3 questions often invoke 2–3 strategies across sub-parts.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-[11px] text-[var(--ink-2)]">
            {data.pillars.map((p) => (
              <span key={p.id} className="inline-flex items-center gap-1.5">
                <span
                  className="h-2.5 w-2.5 rounded-xs"
                  style={{ backgroundColor: p.color }}
                />
                Pillar {p.roman}
              </span>
            ))}
          </div>
        </div>

        <div
          className="mt-4 grid grid-cols-1 gap-x-6 gap-y-2 md:grid-cols-2"
          onMouseLeave={() => setHoveredBarId(null)}
        >
          {sortedByPrevalence.map((st) => {
            const countVal = barValue(st);
            const pctWidth = countVal === 0 ? 0 : Math.max(4, (countVal / maxCount) * 100);
            const isHovered = hoveredBarId === st.id;
            const matchesPillar =
              selectedPillar === "ALL" || st.pillar === selectedPillar;
            return (
              <button
                key={st.id}
                type="button"
                onClick={() => jumpToStrategy(st.id)}
                onMouseEnter={() => setHoveredBarId(st.id)}
                onMouseLeave={() => setHoveredBarId(null)}
                className={`group flex flex-col gap-1 rounded-lg border px-2.5 py-2 text-left transition-colors ${
                  isHovered
                    ? "border-[var(--accent)]/40 bg-[var(--tint)]/75"
                    : "border-transparent hover:bg-[var(--tint)]/50"
                } ${!matchesPillar || countVal === 0 ? "opacity-45" : ""}`}
              >
                <div className="flex items-baseline justify-between gap-2">
                  <div className="flex min-w-0 items-center gap-1.5">
                    <span
                      className="shrink-0 rounded px-1.5 py-0.5 font-mono text-[10px] font-bold text-white"
                      style={{ backgroundColor: st.pillar_color }}
                    >
                      {st.id}
                    </span>
                    <span className="truncate text-xs font-medium text-[var(--ink)] group-hover:text-[var(--accent)]">
                      {st.title}
                    </span>
                  </div>
                  <span className="shrink-0 font-mono text-[11px] text-[var(--ink-2)]">
                    <strong className="text-[var(--ink)]">{countVal}</strong>{" "}
                    {selectedPaper === "ALL"
                      ? `(${st.stats.share_pct.toFixed(1)}%)`
                      : `in ${selectedPaper}`}
                  </span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-[var(--tint)]">
                  <div
                    className="h-full rounded-full transition-all"
                    style={{
                      width: `${pctWidth}%`,
                      backgroundColor: st.pillar_color,
                      opacity: hoveredBarId && !isHovered ? 0.55 : 0.92,
                    }}
                  />
                </div>
                <div className="flex items-center justify-between font-mono text-[9.5px] text-[var(--ink-3)]">
                  <span>
                    P1: {st.stats.by_paper.P1} · P2: {st.stats.by_paper.P2} · P3:{" "}
                    {st.stats.by_paper.P3}
                  </span>
                  <span className="truncate">
                    Top: {st.stats.top_topics[0]?.name ?? "Cross-Topic"}
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Filter & Quick-Jump Controls */}
      <div className="mt-6 flex flex-col gap-3 rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          {/* Pillar Filter Tabs */}
          <div
            className="flex flex-wrap items-center gap-1.5"
            role="tablist"
            aria-label="Filter strategies by pillar"
          >
            <button
              type="button"
              role="tab"
              aria-selected={selectedPillar === "ALL"}
              onClick={() => setSelectedPillar("ALL")}
              className={`rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors ${
                selectedPillar === "ALL"
                  ? "bg-[var(--ink)] text-white"
                  : "border border-[var(--line)] bg-[var(--bg)] text-[var(--ink-2)] hover:text-[var(--ink)]"
              }`}
            >
              All ({data.strategies.length})
            </button>
            {data.pillars.map((p) => {
              const active = selectedPillar === p.id;
              return (
                <button
                  key={p.id}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  onClick={() => setSelectedPillar(p.id)}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors ${
                    active
                      ? "text-white"
                      : "border border-[var(--line)] bg-[var(--bg)] text-[var(--ink-2)] hover:text-[var(--ink)]"
                  }`}
                  style={active ? { backgroundColor: p.color } : undefined}
                >
                  {!active && (
                    <span
                      className="h-2 w-2 rounded-full"
                      style={{ backgroundColor: p.color }}
                    />
                  )}
                  Pillar {p.roman}: {p.name.split(",")[0]}
                </button>
              );
            })}
          </div>

          {/* Paper Filter + Search */}
          <div className="flex flex-wrap items-center gap-2">
            <div
              className="inline-flex rounded-lg border border-[var(--line)] bg-[var(--bg)] p-0.5 text-xs"
              role="group"
              aria-label="Filter strategies by paper"
            >
              {(["ALL", "P1", "P2", "P3"] as const).map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setSelectedPaper(p)}
                  className={`rounded-md px-2 py-1 font-mono text-[11px] font-medium transition-colors ${
                    selectedPaper === p
                      ? "bg-[var(--accent)] text-white"
                      : "text-[var(--ink-2)] hover:text-[var(--ink)]"
                  }`}
                >
                  {p === "ALL" ? "All" : p}
                </button>
              ))}
            </div>

            <div className="relative">
              <Search className="pointer-events-none absolute top-1/2 left-2.5 h-3.5 w-3.5 -translate-y-1/2 text-[var(--ink-3)]" />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search strategy, law, topic, JC…"
                aria-label="Search answering strategies"
                className="w-56 rounded-lg border border-[var(--line)] bg-[var(--bg)] py-1.5 pr-3 pl-8 text-xs text-[var(--ink)] placeholder:text-[var(--ink-3)] focus:border-[var(--accent)] focus:outline-none"
              />
            </div>
          </div>
        </div>

        {/* Quick-Jump S01-S16 Pills + Live Match Count */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--line)] pt-3">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="mr-1 font-mono text-[10.5px] uppercase tracking-wider text-[var(--ink-3)]">
              Jump:
            </span>
            {data.strategies.map((st) => (
              <button
                key={st.id}
                type="button"
                onClick={() => jumpToStrategy(st.id)}
                title={`${st.id}: ${st.title}`}
                className="inline-flex items-center gap-1 rounded-full border border-[var(--line)] bg-[var(--bg)] px-2 py-0.5 font-mono text-[11px] text-[var(--ink-2)] transition-colors hover:border-[var(--accent)] hover:text-[var(--accent)]"
              >
                <span
                  className="h-1.5 w-1.5 rounded-full"
                  style={{ backgroundColor: st.pillar_color }}
                />
                {st.id}
              </button>
            ))}
          </div>
          <div className="flex items-center gap-2 font-mono text-[11px] text-[var(--ink-3)]">
            <span data-testid="strategies-visible-count">
              Showing {filteredStrategies.length} of {data.strategies.length}
            </span>
            {hasActiveFilters && (
              <button
                type="button"
                onClick={resetFilters}
                className="rounded border border-[var(--line)] bg-[var(--bg)] px-2 py-0.5 text-[10.5px] font-medium text-[var(--accent-ink)] transition-colors hover:border-[var(--accent)] hover:bg-[var(--accent-tint)]"
              >
                Reset filters
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Collated Strategy Cards */}
      <div className="mt-6 space-y-6">
        {filteredStrategies.length > 0 ? (
          filteredStrategies.map((st) => (
            <StrategyCard
              key={st.id}
              strategy={st}
              hiddenSolutions={hiddenSolutions}
              onToggleSolution={toggleSingleSolution}
            />
          ))
        ) : (
          <div className="archive-panel flex flex-col items-center gap-3 p-10 text-center text-sm text-[var(--ink-2)]">
            <p>
              {query.trim()
                ? `No answering strategies match “${query.trim()}” with the current filters.`
                : "No answering strategies match the selected pillar and paper filters."}
            </p>
            <button
              type="button"
              onClick={resetFilters}
              className="rounded-lg border border-[var(--accent)]/40 bg-[var(--accent-tint)] px-3 py-1.5 font-mono text-xs font-medium text-[var(--accent-ink)] transition-colors hover:bg-[var(--accent)] hover:text-white"
            >
              Reset all filters
            </button>
          </div>
        )}
      </div>

      {/* Methodology Footnote */}
      <p className="mt-5 font-mono text-[11px] leading-relaxed text-[var(--ink-3)]">
        Note: {data.meta.note}
      </p>
    </section>
  );
}
