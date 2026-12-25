import { render, screen } from "@testing-library/react";
import { VersionWarning } from "./VersionWarning";

const health = (plugin_version: string | null) => ({
  status: "ok",
  version: "0.8.2",
  database: "ok",
  plugin_version,
});

test("warns when the game runs another plugin version", () => {
  render(<VersionWarning health={health("0.8.0")} />);
  expect(screen.getByRole("alert")).toHaveTextContent("plugin 0.8.0, but the back end is 0.8.2");
});

test("stays quiet when they match or no plugin has connected", () => {
  render(<VersionWarning health={health("0.8.2")} />);
  render(<VersionWarning health={health(null)} />);
  render(<VersionWarning health={undefined} />);
  expect(screen.queryByRole("alert")).toBeNull();
});
