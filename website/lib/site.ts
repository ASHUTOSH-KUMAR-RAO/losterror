export const REPO = "https://github.com/ASHUTOSH-KUMAR-RAO/losterror";
export const COMMAND = "uvx losterror scan .";
export const TITLE = "LostError: find the LLM errors your users never see";
export const DESCRIPTION =
  "LostError is a static analyzer for Python code that uses the OpenAI or Anthropic SDK. It finds cut-off answers and swallowed errors.";
/** The public address: canonical links, the sitemap and the share image use it. */
export const SITE =
  process.env.SITE_URL ||
  (process.env.VERCEL_PROJECT_PRODUCTION_URL ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}` : "http://localhost:3000");
