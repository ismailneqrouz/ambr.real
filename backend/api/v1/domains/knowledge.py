"""Knowledge router."""

from __future__ import annotations


from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.services.knowledge_service.models import KnowledgeDocument
from backend.services.knowledge_service.schemas import (
    KnowledgeCreate,
    KnowledgeOut,
    KnowledgeStateChange,
)

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


def _out(d: KnowledgeDocument) -> KnowledgeOut:
    return KnowledgeOut(
        id=d.id, title=d.title, doc_type=d.doc_type, summary=d.summary, source_url=d.source_url,
        tags=d.tags, embedding_status=d.embedding_status, status=d.status, version=d.version,
        metadata=d.metadata.to_dict(),
    )


@router.get("", response_model=list[KnowledgeOut])
def list_knowledge(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> list[KnowledgeOut]:
    return [_out(d) for d in kernel.sdk.domains.knowledge.list(ctx)]


@router.post("", response_model=KnowledgeOut, status_code=201)
def create_knowledge(
    body: KnowledgeCreate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> KnowledgeOut:
    return _out(kernel.sdk.domains.knowledge.create_document(ctx, **body.model_dump()))


@router.post("/{doc_id}/transition", response_model=KnowledgeOut)
def transition_knowledge(
    doc_id: str,
    body: KnowledgeStateChange,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> KnowledgeOut:
    return _out(kernel.sdk.domains.knowledge.change_state(ctx, doc_id, body.target_state, reason=body.reason))
