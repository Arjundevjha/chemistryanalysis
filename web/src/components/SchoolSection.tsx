"use client";

import React, { useState } from "react";
import { ChevronDown, ChevronUp, FileText } from "lucide-react";
import type { PaperCode, SchoolAnalytics, ThemeDef, TopicDef } from "@/types/analytics";
import { TopicPaperCard } from "./TopicPaperCard";

interface SchoolSectionProps {
  school: SchoolAnalytics;
  alevel: SchoolAnalytics;
  themes: ThemeDef[];
  topics: TopicDef[];
  granularity: "themes" | "topics";
}

export function SchoolSection({
  school,
  alevel,
  themes,
  topics,
  granularity,
}: SchoolSectionProps) {
  const [showSamples, setShowSamples] = useState(false);

  const papers: PaperCode[] = ["P1", "P2", "P3"];
  // Show balanced samples across Paper 1, Paper 2, and Paper 3 (3 per paper = up to 9)
  const allSamples = papers.flatMap((p) =>
    school.papers[p].samples.slice(0, 3).map((s) => ({ ...s, paper: p }))
  );

  const yearsRange =
    school.years_covered.length > 0
      ? `${school.years_covered[0]}–${school.years_covered[school.years_covered.length - 1]}`
      : "—";

  return (
    <section
      id={`school-${school.code}`}
      className={`scroll-mt-24 rounded-2xl border p-5 sm:p-6 ${
        school.is_alevel
          ? "border-[var(--accent)]/35 bg-gradient-to-b from-[var(--accent-tint)]/45 to-[var(--surface)] shadow-[var(--shadow)]"
          : "archive-panel"
      }`}
    >
      {/* School Section Header */}
      <div className="flex flex-col gap-3 border-b border-[var(--line)] pb-4 md:flex-row md:items-end md:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center rounded-md px-2.5 py-0.5 font-mono text-xs font-bold tracking-wide ${
                school.is_alevel
                  ? "bg-[var(--accent)] text-white"
                  : "bg-[var(--ink)] text-white"
              }`}
            >
              {school.code}
            </span>
            <span className="font-mono text-xs text-[var(--ink-3)]">
              {yearsRange} · {school.pdf_count} PDFs · {school.total_questions} classified questions
            </span>
          </div>
          <h3 className="font-display mt-1.5 text-2xl font-semibold tracking-tight text-[var(--ink)]">
            {school.name}
          </h3>
        </div>

        {/* Per-paper closeness summary strip */}
        <div className="flex flex-wrap items-center gap-2">
          {papers.map((p) => {
            const po = school.papers[p];
            const cl = po.closeness_to_alevel;
            return (
              <div
                key={p}
                className="flex items-center gap-1.5 rounded-lg border border-[var(--line)] bg-[var(--bg)] px-2.5 py-1 font-mono text-[11px]"
              >
                <span className="font-semibold text-[var(--ink)]">{p}</span>
                <span className="text-[var(--ink-3)]">·</span>
                {school.is_alevel ? (
                  <span className="text-[var(--accent)]">Diff 50.0</span>
                ) : cl ? (
                  <>
                    <span className="text-[var(--accent-ink)] font-semibold">
                      {cl.combined_closeness.toFixed(0)}%
                    </span>
                    <span className="text-[var(--ink-3)]">
                      (Δ{cl.difficulty_delta >= 0 ? "+" : ""}
                      {cl.difficulty_delta.toFixed(1)})
                    </span>
                  </>
                ) : (
                  <span className="text-[var(--ink-3)]">—</span>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Paper 1 -> Graph, Paper 2 -> Graph, Paper 3 -> Graph */}
      <div className="mt-5 grid grid-cols-1 gap-4 xl:grid-cols-3">
        {papers.map((pcode) => (
          <TopicPaperCard
            key={pcode}
            schoolCode={school.code}
            isALevel={school.is_alevel}
            paper={school.papers[pcode]}
            alevelPaper={alevel.papers[pcode]}
            themes={themes}
            topics={topics}
            granularity={granularity}
          />
        ))}
      </div>

      {/* Expandable Sample Extracted Questions Drawer */}
      {allSamples.length > 0 && (
        <div className="mt-4 border-t border-[var(--line)] pt-3">
          <button
            type="button"
            onClick={() => setShowSamples((prev) => !prev)}
            className="inline-flex items-center gap-1.5 font-mono text-xs font-medium text-[var(--ink-2)] hover:text-[var(--accent)]"
          >
            <FileText className="h-3.5 w-3.5" />
            {showSamples ? "Hide" : "Inspect"} sample extracted questions ({allSamples.length})
            {showSamples ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
          </button>

          {showSamples && (
            <div className="mt-3 grid grid-cols-1 gap-2.5 md:grid-cols-2 lg:grid-cols-3">
              {allSamples.slice(0, 9).map((s, idx) => (
                <div
                  key={`${s.paper}-${s.year}-${s.num}-${idx}`}
                  className="rounded-lg border border-[var(--line)] bg-[var(--bg)] p-3 text-xs"
                >
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="rounded bg-[var(--tint)] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[var(--ink)]">
                      {s.year} {s.paper} Q{s.num}
                    </span>
                    <span className="rounded bg-[var(--accent-tint)] px-1.5 py-0.5 font-mono text-[10px] font-medium text-[var(--accent-ink)]">
                      {s.topic_name}
                    </span>
                    {s.cross_topics.map((ct) => (
                      <span
                        key={ct}
                        className="rounded border border-[var(--line)] px-1.5 py-0.5 font-mono text-[9.5px] text-[var(--ink-3)]"
                      >
                        +{ct}
                      </span>
                    ))}
                  </div>
                  <p className="font-serif-editorial mt-2 line-clamp-3 leading-relaxed text-[var(--ink-2)]">
                    “{s.snippet}…”
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
