import js from "@eslint/js";
import globals from "globals";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";
import tseslint from "typescript-eslint";

export default tseslint.config(
  { ignores: ["dist", "src/api/generated"] },
  {
    extends: [js.configs.recommended, ...tseslint.configs.recommended],
    files: ["**/*.{ts,tsx}"],
    languageOptions: {
      ecmaVersion: 2020,
      globals: globals.browser,
    },
    plugins: {
      "react-hooks": reactHooks,
      "react-refresh": reactRefresh,
    },
    rules: {
      ...reactHooks.configs.recommended.rules,
      "react-refresh/only-export-components": [
        "warn",
        // shadcn components (src/components/ui) export their cva variants next to the component.
        { allowConstantExport: true, allowExportNames: ["badgeVariants", "buttonVariants", "toggleVariants"] },
      ],
      // Unused code is an error. Name an intentionally unused binding `_x`; dropping keys with
      // `const { a, ...rest } = obj` is allowed (as tsc's noUnusedLocals allows it).
      "@typescript-eslint/no-unused-vars": [
        "error",
        {
          argsIgnorePattern: "^_",
          varsIgnorePattern: "^_",
          caughtErrorsIgnorePattern: "^_",
          destructuredArrayIgnorePattern: "^_",
          ignoreRestSiblings: true,
        },
      ],
    },
  },
  {
    // Mock data stays at the feature edge (src/mocks/README.md): the API layer and the UI
    // kit never depend on it, so deleting a mock only touches the features that use it.
    files: ["src/api/**/*.{ts,tsx}", "src/components/**/*.{ts,tsx}"],
    rules: {
      "no-restricted-imports": [
        "error",
        { patterns: [{ group: ["@/mocks", "@/mocks/*"], message: "src/api and src/components must not import mocks." }] },
      ],
    },
  }
);
