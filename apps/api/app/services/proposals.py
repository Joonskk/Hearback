"""The user's decision on a status change the agent suggested."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import APIError
from app.models import AgentProposal, AgentRun, User
from app.services import applications


def approve(session: Session, user: User, proposal_id: uuid.UUID) -> AgentProposal:
    proposal = _get_undecided(session, user, proposal_id)
    application = applications.get_application(
        session, user, proposal.application_id, for_update=True
    )
    if application.status != proposal.from_status:
        raise APIError(
            409,
            "proposal_outdated",
            f"This application is now {application.status}, not {proposal.from_status}",
        )
    applications.set_status(application, proposal.to_status, source="agent")
    proposal.decision = "approved"
    session.commit()  # both changes are saved together, or neither
    return proposal


def dismiss(session: Session, user: User, proposal_id: uuid.UUID) -> AgentProposal:
    proposal = _get_undecided(session, user, proposal_id)
    proposal.decision = "dismissed"
    session.commit()
    return proposal


def _get_undecided(session: Session, user: User, proposal_id: uuid.UUID) -> AgentProposal:
    # The lock makes a second click wait, so it sees the first one's decision.
    proposal = session.scalar(
        select(AgentProposal)
        .join(AgentRun, AgentProposal.run_id == AgentRun.id)
        .where(AgentProposal.id == proposal_id, AgentRun.user_id == user.id)
        .with_for_update(of=AgentProposal)
    )
    if proposal is None:
        raise APIError(404, "not_found", "Proposal not found")
    if proposal.decision is not None:
        raise APIError(409, "proposal_decided", f"You already {proposal.decision} this change")
    return proposal
