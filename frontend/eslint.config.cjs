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
      "@typescript-eslint/naming-convention": [
        "error",

        // why: External APIs sometimes require quoted names that cannot follow TS identifier casing.
        {
          // oxlint-disable-next-line unicorn/no-null -- why: @typescript-eslint/naming-convention requires null to exempt a selector.
          format: null,
          modifiers: ["requiresQuotes"],
          selector: ["property", "method", "enumMember", "classicAccessor", "autoAccessor"],
        },

        {
          format: ["strictCamelCase", "StrictPascalCase", "UPPER_CASE"],
          selector: "import",
          ...noUnderscoreAffixes,
        },

        {
          format: ["strictCamelCase", "StrictPascalCase", "UPPER_CASE"],
          modifiers: ["const", "global"],
          selector: "variable",
          ...noUnderscoreAffixes,
        },

        // why: JSX component aliases are values, but React requires PascalCase names when rendering them.
        {
          format: ["strictCamelCase", "StrictPascalCase", "UPPER_CASE"],
          modifiers: ["const"],
          selector: "variable",
          ...noUnderscoreAffixes,
        },

        {
          format: ["strictCamelCase"],
          selector: "variable",
          ...noUnderscoreAffixes,
        },

        {
          format: ["strictCamelCase", "StrictPascalCase"],
          selector: "function",
          ...noUnderscoreAffixes,
        },

        // why: Leading underscores mark callback parameters required by a signature but intentionally unused (e.g. `_request`).
        {
          format: ["strictCamelCase"],
          leadingUnderscore: "allow",
          selector: "parameter",
          trailingUnderscore: "forbid",
        },

        {
          format: ["UPPER_CASE"],
          modifiers: ["static", "readonly"],
          selector: "property",
          ...noUnderscoreAffixes,
        },

        {
          format: ["strictCamelCase"],
          selector: "memberLike",
          ...noUnderscoreAffixes,
        },

        {
          format: ["StrictPascalCase"],
          selector: "enumMember",
          ...noUnderscoreAffixes,
        },

        {
          custom: {
            match: false,
            regex: "(^I[A-Z]|Interface$)",
          },
          format: ["StrictPascalCase"],
          selector: "interface",
          ...noUnderscoreAffixes,
        },

        {
          format: ["StrictPascalCase"],
          selector: "typeLike",
          ...noUnderscoreAffixes,
        },

        {
          format: ["strictCamelCase"],
          selector: "default",
          ...noUnderscoreAffixes,
        },
      ],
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
    },
  },
];
