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
