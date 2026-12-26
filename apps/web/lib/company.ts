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

// Companies whose site isn't just their name plus ".com".
const COMPANY_SITES: Record<string, string> = {
  semgrep: "semgrep.dev",
};

/** Our best guess at a company's site: "Two Sigma" → "twosigma.com". */
export function companySite(name: string): string | undefined {
  const lower = name
    .trim()
    .toLowerCase()
    .replace(/,? (inc|llc|ltd|corp|corporation)\.?$/, "");
  // Some companies are named after their site, like "Character.ai".
  if (/^[a-z0-9-]+\.[a-z]{2,}$/.test(lower)) {
    return lower;
  }
  const letters = lower.replace(/[^a-z0-9]/g, "");
  if (letters === "") {
    return undefined;
  }
  return Object.hasOwn(COMPANY_SITES, letters)
    ? COMPANY_SITES[letters]
    : `${letters}.com`;
}

/**
 * Where Logo.dev has this company's logo. Without a key there are no online logos.
 * It's looked up by site, because two companies can share a name but not a site.
 */
export function onlineLogoUrl(
  name: string,
  key: string | undefined,
): string | undefined {
  const site = companySite(name);
  if (key === undefined || key === "" || site === undefined) {
    return undefined;
  }
  const params = new URLSearchParams({
    token: key,
    size: "36",
    retina: "true",
    format: "png",
    fallback: "404", // an error instead of their placeholder, so we can show ours
  });
  return `https://img.logo.dev/${site}?${params}`;
}
