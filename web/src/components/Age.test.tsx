import { render, screen } from "@testing-library/react";
import { Age, Price } from "./Age";

test("prices show their age, and reports are marked", () => {
  render(
    <>
      <Price value={466} hours={0.5} source="dock" />
      <Price value={520} hours={30} source="best_price" />
      <Price value={null} />
      <Age hours={200} />
    </>,
  );
  expect(screen.getByText("30 min")).toHaveClass("age-0");
  const report = screen.getByText("≈ 30 h");
  expect(report).toHaveClass("age-3", "report");
  expect(report).toHaveAttribute("title", "best-price report");
  expect(screen.getByText("—")).toBeInTheDocument();
  expect(screen.getByText("8 d")).toHaveClass("age-4");
});
