import { useMemo } from "react";
import { AudioLines } from "lucide-react";
import { formatClock } from "../format";

const COLORS = {
  emergency: "var(--danger)",
  human: "var(--sky)",
  music: "var(--violet)",
  nature: "var(--green)",
  ambient: "var(--slate)",
  speaker: "var(--accent)",
};

export default function Timeline({ items = [], duration = 0, emptyLabel = "No timed events were detected." }) {
  const rows = useMemo(() => {
    const grouped = new Map();
    items.forEach((item) => {
      const label = item.label || item.speaker || "Event";
      if (!grouped.has(label)) grouped.set(label, []);
      grouped.get(label).push(item);
    });
    return Array.from(grouped.entries()).map(([label, entries]) => ({
      label,
      category: entries[0]?.category || "speaker",
      entries,
    }));
  }, [items]);

  if (!rows.length) {
    return (
      <div className="timeline-empty">
        <AudioLines size={18} />
        <span>{emptyLabel}</span>
      </div>
    );
  }

  const total = Number(duration) || Math.max(...items.map((item) => Number(item.end) || 0), 1);
  const ticks = [0, 0.25, 0.5, 0.75, 1];

  return (
    <div className="timeline">
      <div className="timeline-ruler" aria-hidden="true">
        {ticks.map((tick) => (
          <span key={tick} style={{ left: `${tick * 100}%` }}>
            {formatClock(total * tick)}
          </span>
        ))}
      </div>
      <div className="timeline-rows">
        {rows.map((row) => (
          <div className="timeline-row" key={row.label}>
            <span className="timeline-label" title={row.label}>
              {row.label}
            </span>
            <div className="timeline-track">
              {row.entries.map((entry, index) => {
                const start = Math.max(0, Number(entry.start) || 0);
                const end = Math.max(start + 0.1, Number(entry.end) || start + 0.4);
                const left = Math.min(100, (start / total) * 100);
                const width = Math.max(0.7, Math.min(100 - left, ((end - start) / total) * 100));
                const color = COLORS[entry.category] || COLORS[row.category] || COLORS.speaker;
                const confidence = entry.score ?? entry.confidence;
                return (
                  <span
                    key={`${row.label}-${index}`}
                    className="timeline-block"
                    style={{ left: `${left}%`, width: `${width}%`, background: color }}
                    title={`${row.label} · ${formatClock(start)}–${formatClock(end)}${
                      confidence !== undefined ? ` · confidence ${Number(confidence).toFixed(2)}` : ""
                    }`}
                  />
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
