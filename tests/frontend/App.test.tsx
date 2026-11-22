import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";

import { App } from "../../frontend/src/App";

describe("App", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
  });

  it("monta el shell con la marca DocLenz y el proveedor de consultas", () => {
    render(<App />);

    expect(screen.getByText("DocLenz")).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: /navegación/i })).toBeInTheDocument();
  });
});
