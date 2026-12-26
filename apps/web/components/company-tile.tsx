import { tileColor } from "@/lib/company";

/** The company's first letter on a colored square, in place of a logo. */
export function CompanyTile({ name }: { name: string }) {
  return (
    <span
      aria-hidden="true"
      className={`grid size-10 shrink-0 place-items-center rounded-xl font-semibold text-white ${tileColor(name)}`}
    >
      {name.charAt(0).toUpperCase()}
    </span>
  );
}
