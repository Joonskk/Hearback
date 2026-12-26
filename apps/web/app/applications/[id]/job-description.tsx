"use client";

import { useState } from "react";

import { textLink } from "@/components/styles";

/** The posting's text. A long one starts cut off, with a button to show the rest. */
export function JobDescription({ text }: { text: string }) {
  const [expanded, setExpanded] = useState(false);
  const isLong = text.length > 900 || text.split("\n").length > 14;

  return (
    <>
      <p
        className={`wrap-break-word whitespace-pre-wrap text-muted ${
          isLong && !expanded ? "line-clamp-14" : ""
        }`}
      >
        {text}
      </p>
      {isLong && (
        <button
          type="button"
          onClick={() => setExpanded(!expanded)}
          aria-expanded={expanded}
          className={`mt-3 text-sm ${textLink}`}
        >
          {expanded ? "Show less" : "Show more"}
        </button>
      )}
    </>
  );
}
