/** Address, file and name in the sidebar, in reading order. */
export const PAGES = [
  ["Start", "docs", "docs/README.md", "Overview"],
  ["Start", "docs/quick-start", "docs/quick-start.md", "Quick start"],
  ["Start", "docs/install", "docs/install.md", "Install"],
  ["Start", "docs/why", "docs/why.md", "Why errors stay hidden"],
  ["Start", "docs/how-it-works", "docs/how-it-works.md", "How it works"],
  ["Start", "docs/limits", "docs/limits.md", "Limits"],
  ["Fix", "docs/fix-cut-off", "docs/fix-cut-off.md", "Cut-off answers"],
  ["Fix", "docs/fix-errors", "docs/fix-errors.md", "Swallowed errors"],
  ["Fix", "docs/ignoring", "docs/ignoring.md", "Ignoring a finding"],
  ["Fix", "docs/troubleshooting", "docs/troubleshooting.md", "Troubleshooting"],
  ["Automate", "docs/github-action", "docs/github-action.md", "GitHub Action"],
  ["Automate", "docs/other-ci", "docs/other-ci.md", "Other CI"],
  ["Automate", "docs/output-formats", "docs/output-formats.md", "Output formats"],
  ["Automate", "docs/json-output", "docs/json-output.md", "JSON output"],
  ["Automate", "docs/cli", "docs/cli.md", "Command reference"],
  ["Automate", "docs/configuration", "docs/configuration.md", "Configuration"],
  ["Rules", "rules", "docs/rules/README.md", "All rules"],
  ["Rules", "rules/LE001", "docs/rules/LE001.md", "LE001"],
  ["Rules", "rules/LE003", "docs/rules/LE003.md", "LE003"],
  ["Project", "changelog", "CHANGELOG.md", "Changelog"],
] as const;

/** Files that are not pages of their own: each is shown below the page named. */
export const PARTS: Record<string, string> = {
  "docs/rules/about.md": "rules",
  "docs/history.md": "changelog",
  "docs/upgrading.md": "changelog",
};
