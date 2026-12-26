"use client";

import Image from "next/image";
import { type ReactNode, useState } from "react";

/** A logo from another site. If it can't be loaded, shows the fallback instead. */
export function OnlineLogo({
  src,
  tileClass,
  imageClass,
  fallback,
}: {
  src: string;
  tileClass: string;
  imageClass: string;
  fallback: ReactNode;
}) {
  const [failed, setFailed] = useState(false);
  if (failed) {
    return fallback;
  }

  return (
    <span
      aria-hidden="true"
      className={tileClass}
      // Zooms far into the logo near its top-left corner, so the tile takes the
      // logo's own background color. A clear corner leaves the tile white.
      style={{
        backgroundImage: `url("${src}")`,
        backgroundSize: "2000%",
        backgroundPosition: "7.5% 7.5%",
      }}
    >
      <Image
        // The image can fail before React starts and onError is ready, so check once here too.
        ref={(image) => {
          if (image !== null && image.complete && image.naturalWidth === 0) {
            setFailed(true);
          }
        }}
        src={src}
        alt=""
        width={36}
        height={36}
        // The browser loads it straight from the logo site, not through our server.
        unoptimized
        onError={() => setFailed(true)}
        className={imageClass}
      />
    </span>
  );
}
