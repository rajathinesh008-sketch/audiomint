import { describe, expect, it } from "vitest";
import { PIPELINE_STAGES, STAGE_INDEX } from "../stages";

describe("pipeline stage metadata", () => {
  it("describes nine ordered stages", () => {
    expect(PIPELINE_STAGES).toHaveLength(9);
    expect(PIPELINE_STAGES[0].id).toBe("preprocessing");
    expect(PIPELINE_STAGES.at(-1).id).toBe("notification");
    expect(new Set(PIPELINE_STAGES.map((stage) => stage.id)).size).toBe(9);
  });

  it("maps each stage to its display index", () => {
    PIPELINE_STAGES.forEach((stage, index) => {
      expect(STAGE_INDEX[stage.id]).toBe(index);
    });
    expect(STAGE_INDEX.risk_assessment).toBe(7);
  });
});
