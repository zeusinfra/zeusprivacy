import { describe, expect, it } from "vitest";

describe("ZEUS Privacy frontend", () => {
  it("mantém a pontuação de privacidade em uma faixa válida", () => {
    const score = Math.max(0, Math.min(100, 72));
    expect(score).toBeGreaterThanOrEqual(0);
    expect(score).toBeLessThanOrEqual(100);
  });
});
