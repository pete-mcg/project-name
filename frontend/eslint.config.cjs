// why: ESLint is used here only for naming conventions because Oxlint does not cover
// this style rule. Full frontend linting remains handled by Oxlint.
const tsParser = require("@typescript-eslint/parser");
const tsPlugin = require("@typescript-eslint/eslint-plugin");
const checkFile = require("eslint-plugin-check-file");

const noUnderscoreAffixes = {
  leadingUnderscore: "forbid",
  trailingUnderscore: "forbid",
};

module.exports = [
  {
    files: ["**/*.{ts,tsx}"],
    languageOptions: {
      parser: tsParser,
    },
    plugins: {
      "@typescript-eslint": tsPlugin,
      "check-file": checkFile,
    },
    rules: {
      "check-file/filename-naming-convention": [
        "error",
        {
          "**/*.{ts,tsx}": "KEBAB_CASE",
        },
        {
          ignoreMiddleExtensions: true,
        },
      ],
      "check-file/folder-naming-convention": [
        "error",
        {
          "{src,tests}/**/": "KEBAB_CASE",
        },
        {
          ignoreWords: ["__tests__", "@x"],
        },
      ],
      "@typescript-eslint/naming-convention": [
        "error",

        // why: External APIs sometimes require quoted names that cannot follow TS identifier casing.
        {
          selector: ["property", "method", "enumMember", "classicAccessor", "autoAccessor"],
          modifiers: ["requiresQuotes"],
          format: null,
        },

        {
          selector: "import",
          format: ["strictCamelCase", "StrictPascalCase", "UPPER_CASE"],
          ...noUnderscoreAffixes,
        },

        {
          selector: "variable",
          modifiers: ["const", "global"],
          format: ["strictCamelCase", "StrictPascalCase", "UPPER_CASE"],
          ...noUnderscoreAffixes,
        },

        // why: JSX component aliases are values, but React requires PascalCase names when rendering them.
        {
          selector: "variable",
          modifiers: ["const"],
          format: ["strictCamelCase", "StrictPascalCase", "UPPER_CASE"],
          ...noUnderscoreAffixes,
        },

        {
          selector: "variable",
          format: ["strictCamelCase"],
          ...noUnderscoreAffixes,
        },

        {
          selector: "function",
          format: ["strictCamelCase", "StrictPascalCase"],
          ...noUnderscoreAffixes,
        },

        // why: Leading underscores mark callback parameters required by a signature but intentionally unused (e.g. `_request`).
        {
          selector: "parameter",
          format: ["strictCamelCase"],
          leadingUnderscore: "allow",
          trailingUnderscore: "forbid",
        },

        {
          selector: "property",
          modifiers: ["static", "readonly"],
          format: ["UPPER_CASE"],
          ...noUnderscoreAffixes,
        },

        {
          selector: "memberLike",
          format: ["strictCamelCase"],
          ...noUnderscoreAffixes,
        },

        {
          selector: "enumMember",
          format: ["StrictPascalCase"],
          ...noUnderscoreAffixes,
        },

        {
          selector: "interface",
          format: ["StrictPascalCase"],
          custom: {
            regex: "(^I[A-Z]|Interface$)",
            match: false,
          },
          ...noUnderscoreAffixes,
        },

        {
          selector: "typeLike",
          format: ["StrictPascalCase"],
          ...noUnderscoreAffixes,
        },

        {
          selector: "default",
          format: ["strictCamelCase"],
          ...noUnderscoreAffixes,
        },
      ],
    },
  },
];
