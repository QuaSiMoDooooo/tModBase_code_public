from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.agent.service import (
    answer_direct,
    append_message,
    build_title,
    classify_intent,
    ensure_session,
    evidence_text,
    finalize_answer,
    get_model_config,
    get_rag_embedding_status,
    non_retrieval_evidence_text,
    open_session,
    plan_and_execute_workflow,
    rebuild_rag_embedding_index,
    replace_history,
    route_conversation_request,
    get_ai_workflow_config,
    review_answer_with_final_critic,
    stream_answer_with_context,
    stream_direct_answer,
    style_prompt_for_intent,
    transform_history_answer,
)


router = APIRouter(prefix="/chat/api", tags=["ai-agent"])


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    stream: bool = True
    model: str | None = None
    history: list[ChatMessage] | None = None
    deep_review: bool = True


class TitleRequest(BaseModel):
    messages: list[dict] = Field(default_factory=list)


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.get("/models")
async def chat_model_options():
    return get_model_config()


@router.get("/application/profile")
async def chat_application_profile():
    config = get_model_config()
    return {
        "data": {
            "id": "tmodbase-chat",
            "name": "tModBot",
            "active_provider": config.get("active_provider"),
            "active_model": config.get("active_model"),
            "model_options": config.get("model_options") or [],
        }
    }


@router.get("/rag/embedding/status")
async def rag_embedding_status():
    return {"data": get_rag_embedding_status()}


@router.post("/rag/embedding/rebuild")
async def rag_embedding_rebuild():
    return {"data": await rebuild_rag_embedding_index()}


@router.get("/open")
async def chat_open():
    return {"data": await open_session()}


@router.post("/title")
async def chat_title(payload: TitleRequest):
    return {"title": await build_title(payload.messages)}


@router.post("/chat_message/{chat_id}")
async def chat_message(chat_id: str, payload: ChatRequest):
    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="missing message")

    history = [item.model_dump() for item in payload.history or []]
    if history:
        await replace_history(chat_id, history)
    await append_message(chat_id, "user", message)
    session = await ensure_session(chat_id)
    model = payload.model or get_model_config().get("active_model") or "tmodbase-local"

    async def generate():
        complete = ""
        try:
            yield _sse({
                "type": "status",
                "status": "Analyzing question",
                "detail": "Checking whether this request needs conversation handling or database evidence.",
            })
            route = route_conversation_request(
                message,
                session.get("messages") or [],
                deep_review=payload.deep_review,
            )
            route_name = route.route
            intent = classify_intent(message)
            lang = "zh" if any("\u4e00" <= ch <= "\u9fff" for ch in message) else "en"
            style_prompt = style_prompt_for_intent(intent, lang)
            yield _sse({
                "type": "status",
                "status": "Routing request",
                "detail": f"Selected route: {route_name}; intent: {intent}.",
            })

            if route_name == "clarify":
                complete = route.clarification_question
                yield _sse({
                    "type": "status",
                    "status": "Asking for clarification",
                    "detail": "The request references prior conversation ambiguously, so no retrieval is started.",
                })
                yield _sse({"type": "content", "content": complete})
                await append_message(chat_id, "assistant", complete)
                yield _sse({"type": "evidence", "content": non_retrieval_evidence_text(route_name)})
                yield "data: [DONE]\n\n"
                return

            if route_name == "history_transform":
                complete = await transform_history_answer(route, model=model)
                yield _sse({
                    "type": "status",
                    "status": "Transforming previous answer",
                    "detail": "Using conversation history only, without database retrieval.",
                })
                if payload.stream:
                    for chunk in _chunk_text(complete):
                        yield _sse({"type": "content", "content": chunk})
                else:
                    yield _sse({"type": "content", "content": complete})
                await append_message(chat_id, "assistant", complete)
                yield _sse({"type": "evidence", "content": non_retrieval_evidence_text(route_name)})
                yield "data: [DONE]\n\n"
                return

            if route_name == "direct_answer":
                yield _sse({
                    "type": "status",
                    "status": "Responding directly",
                    "detail": "This request does not need database retrieval.",
                })
                if payload.stream:
                    async for chunk in stream_direct_answer(message, session.get("messages") or [], model=model):
                        complete += chunk
                        yield _sse({"type": "content", "content": chunk})
                else:
                    complete = await answer_direct(message, session.get("messages") or [], model=model)
                    yield _sse({"type": "content", "content": complete})
                await append_message(chat_id, "assistant", complete)
                yield _sse({"type": "evidence", "content": non_retrieval_evidence_text(route_name)})
                yield "data: [DONE]\n\n"
                return

            yield _sse({
                "type": "status",
                "status": "Searching tModBase data",
                "detail": "Planning database tools because this request needs grounded evidence.",
            })
            tools, workflow_events = await plan_and_execute_workflow(message, deep_review=payload.deep_review)
            for event in workflow_events:
                yield _sse(event)

            if tools:
                yield _sse({
                    "type": "status",
                    "status": "Drafting final answer",
                    "detail": "Synthesizing the database evidence into a grounded response.",
                })
            else:
                yield _sse({
                    "type": "status",
                    "status": "Responding directly",
                    "detail": "This looks like a conversational message, so no database retrieval is needed.",
                })
            if payload.stream:
                async for chunk in stream_answer_with_context(
                    message,
                    session.get("messages") or [],
                    tools,
                    model=model,
                ):
                    complete += chunk
                    yield _sse({"type": "content", "content": chunk})
                if complete:
                    yield _sse({
                        "type": "draft_preview",
                        "label": "Streamed answer preview",
                        "content": _preview_text(complete),
                    })
                workflow = get_ai_workflow_config(deep_review=payload.deep_review)
                if workflow.get("final_critic_enable"):
                    reviewed, tools, review_events = await review_answer_with_final_critic(
                        message,
                        session.get("messages") or [],
                        complete,
                        tools,
                        workflow,
                        model=model,
                    )
                    for event in review_events:
                        yield _sse(event)
                    if reviewed and reviewed != complete:
                        complete = reviewed
                        yield _sse({"type": "content_replace", "content": complete})
            else:
                complete, final_events = await finalize_answer(
                    message,
                    session.get("messages") or [],
                    tools,
                    model=model,
                    deep_review=payload.deep_review,
                )
                for event in final_events:
                    yield _sse(event)
                yield _sse({"type": "content", "content": complete})

            await append_message(chat_id, "assistant", complete)
            yield _sse({"type": "evidence", "content": evidence_text(tools)})
        except Exception as exc:
            yield _sse({"type": "error", "content": f"Error: {exc}"})
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _chunk_text(text_value: str, size: int = 80):
    text_value = str(text_value or "")
    if not text_value:
        yield ""
        return
    for idx in range(0, len(text_value), size):
        yield text_value[idx: idx + size]


def _preview_text(text_value: str, size: int = 320) -> str:
    text_value = " ".join(str(text_value or "").split())
    if len(text_value) <= size:
        return text_value
    return text_value[:size].rstrip() + "..."
