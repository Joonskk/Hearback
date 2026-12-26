import Image from "next/image";

import { OnlineLogo } from "@/components/online-logo";
import { companyLogo, onlineLogoUrl, tileColor } from "@/lib/company";

/** The company's logo, or its first letter on a colored square if we can't find one. */
export function CompanyTile({
  name,
  large = false,
}: {
  name: string;
  large?: boolean;
}) {
  const size = large ? "size-14 text-2xl" : "size-10";
  const logoTile = `grid ${size} shrink-0 place-items-center rounded-xl border bg-white`;
  const logoImage = `${large ? "size-9" : "size-7"} object-contain`;

  const logo = companyLogo(name);
  if (logo !== undefined) {
    return (
      <span aria-hidden="true" className={logoTile}>
        <Image src={logo} alt="" width={36} height={36} className={logoImage} />
      </span>
    );
  }

  const letter = (
    <span
      aria-hidden="true"
      className={`grid ${size} shrink-0 place-items-center rounded-xl font-semibold text-white ${tileColor(name)}`}
    >
      {name.charAt(0).toUpperCase()}
    </span>
  );
  const url = onlineLogoUrl(name, process.env.NEXT_PUBLIC_LOGO_DEV_KEY);
  if (url === undefined) {
    return letter;
  }
  return (
    <OnlineLogo
      key={url}
      src={url}
      tileClass={logoTile}
      // Some logos have their own background color, so round its corners too.
      imageClass={`${logoImage} rounded-md`}
      fallback={letter}
    />
  );
}
