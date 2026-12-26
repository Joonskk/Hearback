import Image from "next/image";

import { companyLogo, tileColor } from "@/lib/company";

/** The company's logo, or its first letter on a colored square if we don't have one. */
export function CompanyTile({
  name,
  large = false,
}: {
  name: string;
  large?: boolean;
}) {
  const size = large ? "size-14 text-2xl" : "size-10";
  const logo = companyLogo(name);
  if (logo !== undefined) {
    return (
      <span
        aria-hidden="true"
        className={`grid ${size} shrink-0 place-items-center rounded-xl border bg-white`}
      >
        <Image
          src={logo}
          alt=""
          width={36}
          height={36}
          className={`${large ? "size-9" : "size-7"} object-contain`}
        />
      </span>
    );
  }

  return (
    <span
      aria-hidden="true"
      className={`grid ${size} shrink-0 place-items-center rounded-xl font-semibold text-white ${tileColor(name)}`}
    >
      {name.charAt(0).toUpperCase()}
    </span>
  );
}
