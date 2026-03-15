/* TradeX Pro Candlestick Chart
   Custom SVG-based candlestick chart for precise visual rendering
   Renders proper OHLC candles with wicks, volume bars, and MA line */

import { useState } from "react";

interface Candle {
  time: string;
  open: number;
  close: number;
  high: number;
  low: number;
  vol: number;
}

interface CandlestickChartProps {
  data: Candle[];
  height?: number;
}

const CHART_MIN = 77000;
const CHART_MAX = 87500;
const CHART_RANGE = CHART_MAX - CHART_MIN;

export default function CandlestickChart({ data, height = 220 }: CandlestickChartProps) {
  const [hovered, setHovered] = useState<number | null>(null);

  const W = 600;
  const H = height;
  const PADDING_LEFT = 50;
  const PADDING_RIGHT = 10;
  const PADDING_TOP = 10;
  const PADDING_BOTTOM = 24;
  const chartW = W - PADDING_LEFT - PADDING_RIGHT;
  const chartH = H - PADDING_TOP - PADDING_BOTTOM;

  const toY = (val: number) => PADDING_TOP + ((CHART_MAX - val) / CHART_RANGE) * chartH;
  const candleW = Math.floor(chartW / data.length) - 3;
  const candleX = (i: number) => PADDING_LEFT + (i / data.length) * chartW + (chartW / data.length - candleW) / 2;

  // Simple MA approximation
  const ma = data.map((_, i) => {
    const slice = data.slice(Math.max(0, i - 4), i + 1);
    return slice.reduce((s, c) => s + c.close, 0) / slice.length;
  });

  const maPath = ma.map((v, i) => {
    const x = PADDING_LEFT + (i / data.length) * chartW + (chartW / data.length) / 2;
    const y = toY(v);
    return `${i === 0 ? "M" : "L"} ${x} ${y}`;
  }).join(" ");

  // Y-axis labels
  const yLabels = [77000, 79000, 81000, 83000, 85000, 87000];

  const hoveredCandle = hovered !== null ? data[hovered] : null;

  return (
    <div className="relative w-full" style={{ paddingBottom: `${(H / W) * 100}%` }}>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="absolute inset-0 w-full h-full"
        preserveAspectRatio="xMidYMid meet"
      >
        {/* Grid lines */}
        {yLabels.map((v) => (
          <g key={v}>
            <line
              x1={PADDING_LEFT} y1={toY(v)}
              x2={W - PADDING_RIGHT} y2={toY(v)}
              stroke="rgba(255,255,255,0.05)"
              strokeWidth={1}
            />
            <text
              x={PADDING_LEFT - 6}
              y={toY(v) + 4}
              textAnchor="end"
              fill="rgba(180,180,200,0.4)"
              fontSize={9}
              fontFamily="JetBrains Mono"
            >
              ${(v / 1000).toFixed(0)}k
            </text>
          </g>
        ))}

        {/* MA line */}
        <path
          d={maPath}
          fill="none"
          stroke="#ffd700"
          strokeWidth={1.5}
          strokeDasharray="5 3"
          opacity={0.7}
        />

        {/* Candles */}
        {data.map((c, i) => {
          const isUp = c.close >= c.open;
          const color = isUp ? "#00e676" : "#ff5252";
          const x = candleX(i);
          const cx = x + candleW / 2;
          const bodyTop = toY(Math.max(c.open, c.close));
          const bodyBot = toY(Math.min(c.open, c.close));
          const bodyH = Math.max(bodyBot - bodyTop, 1.5);
          const wickTop = toY(c.high);
          const wickBot = toY(c.low);
          const isHov = hovered === i;

          return (
            <g
              key={i}
              onMouseEnter={() => setHovered(i)}
              onMouseLeave={() => setHovered(null)}
              style={{ cursor: "crosshair" }}
            >
              {/* Hover highlight */}
              {isHov && (
                <rect
                  x={x - 2}
                  y={PADDING_TOP}
                  width={candleW + 4}
                  height={chartH}
                  fill="rgba(255,255,255,0.03)"
                  rx={2}
                />
              )}
              {/* Wick */}
              <line
                x1={cx} y1={wickTop}
                x2={cx} y2={wickBot}
                stroke={color}
                strokeWidth={1}
                opacity={isHov ? 1 : 0.7}
              />
              {/* Body */}
              <rect
                x={x}
                y={bodyTop}
                width={candleW}
                height={bodyH}
                fill={isUp ? color : "transparent"}
                stroke={color}
                strokeWidth={isHov ? 1.5 : 1}
                rx={1}
                opacity={isHov ? 1 : 0.85}
              />
            </g>
          );
        })}

        {/* X-axis labels */}
        {data.map((c, i) => {
          if (i % 3 !== 0) return null;
          const x = PADDING_LEFT + (i / data.length) * chartW + (chartW / data.length) / 2;
          return (
            <text
              key={i}
              x={x}
              y={H - 6}
              textAnchor="middle"
              fill="rgba(180,180,200,0.4)"
              fontSize={9}
              fontFamily="DM Sans"
            >
              {c.time.replace("Mar ", "")}
            </text>
          );
        })}

        {/* Hover tooltip */}
        {hoveredCandle && hovered !== null && (() => {
          const isUp = hoveredCandle.close >= hoveredCandle.open;
          const color = isUp ? "#00e676" : "#ff5252";
          const cx = PADDING_LEFT + (hovered / data.length) * chartW + (chartW / data.length) / 2;
          const tipX = cx > W / 2 ? cx - 130 : cx + 10;
          const tipY = PADDING_TOP + 5;

          return (
            <g>
              {/* Vertical crosshair */}
              <line
                x1={cx} y1={PADDING_TOP}
                x2={cx} y2={H - PADDING_BOTTOM}
                stroke="rgba(255,255,255,0.15)"
                strokeWidth={1}
                strokeDasharray="3 2"
              />
              {/* Tooltip box */}
              <rect x={tipX} y={tipY} width={120} height={90} rx={6} fill="oklch(0.13 0.02 250)" stroke="rgba(255,255,255,0.1)" strokeWidth={1} />
              <text x={tipX + 8} y={tipY + 16} fill="rgba(255,255,255,0.5)" fontSize={9} fontFamily="DM Sans">{hoveredCandle.time}</text>
              {[
                { label: "O", val: hoveredCandle.open },
                { label: "H", val: hoveredCandle.high },
                { label: "L", val: hoveredCandle.low },
                { label: "C", val: hoveredCandle.close },
              ].map((row, ri) => (
                <g key={ri}>
                  <text x={tipX + 8} y={tipY + 30 + ri * 14} fill="rgba(255,255,255,0.4)" fontSize={9} fontFamily="JetBrains Mono">{row.label}</text>
                  <text x={tipX + 22} y={tipY + 30 + ri * 14} fill={ri === 3 ? color : "white"} fontSize={9} fontFamily="JetBrains Mono">
                    ${row.val.toLocaleString()}
                  </text>
                </g>
              ))}
            </g>
          );
        })()}
      </svg>
    </div>
  );
}
