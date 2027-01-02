// Small SVG charts. Every mark carries its figure in data-tip, so a tap or a pointer reads it.
import { clock, esc } from "./data.js";

// A chart is drawn in these units and scaled to its box, so a box twice as wide asks for a
// drawing twice as wide, or its text doubles with it.
export const WIDTH = 560;
export const WIDE_WIDTH = 1140;

export const nice = (top) => {
  const step = 10 ** Math.floor(Math.log10(top || 1));
  return [1, 2, 3, 4, 6, 8, 10].map((m) => m * step).find((value) => value >= top) ?? 10 * step;
};

function frame({ height, width, top, unit, ticks }, body) {
  const grid = [0.5, 1]
    .map((part) => {
      const y = height - part * (height - 14);
      const value = +(top * part).toFixed(2);
      return `<line class="gl" x1="0" x2="${width}" y1="${y}" y2="${y}"/><text class="ax" x="0" y="${y - 3}">${value} ${esc(unit)}</text>`;
    })
    .join("");
  const labels = ticks
    .map(([at, label]) => {
      const anchor = at <= 0.02 ? "start" : at >= 0.98 ? "end" : "middle";
      return `<text class="ax" x="${at * width}" y="${height + 17}" text-anchor="${anchor}">${esc(label)}</text>`;
    })
    .join("");
  return `<svg class="chart" viewBox="0 0 ${width} ${height + 22}">${grid}${body}<line class="ax0" x1="0" x2="${width}" y1="${height}" y2="${height}"/>${labels}</svg>`;
}

// columns: [{tip, stacks: [[{v, colour, fade}]]}]. Each column draws its stacks side by side.
export function bars(columns, { unit, ticks, height = 170, width: across = WIDTH }) {
  const top = nice(
    Math.max(0.1, ...columns.flatMap((c) => c.stacks.map((s) => s.reduce((sum, m) => sum + m.v, 0)))),
  );
  const slot = across / columns.length;
  const scale = (height - 14) / top;
  const body = columns
    .map((column, i) => {
      const width = (slot - 4) / column.stacks.length;
      const rects = column.stacks
        .map((stack, s) => {
          let y = height;
          return stack
            .map(({ v, colour, fade }) => {
              y -= v * scale;
              return v > 0
                ? `<rect x="${i * slot + 2 + s * width}" y="${y}" width="${Math.max(1, width - 1)}" height="${v * scale}" fill="${colour}" opacity="${fade ? 0.34 : 1}"/>`
                : "";
            })
            .join("");
        })
        .join("");
      return `<g data-tip="${esc(column.tip)}" tabindex="0"><rect x="${i * slot}" y="0" width="${slot}" height="${height}" fill="transparent"/>${rects}</g>`;
    })
    .join("");
  return frame({ height, width: across, top, unit, ticks }, body);
}

// How many moments of a line chart a tap can tell apart: one for each quarter hour of a day.
const SLICES = 96;

// The value of a line at a moment, between the points either side. Null outside them.
export function between(points, at) {
  const next = points.findIndex(([x]) => x >= at);
  if (next < 0 || (next === 0 && points[0][0] > at)) return null;
  if (points[next][0] === at) return points[next][1];
  const [[x0, y0], [x1, y1]] = [points[next - 1], points[next]];
  return y0 + ((y1 - y0) * (at - x0)) / (x1 - x0);
}

// A strip for each moment over the chart, with what every named line held then.
function readings(series, { from, to, unit, height, width }) {
  const named = series.filter((line) => line.name && line.points.length > 1);
  return Array.from({ length: SLICES }, (_, i) => {
    const at = from + ((i + 0.5) / SLICES) * (to - from);
    const held = named
      .map((line) => [line.name, between(line.points, at)])
      .filter(([, value]) => value !== null)
      .map(([name, value]) => `${name} ${+value.toFixed(value < 10 ? 2 : 1)} ${unit}`);
    return held.length ? `<rect class="hit" x="${(i * width) / SLICES}" y="0" width="${width / SLICES}" height="${height}" data-tip="${esc([clock(at), ...held].join("\n"))}"/>` : "";
  }).join("");
}

// lines: [{name, points: [[x, y]], colour, dashed, area}] with x in [from, to], a time.
export function lines(series, { from, to, top, unit, ticks, height = 160, width = WIDTH, band, marks = [] }) {
  const x = (value) => ((value - from) / (to - from)) * width;
  const y = (value) => height - (value / top) * (height - 14);
  const shade = band
    ? `<rect x="${x(band[0])}" y="14" width="${x(band[1]) - x(band[0])}" height="${height - 14}" fill="#a995e8" opacity=".16"/>`
    : "";
  const drawn = series
    .filter((line) => line.points.length > 1)
    .map((line) => {
      const path = line.points.map(([a, b]) => `${x(Math.max(from, a)).toFixed(1)},${y(b).toFixed(1)}`).join(" ");
      const area = line.area
        ? `<polygon points="${x(Math.max(from, line.points[0][0]))},${height} ${path} ${x(line.points.at(-1)[0])},${height}" fill="${line.colour}" opacity=".18"/>`
        : "";
      return `${area}<polyline points="${path}" fill="none" stroke="${line.colour}" stroke-width="3" ${line.dashed ? 'stroke-dasharray="5 6"' : ""}/>`;
    })
    .join("");
  const labels = marks
    .map(({ at, value, label }) => {
      const anchor = x(at) > width - 80 ? "end" : "middle";
      return `<circle cx="${x(at)}" cy="${y(value)}" r="4.5" fill="#4fdcc0"/><text class="lb" x="${x(at)}" y="${Math.max(12, y(value) - 10)}" text-anchor="${anchor}">${esc(label)}</text>`;
    })
    .join("");
  return frame({ height, width, top, unit, ticks }, shade + drawn + labels + readings(series, { from, to, unit, height, width }));
}

export const legend = (items) =>
  `<div class="legend">${items.map(([name, colour, fade]) => `<span><i style="background:${colour};opacity:${fade ? 0.34 : 1}"></i>${esc(name)}</span>`).join("")}</div>`;
