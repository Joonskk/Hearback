"use client";

import Link from "next/link";
import { useState, useTransition } from "react";

import { StatusBadge } from "@/app/applications/status-badge";
import { decideProposal } from "@/app/ask/actions";
import { CompanyTile } from "@/components/company-tile";
import { ErrorBox } from "@/components/error-box";
import { card, primaryButton, secondaryButton } from "@/components/styles";
import type { StatusProposalBlock } from "@/lib/agent";
import { DEMO } from "@/lib/nav";

/** A status change the agent suggests. Nothing changes until the user presses Approve. */
export function ProposalCard({
  proposal,
  base,
}: {
  proposal: StatusProposalBlock;
  base: string;
}) {
  const [decision, setDecision] = useState(proposal.decision);
  const [message, setMessage] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();
  const { application, from_status, to_status } = proposal;

  function decide(choice: "approve" | "dismiss") {
    if (base === DEMO) {
      setDecision(choice === "approve" ? "approved" : "dismissed");
      return; // the demo has nothing to save
    }
    startTransition(async () => {
      const result = await decideProposal(proposal.id, choice);
      if ("message" in result) {
        setMessage(result.message);
      } else {
        setDecision(result.data.decision);
        setMessage(null);
      }
    });
  }

  return (
    <section className={`${card} flex flex-col gap-4`}>
      <div className="flex items-center gap-3">
        <CompanyTile name={application.company_name} />
        <Link
          href={`${base}/applications/${application.id}`}
          className="min-w-0 flex-1 wrap-break-word hover:underline"
        >
          <span className="block font-medium">{application.company_name}</span>
          <span className="block text-sm text-muted">{application.title}</span>
        </Link>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="flex items-center gap-2 text-sm">
          <StatusBadge status={from_status} />
          <span aria-label="to">→</span>
          <StatusBadge status={to_status} />
        </p>
        {decision === null ? (
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => decide("dismiss")}
              disabled={isPending}
              className={secondaryButton}
            >
              Dismiss
            </button>
            <button
              type="button"
              onClick={() => decide("approve")}
              disabled={isPending}
              className={primaryButton}
            >
              Approve
            </button>
          </div>
        ) : (
          <p role="status" className="text-sm font-medium text-muted">
            {decision === "approved" ? "Approved" : "Dismissed"}
          </p>
        )}
      </div>
      <ErrorBox message={message} />
    </section>
  );
}
