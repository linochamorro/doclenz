import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { App } from "../../frontend/src/App";

describe("App foundation", () => {
  it("renders the DocLenz product heading", () => {
    const markup = renderToStaticMarkup(createElement(App));

    expect(markup).toMatch(/<h1\b[^>]*>DocLenz<\/h1>/);
  });
});
