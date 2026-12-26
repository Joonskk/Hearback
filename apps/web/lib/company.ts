// Each one has a file in public/logos, such as google.svg.
const COMPANIES_WITH_LOGO = [
  "adobe",
  "airbnb",
  "amazon",
  "anthropic",
  "apple",
  "atlassian",
  "cloudflare",
  "coinbase",
  "databricks",
  "datadog",
  "discord",
  "doordash",
  "dropbox",
  "figma",
  "github",
  "google",
  "ibm",
  "intel",
  "linkedin",
  "meta",
  "microsoft",
  "netflix",
  "notion",
  "nvidia",
  "openai",
  "oracle",
  "palantir",
  "pinterest",
  "reddit",
  "robinhood",
  "salesforce",
  "shopify",
  "snowflake",
  "spotify",
  "stripe",
  "tesla",
  "tiktok",
  "uber",
];

const TILE_COLORS = [
  "bg-[#2f6fde]",
  "bg-[#0e8074]",
  "bg-[#c2477f]",
  "bg-[#7a4fd0]",
  "bg-[#17657f]",
  "bg-[#b5561c]",
  "bg-[#4d7a2c]",
  "bg-[#8a5a2b]",
];

/** Picks a color from the name, so a company has the same color everywhere. */
export function tileColor(name: string): string {
  let hash = 0;
  for (const letter of name.toLowerCase()) {
    hash = (hash * 31 + letter.charCodeAt(0)) % 1000;
  }
  return TILE_COLORS[hash % TILE_COLORS.length];
}

/** The path of a known company's logo. "Google" and "TikTok USDS JV" match; others get undefined. */
export function companyLogo(name: string): string | undefined {
  const lower = name.trim().toLowerCase();
  const company = COMPANIES_WITH_LOGO.find(
    (known) => lower === known || lower.startsWith(`${known} `),
  );
  return company === undefined ? undefined : `/logos/${company}.svg`;
}
