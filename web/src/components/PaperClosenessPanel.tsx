"use client";

import React, { useState } from "react";
import type { PaperClosenessBundle, PaperCode } from "@/types/analytics";

const PAPER_META: Record<PaperCode, { title: string; subtitle: string; badge: string }> = {
  P1: {
    title: "Paper 1 Closeness Analytics",
    subtitle: "Multiple Choice (30 Qns) — Topic similarity, MCQ difficulty calibration & inter-school proximity",
    badge: "9729 / 9476 · P1 MCQ",
  },
  P2: {
    title: "Paper 2 Closeness Analytics",
    subtitle: "Structured & Data-Based — Topic similarity, structured analytical rigor & inter-school proximity",
    badge: "9729 / 9476 · P2 Structured",
  },
  P3: {
    title: "Paper 3 Closeness Analytics",
    subtitle: "Free Response (Section A & B) — Topic similarity, synthesis difficulty & inter-school proximity",
    badge: "9729 / 9476 · P3 Free Response",
  },
};

interface LabelNode {
  id: string;
  x: number;
  y: number;
  label: string;
  isAnchor?: boolean;
}

/**
 * Deterministic iterative label-repulsion solver so dense clusters of 18 JC codes
 * remain legible without overlapping on both the A-Level scatter and 2D MDS plots.
 */
function layoutLabels(
  nodes: LabelNode[],
  bounds: { minX: number; maxX: number; minY: number; maxY: number }
): Record<string, { lx: number; ly: number }> {
  const state = nodes.map((n) => ({
    ...n,
    lx: n.x,
    ly: n.y - (n.isAnchor ? 11 : 9),
    halfW: Math.max(14, n.label.length * 3.1 + 3),
    halfH: 6.5,
  }));

  for (let iter = 0; iter < 36; iter++) {
    for (let i = 0; i < state.length; i++) {
      for (let j = i + 1; j < state.length; j++) {
        const a = state[i];
        const b = state[j];
        const dx = b.lx - a.lx;
        const dy = b.ly - a.ly;
        const minDx = a.halfW + b.halfW;
        const minDy = a.halfH + b.halfH;
        if (Math.abs(dx) < minDx && Math.abs(dy) < minDy) {
          const pushY = (minDy - Math.abs(dy)) * 0.55 + 0.4;
          const pushX = (minDx - Math.abs(dx)) * 0.25;
          const dirY = dy >= 0 ? 1 : -1;
          const dirX = dx >= 0 ? 1 : -1;
          if (!a.isAnchor) {
            a.ly -= dirY * pushY;
            a.lx -= dirX * pushX;
          }
          if (!b.isAnchor) {
            b.ly += dirY * pushY;
            b.lx += dirX * pushX;
          }
        }
      }
    }
    // Gentle spring back toward own dot + clamp inside SVG plot bounds
    for (const s of state) {
      if (!s.isAnchor) {
        s.lx += (s.x - s.lx) * 0.08;
        s.ly += (s.y - 9 - s.ly) * 0.06;
      }
      s.lx = Math.max(bounds.minX + s.halfW, Math.min(bounds.maxX - s.halfW, s.lx));
      s.ly = Math.max(bounds.minY + s.halfH, Math.min(bounds.maxY - s.halfH, s.ly));
    }
  }

  const out: Record<string, { lx: number; ly: number }> = {};
  for (const s of state) {
    out[s.id] = { lx: s.lx, ly: s.ly };
  }
  return out;
}

interface PaperClosenessPanelProps {
  bundle: PaperClosenessBundle;
  onJumpToSchool?: (schoolCode: string) => void;
}

