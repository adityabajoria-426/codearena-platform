import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import React from "react";
import { ErrorBox, Spinner, Empty, Tag, Heading } from "@/components/ui";

describe("UI Components", () => {
  it("renders ErrorBox when error string is provided", () => {
    render(<ErrorBox error="Invalid credentials entered" />);
    const alert = screen.getByRole("alert");
    expect(alert).toBeInTheDocument();
    expect(alert).toHaveTextContent("Invalid credentials entered");
  });

  it("does not render ErrorBox when error is empty", () => {
    const { container } = render(<ErrorBox error="" />);
    expect(container).toBeEmptyDOMElement();
  });

  it("renders Spinner with loading text", () => {
    render(<Spinner />);
    expect(screen.getByText(/Loading/i)).toBeInTheDocument();
  });

  it("renders Empty state with message", () => {
    render(<Empty>No challenges found</Empty>);
    expect(screen.getByText("No challenges found")).toBeInTheDocument();
  });

  it("renders Tag with correct styling class", () => {
    render(<Tag kind="Medium">Medium</Tag>);
    const tag = screen.getByText("Medium");
    expect(tag).toBeInTheDocument();
    expect(tag).toHaveClass("tag medium");
  });

  it("renders Heading with eyebrow, title and children", () => {
    render(
      <Heading eyebrow="Practice" title="Problem Catalog">
        Browse coding exercises.
      </Heading>
    );
    expect(screen.getByText("Practice")).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Problem Catalog");
    expect(screen.getByText("Browse coding exercises.")).toBeInTheDocument();
  });
});
