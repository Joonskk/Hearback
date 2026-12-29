"use client";

import { useId } from "react";

import { ApplicationRows } from "@/app/applications/application-rows";
import { ProposalCard } from "@/app/ask/proposal-card";
import { CompanyTile } from "@/components/company-tile";
import { DocumentTile } from "@/components/document-tile";
import { card } from "@/components/styles";
import {
  type AgentResponse,
  type Block,
  describeStep,
  type Source,
  type Step,
} from "@/lib/agent";
import { answerBlocks, describeSource, splitCitations } from "@/lib/ask";

/** One answer of the chat. base is "/demo" in the demo. */
export function Answer({
  response,
  base = "",
}: {
  response: AgentResponse;
  base?: string;
}) {
  // Every answer has a source 1, so each one needs its own prefix.
  const id = useId();
  return (
    <>
      <div className={`${card} flex flex-col gap-3 leading-relaxed`}>
        {answerBlocks(response.answer).map((block, index) =>
          block.kind === "list" ? (
            <ul key={index} className="flex list-disc flex-col gap-1 pl-5">
              {block.lines.map((line, lineIndex) => (
                <li key={lineIndex}>
                  <CitedText text={line} id={id} />
                </li>
              ))}
            </ul>
          ) : (
            <p key={index} className="whitespace-pre-line">
              <CitedText text={block.lines.join("\n")} id={id} />
            </p>
          ),
        )}
        {response.stopped_early && (
          <p className="text-sm text-muted">
            This question took too long, so the answer may be incomplete.
          </p>
        )}
      </div>
      {response.blocks.map((block, index) => (
        <BlockView key={index} block={block} base={base} />
      ))}
      <div className="flex flex-col gap-3 text-sm">
        {response.sources.length > 0 && (
          <Sources sources={response.sources} id={id} />
        )}
        {response.steps.length > 0 && <Steps steps={response.steps} />}
      </div>
    </>
  );
}

/** One component for each type of block. */
function BlockView({ block, base }: { block: Block; base: string }) {
  switch (block.type) {
    case "job_list":
      return (
        <section className="flex flex-col gap-3">
          <p className="text-sm text-muted">
            {block.total === 1
              ? "1 application"
              : `${block.total} applications`}
          </p>
          <ApplicationRows
            initialItems={block.items}
            initialCursor={block.next_cursor}
            query={{ ...block.filters, oldest_first: block.oldest_first }}
            base={base}
          />
        </section>
      );
    case "status_proposal":
      return <ProposalCard proposal={block} base={base} />;
  }
}

function Steps({ steps }: { steps: Step[] }) {
  return (
    <details>
      <summary className="text-muted hover:text-foreground">
        {steps.length === 1 ? "1 step" : `${steps.length} steps`}
      </summary>
      <ol className="mt-2 flex list-decimal flex-col gap-1 pl-8 wrap-break-word text-muted">
        {steps.map((step, index) => (
          <li key={index}>{describeStep(step)}</li>
        ))}
      </ol>
    </details>
  );
}

function Sources({ sources, id }: { sources: Source[]; id: string }) {
  return (
    <details>
      <summary className="text-muted hover:text-foreground">
        {sources.length === 1 ? "1 source" : `${sources.length} sources`}
      </summary>
      <ol className="mt-3 flex flex-col gap-3">
        {sources.map((source, index) => (
          <SourceCard
            key={index}
            source={source}
            number={index + 1}
            id={`${id}-${index + 1}`}
          />
        ))}
      </ol>
    </details>
  );
}

/** Text whose [n] markers open source n of the same answer. */
function CitedText({ text, id }: { text: string; id: string }) {
  return splitCitations(text).map((piece, index) =>
    piece.kind === "text" ? (
      piece.text
    ) : (
      <button
        key={index}
        type="button"
        onClick={() => openSource(`${id}-${piece.number}`)}
        aria-label={`Source ${piece.number}`}
        className="ml-1 inline-grid h-5 min-w-5 place-items-center rounded-md bg-soft px-1 text-xs font-semibold text-soft-ink hover:underline"
      >
        {piece.number}
      </button>
    ),
  );
}

/** Opens the list of sources and the source's card, so following a citation shows its text. */
function openSource(id: string) {
  const source = document.getElementById(id);
  source?.closest("details")?.setAttribute("open", "");
  source?.querySelector("details")?.setAttribute("open", "");
  source?.focus(); // scrolls to it, and colors its border
}

function SourceCard({
  source,
  number,
  id,
}: {
  source: Source;
  number: number;
  id: string;
}) {
  const { heading, detail, isCompany } = describeSource(source);

  return (
    <li
      id={id}
      tabIndex={-1}
      className="rounded-2xl border bg-card outline-none focus:border-brand"
    >
      <details>
        <summary className="flex list-none items-center gap-3 rounded-2xl p-4 hover:bg-panel [&::-webkit-details-marker]:hidden">
          {isCompany ? <CompanyTile name={heading} /> : <DocumentTile />}
          <span className="min-w-0 flex-1 text-sm wrap-break-word">
            <span className="block font-medium">{heading}</span>
            <span className="block text-muted">{detail}</span>
          </span>
          <span className="grid h-6 min-w-6 place-items-center rounded-md bg-soft px-1 text-xs font-semibold text-soft-ink">
            {number}
          </span>
        </summary>
        <p className="border-t px-4 py-3 text-sm wrap-break-word whitespace-pre-wrap text-muted">
          {source.text}
        </p>
      </details>
    </li>
  );
}
