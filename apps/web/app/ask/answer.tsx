"use client";

import { CompanyTile } from "@/components/company-tile";
import { DocumentTile } from "@/components/document-tile";
import { card } from "@/components/styles";
import {
  answerBlocks,
  type AskResponse,
  type AskSource,
  describeSource,
  splitCitations,
} from "@/lib/ask";

export function Answer({ response }: { response: AskResponse }) {
  return (
    <>
      <div className={`${card} flex flex-col gap-3 leading-relaxed`}>
        {answerBlocks(response.answer).map((block, index) =>
          block.kind === "list" ? (
            <ul key={index} className="flex list-disc flex-col gap-1 pl-5">
              {block.lines.map((line, lineIndex) => (
                <li key={lineIndex}>
                  <CitedText text={line} />
                </li>
              ))}
            </ul>
          ) : (
            <p key={index} className="whitespace-pre-line">
              <CitedText text={block.lines.join("\n")} />
            </p>
          ),
        )}
      </div>
      {response.sources.length > 0 && (
        <section>
          <h2 className="mb-3 text-2xl">Sources</h2>
          <ol className="flex flex-col gap-3">
            {response.sources.map((source) => (
              <SourceCard key={source.chunk_id} source={source} />
            ))}
          </ol>
        </section>
      )}
    </>
  );
}

/** Text whose [n] markers link to source n. */
function CitedText({ text }: { text: string }) {
  return splitCitations(text).map((piece, index) =>
    piece.kind === "text" ? (
      piece.text
    ) : (
      <a
        key={index}
        href={`#source-${piece.number}`}
        onClick={() => openSource(piece.number)}
        aria-label={`Source ${piece.number}`}
        className="ml-1 inline-grid h-5 min-w-5 place-items-center rounded-md bg-soft px-1 text-xs font-semibold text-soft-ink hover:underline"
      >
        {piece.number}
      </a>
    ),
  );
}

/** Opens the source's card, so following a citation shows the text behind it. */
function openSource(number: number) {
  const details = document.querySelector<HTMLDetailsElement>(
    `#source-${number} details`,
  );
  if (details !== null) {
    details.open = true;
  }
}

function SourceCard({ source }: { source: AskSource }) {
  const { heading, detail } = describeSource(source);

  return (
    <li
      id={`source-${source.number}`}
      className="rounded-2xl border bg-card target:border-brand"
    >
      <details>
        <summary className="flex list-none items-center gap-3 rounded-2xl p-4 hover:bg-panel [&::-webkit-details-marker]:hidden">
          {source.source_type === "resume" ? (
            <DocumentTile />
          ) : (
            <CompanyTile name={heading} />
          )}
          <span className="min-w-0 flex-1 text-sm wrap-break-word">
            <span className="block font-medium">{heading}</span>
            <span className="block text-muted">{detail}</span>
          </span>
          <span className="grid h-6 min-w-6 place-items-center rounded-md bg-soft px-1 text-xs font-semibold text-soft-ink">
            {source.number}
          </span>
        </summary>
        <p className="border-t px-4 py-3 text-sm wrap-break-word whitespace-pre-wrap text-muted">
          {source.content}
        </p>
      </details>
    </li>
  );
}
