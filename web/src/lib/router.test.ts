import { act, renderHook } from "@testing-library/react";
import { buildHash, parseHash, useHash } from "./router";

test("parse and build hash URLs", () => {
  expect(parseHash("")).toMatchObject({ page: "" });
  const loc = parseHash("#/routes?cargo_cu=60&sort=unit");
  expect(loc.page).toBe("routes");
  expect(loc.query.get("cargo_cu")).toBe("60");
  expect(buildHash("routes", { cargo_cu: "60", credits: undefined, sort: "" })).toBe(
    "#/routes?cargo_cu=60",
  );
  expect(buildHash("")).toBe("#/");
});

test("filters are kept in the address", () => {
  window.location.hash = "#/routes?sort=unit";
  const { result } = renderHook(() => useHash());
  act(() => result.current.set({ cargo_cu: "24" }));
  expect(window.location.hash).toBe("#/routes?sort=unit&cargo_cu=24");
  expect(result.current.query.get("cargo_cu")).toBe("24");
  act(() => result.current.set({ sort: undefined }));
  expect(window.location.hash).toBe("#/routes?cargo_cu=24");
});
