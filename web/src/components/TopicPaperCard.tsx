"use client";

import React, { useState } from "react";
import type { PaperAnalytics, PaperCode, ThemeDef, TopicDef } from "@/types/analytics";

const PAPER_TITLES: Record<PaperCode, { label: string; subtitle: string }> = {
  P1: { label: "Paper 1", subtitle: "Multiple Choice · 30 Qns" },
  P2: { label: "Paper 2", subtitle: "Structured & Data-Based" },
  P3: { label: "Paper 3", subtitle: "Free Response (Sec A & B)" },
};

interface TopicPaperCardProps {
  schoolCode: string;
  isALevel: boolean;
  paper: PaperAnalytics;
  alevelPaper: PaperAnalytics;
  themes: ThemeDef[];
  topics: TopicDef[];
  granularity: "themes" | "topics";
}

export function TopicPaperCard({
  schoolCode,
  isALevel,
  paper,
  alevelPaper,
  themes,
  topics,
  granularity,
}: TopicPaperCardProps) {
  const [hoveredYear, setHoveredYear] = useState<string | null>(null);
  const years = Object.keys(paper.by_year).sort();
  const meta = PAPER_TITLES[paper.paper];
  const closeness = paper.closeness_to_alevel;

  const diffMean = paper.difficulty.mean;
  const diffDelta = closeness ? closeness.difficulty_delta : 0;

  // Stacked column chart geometry
  const chartW = 320;
  const chartH = 148;
  const padTop = 10;
  const padBottom = 26;
  const plotH = chartH - padTop - padBottom;
  const colGap = 10;
  const colW = years.length > 0 ? Math.min(44, (chartW - colGap * (years.length + 1)) / years.length) : 32;
  const totalColsW = years.length * colW + (years.length - 1) * colGap;
  const startX = (chartW - totalColsW) / 2;

  const activeYearData = hoveredYear ? paper.by_year[hoveredYear] : null;

  // Prepare rows for the distribution bar list
  const themeRows = themes.map((th) => ({
    id: th.id,
    label: th.name,
    color: th.color,
    count: paper.theme_counts[th.id] ?? 0,
    pct: paper.theme_pcts[th.id] ?? 0,
    alevelPct: alevelPaper.theme_pcts[th.id] ?? 0,
  }));

  const topicRows = topics.map((t) => ({
    id: String(t.id),
    label: `${t.id}. ${t.name}`,
    color: t.color,
    count: paper.topic_counts[String(t.id)] ?? 0,
    pct: paper.topic_pcts[String(t.id)] ?? 0,
    alevelPct: alevelPaper.topic_pcts[String(t.id)] ?? 0,
  }));

  const rows = granularity === "themes" ? themeRows : topicRows;
  const maxPct = Math.max(
    granularity === "themes" ? 45 : 20,
    ...rows.map((r) => Math.max(r.pct, r.alevelPct))
  );

  return (
    <div className="flex flex-col rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4 transition-colors hover:border-[var(--line-2)]">
      {/* Paper Card Header */}
      <div className="flex items-start justify-between gap-2 border-b border-[var(--line)] pb-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center rounded-md bg-[var(--tint)] px-2 py-0.5 font-mono text-[11px] font-semibold tracking-wide text-[var(--ink)]">
              {meta.label}
            </span>
            <span className="text-xs text-[var(--ink-3)]">{meta.subtitle}</span>
          </div>
          <p className="mt-1 font-mono text-[11px] text-[var(--ink-2)]">
            {paper.paper_count} yr{paper.paper_count === 1 ? "" : "s"} · {paper.question_count} classified qns
          </p>
        </div>

        {/* Difficulty & Closeness Badges */}
        <div className="flex flex-col items-end gap-1">
          {diffMean !== null && (
            <span
              className="inline-flex items-center gap-1 rounded-full border border-[var(--line)] bg-[var(--bg)] px-2 py-0.5 font-mono text-[11px] font-medium text-[var(--ink)]"
              title={`Calibrated Difficulty Index (A-Level = 50.0). Delta: ${diffDelta >= 0 ? "+" : ""}${diffDelta}`}
            >
              Diff <strong className="font-semibold">{diffMean.toFixed(1)}</strong>
              {!isALevel && (
                <span
                  className={
                    diffDelta > 3
                      ? "text-[#8c1d2f]"
                      : diffDelta < -3
                        ? "text-[#1F7A9E]"
                        : "text-[#5C8534]"
                  }
                >
                  ({diffDelta >= 0 ? "+" : ""}
                  {diffDelta.toFixed(1)})
                </span>
              )}
            </span>
          )}
          {!isALevel && closeness && (
            <span
              className="inline-flex items-center gap-1 rounded-full bg-[var(--accent-tint)] px-2 py-0.5 font-mono text-[11px] font-semibold text-[var(--accent-ink)]"
              title={`Topic Similarity: ${closeness.topic_similarity}% · Difficulty Closeness: ${closeness.difficulty_closeness}%`}
            >
              {closeness.combined_closeness.toFixed(0)}% A-Level Match
            </span>
          )}
          {isALevel && (
            <span className="inline-flex items-center rounded-full bg-[var(--accent)] px-2 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-white">
              Benchmark
            </span>
          )}
        </div>
      </div>

      {/* Across-Years Stacked Theme Distribution Graph */}
      <div className="mt-3">
        <div className="mb-1 flex items-center justify-between">
          <span className="text-[11px] font-medium uppercase tracking-wider text-[var(--ink-3)]">
            Across Years (
            {years.length === 0
              ? "—"
              : years.length === 1
                ? years[0]
                : `${years[0]}–${years[years.length - 1]}`}
            )
          </span>
          <span className="font-mono text-[10px] text-[var(--ink-3)]">
            {activeYearData
              ? `${activeYearData.year}: ${activeYearData.question_count} qns · Diff ${activeYearData.difficulty}`
              : "Hover bar for year mix"}
          </span>
        </div>

        <div
          className="relative rounded-lg border border-[var(--line)]/70 bg-[var(--bg)]/60 px-2 pt-1 pb-1"
          onMouseLeave={() => setHoveredYear(null)}
        >
          <svg
            viewBox={`0 0 ${chartW} ${chartH}`}
            className="h-[144px] w-full overflow-visible"
            role="img"
            aria-label={`${schoolCode} ${meta.label} theme distribution across years`}
            onMouseLeave={() => setHoveredYear(null)}
          >
            {/* Subtle horizontal guide lines */}
            {[0, 0.25, 0.5, 0.75, 1].map((frac) => {
              const y = padTop + plotH * (1 - frac);
              return (
                <line
                  key={frac}
                  x1={8}
                  x2={chartW - 8}
                  y1={y}
                  y2={y}
                  stroke="var(--line)"
                  strokeWidth={frac === 0 ? 1 : 0.6}
                  strokeDasharray={frac === 0 ? undefined : "2 3"}
                />
              );
            })}

            {years.map((yr, idx) => {
              const ydata = paper.by_year[yr];
              const total = ydata.total || 1;
              const x = startX + idx * (colW + colGap);
              let cursorY = padTop + plotH;
              const isHovered = hoveredYear === yr;

              return (
                <g
                  key={yr}
                  className="cursor-pointer transition-opacity"
                  opacity={hoveredYear && !isHovered ? 0.5 : 1}
                  onMouseEnter={() => setHoveredYear(yr)}
                  onMouseLeave={() => setHoveredYear(null)}
                >
                  {themes.map((th) => {
                    const cnt = ydata.themes[th.id] ?? 0;
                    if (cnt <= 0) return null;
                    const segH = Math.max(1.5, (cnt / total) * plotH);
                    cursorY -= segH;
                    const pct = Math.round((cnt / total) * 100);
                    return (
                      <rect
                        key={th.id}
                        x={x}
                        y={cursorY}
                        width={colW}
                        height={Math.max(1, segH - 0.8)}
                        rx={1.5}
                        fill={th.color}
                      >
                        <title>
                          {`${schoolCode} ${yr} ${meta.label} · ${th.name}: ${cnt}/${total} (${pct}%)`}
                        </title>
                      </rect>
                    );
                  })}
                  <text
                    x={x + colW / 2}
                    y={chartH - 8}
                    textAnchor="middle"
                    className="fill-[var(--ink-2)] font-mono text-[10px]"
                    fontWeight={isHovered ? 700 : 500}
                  >
                    {yr}
                  </text>
                </g>
              );
            })}
          </svg>

          {/* Compact hover detail strip */}
          {activeYearData && (
            <div className="mt-1 flex flex-wrap items-center gap-x-2.5 gap-y-1 border-t border-[var(--line)] pt-1.5 text-[10px]">
              {themes.map((th) => {
                const cnt = activeYearData.themes[th.id] ?? 0;
                if (cnt === 0) return null;
                return (
                  <span key={th.id} className="inline-flex items-center gap-1 font-mono text-[var(--ink-2)]">
                    <span className="h-2 w-2 rounded-xs" style={{ backgroundColor: th.color }} />
                    {th.name.split(" ")[0]}: <strong>{cnt}</strong>
                  </span>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Topic / Theme Breakdown Bars */}
      <div className="mt-3.5 flex-1">
        <div className="mb-1.5 flex items-center justify-between">
          <span className="text-[11px] font-medium uppercase tracking-wider text-[var(--ink-3)]">
            {granularity === "themes" ? "6 Syllabus Themes" : "20 H2 Physics Chapters"}
          </span>
          {!isALevel && (
            <span className="inline-flex items-center gap-1 text-[10px] text-[var(--ink-3)]">
              <span className="inline-block h-2.5 w-0.5 bg-[var(--accent)]" />
              A-Level %
            </span>
          )}
        </div>

        <div className={granularity === "topics" ? "max-h-[270px] space-y-1.5 overflow-y-auto pr-1" : "space-y-2"}>
          {rows.map((row) => {
            const barW = Math.min(100, (row.pct / maxPct) * 100);
            const markerX = Math.min(100, (row.alevelPct / maxPct) * 100);
            return (
              <div key={row.id} className="group">
                <div className="flex items-baseline justify-between gap-2 text-[11px]">
                  <span className="truncate text-[var(--ink-2)] group-hover:text-[var(--ink)]">
                    {row.label}
                  </span>
                  <span className="shrink-0 font-mono text-[10px] text-[var(--ink-3)]">
                    <strong className="text-[var(--ink)]">{row.pct.toFixed(1)}%</strong> ({row.count})
                  </span>
                </div>
                <div className="relative mt-0.5 h-2 w-full overflow-hidden rounded-full bg-[var(--tint)]">
                  <div
                    className="h-full rounded-full transition-all duration-300"
                    style={{ width: `${barW}%`, backgroundColor: row.color }}
                  />
                  {!isALevel && row.alevelPct > 0 && (
                    <div
                      className="absolute top-0 bottom-0 w-0.5 bg-[var(--accent)]"
                      style={{ left: `${markerX}%` }}
                      title={`A-Level ${meta.label}: ${row.alevelPct.toFixed(1)}%`}
                    />
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
