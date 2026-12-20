import { cleanup, configure } from "@testing-library/react";
import { afterEach } from "vitest";
import "@testing-library/jest-dom/vitest";

// CI runners are slower than development machines; allow async queries more time.
configure({ asyncUtilTimeout: 5000 });

afterEach(() => {
  cleanup();
});
