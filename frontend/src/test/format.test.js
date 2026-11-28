import { describe, expect, it } from "vitest";
import {
  formatBytes,
  formatClock,
  formatDate,
  formatDuration,
  formatPercent,
  severityClass,
  titleCase,
} from "../format";

describe("format helpers", () => {
  it("formats durations and clock positions", () => {
    expect(formatDuration(0)).toBe("0:00");
    expect(formatDuration(65)).toBe("1:05");
    expect(formatDuration(3_725)).toBe("1h 2m");
    expect(formatClock(0)).toBe("00:00.0");
    expect(formatClock(61.25)).toBe("01:01.3");
    expect(formatClock(-4)).toBe("00:00.0");
  });

  it("formats percentages, bytes, and labels", () => {
    expect(formatPercent(0.873, 0)).toBe("87%");
    expect(formatPercent(0.5, 1)).toBe("50.0%");
    expect(formatBytes(0)).toBe("0 B");
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(2_048)).toBe("2.0 KB");
    expect(formatBytes(5 * 1024 * 1024)).toBe("5.0 MB");
    expect(titleCase("glass_breaking")).toBe("Glass Breaking");
    expect(titleCase("")).toBe("");
  });

  it("maps severities to CSS classes", () => {
    expect(severityClass("WARNING")).toBe("severity-warning");
    expect(severityClass("CRITICAL")).toBe("severity-critical");
    expect(severityClass(undefined)).toBe("severity-peaceful");
  });

  it("formats dates defensively", () => {
    expect(formatDate(null)).toBe("—");
    expect(formatDate("not-a-date")).toBe("—");
    expect(formatDate(1_700_000_000)).toMatch(/2023/);
  });
});
