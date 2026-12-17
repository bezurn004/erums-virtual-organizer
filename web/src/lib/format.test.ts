import { ageLevel, ageText, credits, hoursSince, signed } from "./format";

test("credits and signed numbers", () => {
  expect(credits(152340)).toBe("152,340");
  expect(credits(null)).toBe("—");
  expect(signed(210)).toBe("+210");
  expect(signed(-88)).toBe("-88");
  expect(signed(0)).toBe("0");
});

test("age text and shading", () => {
  expect(ageText(null)).toBe("never");
  expect(ageText(0)).toBe("now");
  expect(ageText(0.5)).toBe("30 min");
  expect(ageText(5.2)).toBe("5 h");
  expect(ageText(72)).toBe("3 d");
  expect([0.5, 3, 12, 48, 100, null].map(ageLevel)).toEqual([0, 1, 2, 3, 4, 4]);
});

test("hours since a time", () => {
  const now = Date.parse("2026-12-15T12:00:00Z");
  expect(hoursSince("2026-12-15T10:00:00Z", now)).toBe(2);
  expect(hoursSince(null, now)).toBeNull();
  expect(hoursSince("not a date", now)).toBeNull();
});
