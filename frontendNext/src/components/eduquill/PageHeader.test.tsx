import { render, screen } from "@testing-library/react";
import PageHeader from "@/components/eduquill/PageHeader";

describe("PageHeader", () => {
  it("renders title and subtitle", () => {
    render(<PageHeader title="Test Title" subtitle="Test subtitle" />);
    expect(screen.getByText("Test Title")).toBeInTheDocument();
    expect(screen.getByText("Test subtitle")).toBeInTheDocument();
  });
});