export function PaperClosenessPanel({ bundle, onJumpToSchool }: PaperClosenessPanelProps) {
  const [rightMode, setRightMode] = useState<"mds" | "matrix" | "ranking">("mds");
  const [hoveredSchool, setHoveredSchool] = useState<string | null>(null);
  const [pinnedSchool, setPinnedSchool] = useState<string | null>(null);
  const [hoveredCell, setHoveredCell] = useState<{ i: number; j: number } | null>(null);

  const activeSchool = hoveredSchool ?? pinnedSchool;
  const togglePin = (school: string) =>
    setPinnedSchool((prev) => (prev === school ? null : school));

  const meta = PAPER_META[bundle.paper];
  const jcRankings = bundle.rankings.filter((r) => !r.is_alevel);
  const topClosest = jcRankings.slice(0, 3);
  const hardest = [...jcRankings].sort((a, b) => b.difficulty - a.difficulty).slice(0, 3);

  // Scatter plot (Closeness to A-Level): X = difficulty_delta, Y = topic_similarity
  const scW = 460;
  const scH = 310;
  const padL = 46;
  const padR = 24;
  const padT = 22;
  const padB = 38;
  const plotW = scW - padL - padR;
  const plotH = scH - padT - padB;

  const deltas = bundle.rankings.map((r) => r.difficulty_delta);
  const maxAbsDelta = Math.max(15, Math.ceil(Math.max(...deltas.map(Math.abs)) / 5) * 5);
  const sims = jcRankings.map((r) => r.topic_similarity);
  const minSim = Math.max(0, Math.floor((Math.min(...sims, 50) - 8) / 10) * 10);
  const maxSim = 100;

  const xScale = (d: number) => padL + ((d + maxAbsDelta) / (2 * maxAbsDelta)) * plotW;
  const yScale = (s: number) => padT + ((maxSim - s) / Math.max(1, maxSim - minSim)) * plotH;

  // MDS map geometry
  const mdsW = 460;
  const mdsH = 310;
  const mdsPad = 36;
  const mdsX = (x: number) => mdsPad + ((x + 1.15) / 2.3) * (mdsW - 2 * mdsPad);
  const mdsY = (y: number) => mdsPad + ((1.15 - y) / 2.3) * (mdsH - 2 * mdsPad);

  // Collision-free label positions for both scatter & MDS plots
  const scatterLabels = layoutLabels(
    bundle.rankings.map((r) => ({
      id: r.school,
      x: xScale(r.difficulty_delta),
      y: yScale(r.topic_similarity),
      label: r.school,
      isAnchor: r.is_alevel,
    })),
    { minX: padL + 4, maxX: scW - padR - 4, minY: padT - 4, maxY: scH - padB - 4 }
  );

  const mdsLabels = layoutLabels(
    bundle.mds_points.map((pt) => ({
      id: pt.school,
      x: mdsX(pt.x),
      y: mdsY(pt.y),
      label: pt.school,
      isAnchor: pt.is_alevel,
    })),
    { minX: 10, maxX: mdsW - 10, minY: 12, maxY: mdsH - 10 }
  );

  const activeRanking = activeSchool
    ? bundle.rankings.find((r) => r.school === activeSchool)
    : null;
  const activeMds = activeSchool
    ? bundle.mds_points.find((p) => p.school === activeSchool)
    : null;

  // Heatmap color helper (warm archival parchment -> terracotta -> crimson)
  const cellBg = (val: number, isDiag: boolean) => {
    if (isDiag) return "#f4f1ea";
    const norm = Math.max(0, Math.min(1, (val - 55) / 40));
    const r = Math.round(250 - norm * 110);
    const g = Math.round(245 - norm * 195);
    const b = Math.round(235 - norm * 175);
    return `rgb(${r}, ${g}, ${b})`;
  };

  return (
    <div
      className="archive-panel p-5 sm:p-6"
      onMouseLeave={() => {
        setHoveredSchool(null);
        setHoveredCell(null);
      }}
    >
      {/* Header Row */}
      <div className="flex flex-col gap-3 border-b border-[var(--line)] pb-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span className="rounded-md bg-[var(--accent)] px-2.5 py-0.5 font-mono text-[11px] font-semibold tracking-wide text-white">
              {meta.badge}
            </span>
            <span className="font-mono text-xs text-[var(--ink-3)]">
              {bundle.schools.length} institutions compared
            </span>
          </div>
          <h3 className="font-display mt-1.5 text-xl font-semibold tracking-tight text-[var(--ink)] sm:text-2xl">
            {meta.title}
          </h3>
          <p className="mt-0.5 text-sm text-[var(--ink-2)]">{meta.subtitle}</p>
        </div>

        {/* Summary Highlights */}
        <div className="flex flex-wrap gap-2">
          <div className="rounded-lg border border-[var(--line)] bg-[var(--bg)] px-3 py-1.5">
            <div className="text-[10px] font-medium uppercase tracking-wider text-[var(--ink-3)]">
              Closest to A-Level ({bundle.paper})
            </div>
            <div className="mt-0.5 flex items-center gap-2 font-mono text-xs text-[var(--ink)]">
              {topClosest.map((r, idx) => (
                <button
                  key={r.school}
                  type="button"
                  onClick={() => togglePin(r.school)}
                  onMouseEnter={() => setHoveredSchool(r.school)}
                  onMouseLeave={() => setHoveredSchool(null)}
                  className="hover:text-[var(--accent)] hover:underline"
                >
                  {idx + 1}. <strong>{r.school}</strong> ({r.combined_closeness}%)
                </button>
              ))}
            </div>
          </div>
          <div className="rounded-lg border border-[var(--line)] bg-[var(--bg)] px-3 py-1.5">
            <div className="text-[10px] font-medium uppercase tracking-wider text-[var(--ink-3)]">
              Hardest Prelims ({bundle.paper})
            </div>
            <div className="mt-0.5 flex items-center gap-2 font-mono text-xs text-[var(--ink)]">
              {hardest.map((r) => (
                <button
                  key={r.school}
                  type="button"
                  onClick={() => togglePin(r.school)}
                  onMouseEnter={() => setHoveredSchool(r.school)}
                  onMouseLeave={() => setHoveredSchool(null)}
                  className="hover:text-[var(--accent)] hover:underline"
                >
                  <strong>{r.school}</strong> ({r.difficulty_delta >= 0 ? "+" : ""}
                  {r.difficulty_delta})
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Interactive Inspector Strip */}
      <div className="mt-3 flex min-h-[34px] flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--line)] bg-[var(--tint)]/65 px-3 py-1.5 text-xs">
        {activeRanking && activeMds ? (
          <>
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
              <span className="font-semibold text-[var(--ink)]">
                {activeRanking.school} — {activeRanking.name}
              </span>
              <span className="font-mono text-[var(--ink-2)]">
                Match: <strong className="text-[var(--accent)]">{activeRanking.combined_closeness}%</strong>
              </span>
              <span className="font-mono text-[var(--ink-2)]">
                Topic Sim: <strong>{activeRanking.topic_similarity}%</strong>
              </span>
              <span className="font-mono text-[var(--ink-2)]">
                Diff: <strong>{activeRanking.difficulty}</strong> (
                {activeRanking.difficulty_delta >= 0 ? "+" : ""}
                {activeRanking.difficulty_delta} vs A-Level)
              </span>
              <span className="font-mono text-[var(--ink-3)]">
                Nearest peers:{" "}
                {activeMds.nearest_peers.map((p) => `${p.school} (${p.similarity}%)`).join(", ")}
              </span>
            </div>
            <div className="flex items-center gap-2">
              {onJumpToSchool && (
                <button
                  type="button"
                  onClick={() => onJumpToSchool(activeRanking.school)}
                  className="rounded-md bg-[var(--surface)] px-2 py-0.5 font-mono text-[11px] font-medium text-[var(--accent)] ring-1 ring-[var(--line)] hover:bg-[var(--accent-tint)]"
                >
                  Jump to {activeRanking.school} ↓
                </button>
              )}
              {pinnedSchool && (
                <button
                  type="button"
                  onClick={() => {
                    setPinnedSchool(null);
                    setHoveredSchool(null);
                  }}
                  className="text-[11px] text-[var(--ink-3)] hover:text-[var(--ink)]"
                >
                  Unpin
                </button>
              )}
            </div>
          </>
        ) : (
          <span className="text-[var(--ink-2)]">
            Hover or click any school node in either {bundle.paper} graph to cross-highlight its A-Level closeness & nearest peer JCs.
          </span>
        )}
      </div>

      {/* Two-Column Graph Grid */}
      <div className="mt-4 grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* GRAPH 1: Closeness to A-Level (Difficulty Delta vs Topic Similarity) */}
        <div
          className="flex flex-col rounded-xl border border-[var(--line)] bg-[var(--bg)]/50 p-4"
          onMouseLeave={() => setHoveredSchool(null)}
        >
          <div className="mb-2 flex items-center justify-between">
            <div>
              <h4 className="text-sm font-semibold text-[var(--ink)]">
                Closeness to GCE A-Level ({bundle.paper})
              </h4>
              <p className="text-[11px] text-[var(--ink-3)]">
                Closer to the crimson A-Level target (top center) = closer topic mix & difficulty
              </p>
            </div>
          </div>

          <svg
            viewBox={`0 0 ${scW} ${scH}`}
            className="w-full overflow-hidden"
            role="img"
            aria-label={`${bundle.paper} Closeness to A-Level scatter plot`}
            onMouseLeave={() => setHoveredSchool(null)}
            onClick={(e) => {
              if (e.target === e.currentTarget) setPinnedSchool(null);
            }}
          >
            <defs>
              <clipPath id={`scatter-plot-clip-${bundle.paper}`}>
                <rect x={padL} y={padT} width={plotW} height={plotH} />
              </clipPath>
            </defs>
            {/* Horizontal grid lines (Topic Similarity %) */}
            {[minSim, Math.round((minSim + 100) / 2), 100].map((val) => {
              const y = yScale(val);
              return (
                <g key={val}>
                  <line
                    x1={padL}
                    x2={scW - padR}
                    y1={y}
                    y2={y}
                    stroke="var(--line)"
                    strokeWidth={0.8}
                    strokeDasharray="3 3"
                  />
                  <text
                    x={padL - 8}
                    y={y + 3}
                    textAnchor="end"
                    className="fill-[var(--ink-3)] font-mono text-[10px]"
                  >
                    {val}%
                  </text>
                </g>
              );
            })}

            {/* Vertical zero line (A-Level Difficulty = 50.0) */}
            <line
              x1={xScale(0)}
              x2={xScale(0)}
              y1={padT}
              y2={scH - padB}
              stroke="var(--accent)"
              strokeWidth={1.1}
              strokeDasharray="4 3"
              opacity={0.55}
            />

            {/* Concentric proximity arcs around A-Level target (clipped strictly to plot area) */}
            <g clipPath={`url(#scatter-plot-clip-${bundle.paper})`} pointerEvents="none">
              {[42, 86, 132].map((rad) => (
                <circle
                  key={rad}
                  cx={xScale(0)}
                  cy={yScale(100)}
                  r={rad}
                  fill="none"
                  stroke="var(--accent)"
                  strokeWidth={0.6}
                  strokeDasharray="2 4"
                  opacity={0.22}
                />
              ))}
            </g>

            {/* X-axis ticks */}
            {[-maxAbsDelta, -Math.round(maxAbsDelta / 2), 0, Math.round(maxAbsDelta / 2), maxAbsDelta].map(
              (tick) => (
                <text
                  key={tick}
                  x={xScale(tick)}
                  y={scH - padB + 15}
                  textAnchor="middle"
                  className="fill-[var(--ink-3)] font-mono text-[10px]"
                >
                  {tick === 0 ? "0 (A-Lvl)" : tick > 0 ? `+${tick}` : tick}
                </text>
              )
            )}

            {/* Axis Labels */}
            <text
              x={padL + plotW / 2}
              y={scH - 4}
              textAnchor="middle"
              className="fill-[var(--ink-2)] text-[10px] font-medium"
            >
              ← Lighter than A-Level · Difficulty Δ ({bundle.paper}) · Harder than A-Level →
            </text>
            <text
              x={12}
              y={padT + plotH / 2}
              textAnchor="middle"
              transform={`rotate(-90 12 ${padT + plotH / 2})`}
              className="fill-[var(--ink-2)] text-[10px] font-medium"
            >
              20-Topic Similarity (%)
            </text>

            {/* School Points */}
            {bundle.rankings.map((r) => {
              const cx = xScale(r.difficulty_delta);
              const cy = yScale(r.topic_similarity);
              const pos = scatterLabels[r.school] ?? { lx: cx, ly: cy - 8 };
              const dist = Math.hypot(pos.lx - cx, pos.ly - cy);
              const isSelected = activeSchool === r.school;
              const isDimmed = activeSchool !== null && !isSelected && !r.is_alevel;

              return (
                <g
                  key={r.school}
                  className="cursor-pointer transition-opacity"
                  opacity={isDimmed ? 0.28 : 1}
                  onMouseEnter={() => setHoveredSchool(r.school)}
                  onMouseLeave={() => setHoveredSchool(null)}
                  onClick={(e) => {
                    e.stopPropagation();
                    togglePin(r.school);
                  }}
                >
                  {dist > 14 && (
                    <line
                      x1={cx}
                      y1={cy}
                      x2={pos.lx}
                      y2={pos.ly + 2}
                      stroke="var(--line-2)"
                      strokeWidth={0.7}
                      opacity={0.75}
                      pointerEvents="none"
                    />
                  )}
                  {isSelected && (
                    <circle
                      cx={cx}
                      cy={cy}
                      r={11}
                      fill="var(--accent)"
                      opacity={0.14}
                      pointerEvents="none"
                    />
                  )}
                  <circle
                    cx={cx}
                    cy={cy}
                    r={r.is_alevel ? 6.5 : isSelected ? 6 : 4.6}
                    fill={r.is_alevel ? "var(--accent)" : isSelected ? "#16130d" : "#44568C"}
                    stroke="#ffffff"
                    strokeWidth={1.5}
                  >
                    <title>
                      {`${r.school} (${bundle.paper}) · Combined Match: ${r.combined_closeness}% · Topic Sim: ${r.topic_similarity}% · Diff: ${r.difficulty} (${r.difficulty_delta >= 0 ? "+" : ""}${r.difficulty_delta})`}
                    </title>
                  </circle>
                  <text
                    x={pos.lx}
                    y={pos.ly}
                    textAnchor="middle"
                    className={`font-mono text-[9.5px] ${
                      r.is_alevel
                        ? "fill-[var(--accent)] font-bold"
                        : isSelected
                          ? "fill-[var(--ink)] font-bold"
                          : "fill-[var(--ink-2)] font-medium"
                    }`}
                  >
                    {r.school}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>

        {/* GRAPH 2: School-to-School Closeness (MDS Map / Pairwise Matrix / Ranked Bars) */}
        <div
          className="flex flex-col rounded-xl border border-[var(--line)] bg-[var(--bg)]/50 p-4"
          onMouseLeave={() => {
            setHoveredSchool(null);
            setHoveredCell(null);
          }}
        >
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h4 className="text-sm font-semibold text-[var(--ink)]">
                School-to-School Closeness ({bundle.paper})
              </h4>
              <p className="text-[11px] text-[var(--ink-3)]">
                {rightMode === "mds"
                  ? "2D MDS map — physically closer schools share similar topic mix & difficulty"
                  : rightMode === "matrix"
                    ? "18×18 pairwise similarity heatmap (%)"
                    : "Ranked composite closeness to GCE A-Level"}
              </p>
            </div>

            <div className="inline-flex rounded-lg border border-[var(--line)] bg-[var(--surface)] p-0.5 text-[11px]">
              {(
                [
                  ["mds", "2D Map"],
                  ["matrix", "Matrix"],
                  ["ranking", "Ranked"],
                ] as const
              ).map(([mode, label]) => (
                <button
                  key={mode}
                  type="button"
                  onClick={() => setRightMode(mode)}
                  className={`rounded-md px-2 py-0.5 font-medium transition-colors ${
                    rightMode === mode
                      ? "bg-[var(--ink)] text-white"
                      : "text-[var(--ink-2)] hover:text-[var(--ink)]"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          {rightMode === "mds" && (
            <svg
              viewBox={`0 0 ${mdsW} ${mdsH}`}
              className="w-full overflow-hidden"
              role="img"
              aria-label={`${bundle.paper} School-to-School 2D MDS proximity map`}
              onMouseLeave={() => setHoveredSchool(null)}
              onClick={(e) => {
                if (e.target === e.currentTarget) setPinnedSchool(null);
              }}
            >
              {/* Subtle crosshair axes */}
              <line
                x1={mdsPad}
                x2={mdsW - mdsPad}
                y1={mdsH / 2}
                y2={mdsH / 2}
                stroke="var(--line)"
                strokeDasharray="3 3"
              />
              <line
                x1={mdsW / 2}
                x2={mdsW / 2}
                y1={mdsPad}
                y2={mdsH - mdsPad}
                stroke="var(--line)"
                strokeDasharray="3 3"
              />

              {/* Draw peer connectors if a school is active */}
              {activeMds &&
                activeMds.nearest_peers.map((peer) => {
                  const target = bundle.mds_points.find((p) => p.school === peer.school);
                  if (!target) return null;
                  return (
                    <line
                      key={peer.school}
                      x1={mdsX(activeMds.x)}
                      y1={mdsY(activeMds.y)}
                      x2={mdsX(target.x)}
                      y2={mdsY(target.y)}
                      stroke="var(--accent)"
                      strokeWidth={1.3}
                      strokeDasharray="3 2"
                      opacity={0.65}
                    />
                  );
                })}

              {bundle.mds_points.map((pt) => {
                const cx = mdsX(pt.x);
                const cy = mdsY(pt.y);
                const pos = mdsLabels[pt.school] ?? { lx: cx, ly: cy - 8 };
                const dist = Math.hypot(pos.lx - cx, pos.ly - cy);
                const isSelected = activeSchool === pt.school;
                const isPeer = activeMds?.nearest_peers.some((p) => p.school === pt.school) ?? false;
                const isDimmed = activeSchool !== null && !isSelected && !isPeer && !pt.is_alevel;

                return (
                  <g
                    key={pt.school}
                    className="cursor-pointer transition-opacity"
                    opacity={isDimmed ? 0.25 : 1}
                    onMouseEnter={() => setHoveredSchool(pt.school)}
                    onMouseLeave={() => setHoveredSchool(null)}
                    onClick={(e) => {
                      e.stopPropagation();
                      togglePin(pt.school);
                    }}
                  >
                    {dist > 14 && (
                      <line
                        x1={cx}
                        y1={cy}
                        x2={pos.lx}
                        y2={pos.ly + 2}
                        stroke="var(--line-2)"
                        strokeWidth={0.7}
                        opacity={0.75}
                        pointerEvents="none"
                      />
                    )}
                    {isSelected && (
                      <circle
                        cx={cx}
                        cy={cy}
                        r={11}
                        fill="var(--accent)"
                        opacity={0.14}
                        pointerEvents="none"
                      />
                    )}
                    <circle
                      cx={cx}
                      cy={cy}
                      r={pt.is_alevel ? 6.5 : isSelected ? 6 : isPeer ? 5.2 : 4.5}
                      fill={
                        pt.is_alevel
                          ? "var(--accent)"
                          : isSelected
                            ? "#16130d"
                            : isPeer
                              ? "#BE5A33"
                              : "#1F7A9E"
                      }
                      stroke="#ffffff"
                      strokeWidth={1.5}
                    >
                      <title>
                        {`${pt.school} (${bundle.paper}) · Nearest: ${pt.nearest_peers
                          .map((p) => `${p.school} ${p.similarity}%`)
                          .join(", ")}`}
                      </title>
                    </circle>
                    <text
                      x={pos.lx}
                      y={pos.ly}
                      textAnchor="middle"
                      className={`font-mono text-[9.5px] ${
                        pt.is_alevel
                          ? "fill-[var(--accent)] font-bold"
                          : isSelected || isPeer
                            ? "fill-[var(--ink)] font-bold"
                            : "fill-[var(--ink-2)] font-medium"
                      }`}
                    >
                      {pt.school}
                    </text>
                  </g>
                );
              })}
            </svg>
          )}

          {rightMode === "matrix" && (
            <div className="flex flex-col">
              <div className="mb-1.5 flex items-center justify-between font-mono text-[10px] text-[var(--ink-2)]">
                <span>
                  {hoveredCell
                    ? `${bundle.schools[hoveredCell.i]} ↔ ${bundle.schools[hoveredCell.j]}: ${bundle.matrix[hoveredCell.i][hoveredCell.j].toFixed(1)}% similar`
                    : "Hover any cell for exact pairwise similarity"}
                </span>
                <span>Darker = closer</span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full border-collapse font-mono text-[9px]">
                  <thead>
                    <tr>
                      <th className="p-0.5 text-left text-[var(--ink-3)]" />
                      {bundle.schools.map((sc) => (
                        <th
                          key={sc}
                          className="p-0.5 text-center font-medium text-[var(--ink-2)]"
                          title={sc}
                        >
                          {sc === "A-Level" ? "AL" : sc.slice(0, 3)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {bundle.schools.map((rowSc, i) => (
                      <tr key={rowSc}>
                        <td
                          className={`pr-1 text-right font-semibold ${
                            rowSc === "A-Level" ? "text-[var(--accent)]" : "text-[var(--ink-2)]"
                          }`}
                        >
                          {rowSc === "A-Level" ? "A-Lvl" : rowSc}
                        </td>
                        {bundle.schools.map((colSc, j) => {
                          const val = bundle.matrix[i][j];
                          const isDiag = i === j;
                          return (
                            <td
                              key={colSc}
                              onMouseEnter={() => {
                                setHoveredCell({ i, j });
                                setHoveredSchool(rowSc);
                              }}
                              onMouseLeave={() => {
                                setHoveredCell(null);
                                setHoveredSchool(null);
                              }}
                              onClick={() => togglePin(rowSc)}
                              style={{ backgroundColor: cellBg(val, isDiag) }}
                              className="h-3.5 w-3.5 cursor-crosshair border border-white/60 text-center text-[8px]"
                              title={`${rowSc} ↔ ${colSc} (${bundle.paper}): ${val.toFixed(1)}%`}
                            />
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {rightMode === "ranking" && (
            <div className="max-h-[296px] space-y-1.5 overflow-y-auto pr-1">
              {jcRankings.map((r, idx) => (
                <div
                  key={r.school}
                  onMouseEnter={() => setHoveredSchool(r.school)}
                  onMouseLeave={() => setHoveredSchool(null)}
                  onClick={() => togglePin(r.school)}
                  className={`cursor-pointer rounded-md px-2 py-1 transition-colors ${
                    activeSchool === r.school ? "bg-[var(--accent-tint)]" : "hover:bg-[var(--tint)]"
                  }`}
                >
                  <div className="flex items-center justify-between font-mono text-[11px]">
                    <span className="text-[var(--ink)]">
                      <span className="text-[var(--ink-3)]">{idx + 1}.</span>{" "}
                      <strong>{r.school}</strong>
                    </span>
                    <span className="text-[10px] text-[var(--ink-2)]">
                      Match <strong className="text-[var(--accent)]">{r.combined_closeness}%</strong> · Topic{" "}
                      {r.topic_similarity}% · Diff {r.difficulty} ({r.difficulty_delta >= 0 ? "+" : ""}
                      {r.difficulty_delta})
                    </span>
                  </div>
                  <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-[var(--tint)]">
                    <div
                      className="h-full rounded-full bg-[var(--accent)]"
                      style={{ width: `${Math.min(100, r.combined_closeness)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
