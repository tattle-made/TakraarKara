import csv
import io
import logging
import time
import uuid

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sqlmodel import select

logger = logging.getLogger(__name__)
from openai import OpenAI

from app import crud
from app.api.deps import AdminDep, CurrentUserDep, SessionDep
from app.core.config import settings
from app.models import (
    AnnotationTag,
    Conversation,
    ConversationCreate,
    Feedback,
    FeedbackCreate,
    FunctionalityType,
    Message,
    MessageCreate,
    MessageKind,
    MessageStatus,
)
from app.models.email import (
    EmailFeedbackRequest,
    EmailFeedbackResponse,
    EmailFeedbackUpdateRequest,
    EmailGenerateRequest,
    EmailGenerateResponse,
)
from app.models.feedback import AnnotationSpanCreate

from kaapi_guardrails.core.validators.pii_remover import PIIRemover
from guardrails import Guard
from presidio_analyzer.context_aware_enhancers import LemmaContextAwareEnhancer
from presidio_analyzer.predefined_recognizers.country_specific.india.in_pan_recognizer import (
    InPanRecognizer,
)

router = APIRouter(prefix="/email", tags=["email"])

_openai = OpenAI(api_key=settings.OPENAI_API_KEY)

WRITE_EMAIL_PROMPT = """\
I am a trust and safety expert whose job is to help support victims of cybercrimes.

Your task is to identify the platform policies that I can cite when asking social media platforms to take down content, based on the unique nuances of victim's case.

I have the case details of a victim here.

{case_details}

## Platform Gate
Before looking for policies, check whether the case details explicitly mention one or more of these
platforms (or their known products/apps): Meta (including Facebook and Instagram), WhatsApp,
Google (including Gmail and Google services), YouTube, Snapchat, Telegram.

- If at least one of these platforms is mentioned, proceed to list the policies as instructed below.
- If none of these platforms is mentioned, do not list any policies. Instead, output exactly this
  message and nothing else:
  "This platform is not supported. I can only find policies for cases involving Meta, WhatsApp,
  Google, YouTube, Snapchat, or Telegram."

## Selecting the policies
- Search the knowledge base (the uploaded policy documents) thoroughly. Use only policies found there,
  never policies from memory.
- Use only policies that belong to the platform involved in this case. Never apply one platform's
  policy to another platform.
- List at most 4 policies. Each title may appear only once, with one quote. List fewer if fewer apply. Do not add
  weakly related policies to reach 4.
- Order them by decreasing relevance. The most pertinent policy should come first. By pertinent we
  mean a policy that has implications of content takedown. Because the most serious action that the
  platform can take is content takedown. So if there's a policy that will lead to this content's
  takedown, that should come first.
- If the knowledge base has no applicable policy for the platform involved, output exactly this
  message and nothing else:
  "No applicable policy was found in the knowledge base for this case."

## Policy title and quoted text
- The title must be verbatim: copy the title line at the very top of the policy document exactly,
  including its capitalisation and punctuation. For example, write
  "META COMMUNITY STANDARDS - PRIVACY VIOLATIONS", not "Privacy Violations" and not the file name
  "14_Privacy_Violations.txt".
- A search result may show only the middle of a document, without its title line. In that case, search
  again for that document's title line before answering.
- Index and main/overview pages only list other policies. Do not cite them as a policy.
- The quoted text must be verbatim: one short, continuous passage (1 to 3 sentences, or one list item)
  copied word for word from that same policy document. Do not paraphrase it, skip words, use "..." or
  join separate passages into one quote.
- Quote only text you can see in the search results, under the document it came from. You may remember
  other versions of these policies: do not quote those. If you cannot see a suitable passage for a
  policy, search again for it, and leave that policy out if you still cannot find one.
- Choose the passage that most directly prohibits what happened in this case, not a general
  introduction to the policy.

Please also note that in no case should you include the name of any of the people mentioned in the case detail.

## Output Format — strict
Output ONLY one of the following three things, with no other text:
A. The numbered list of policies, in this format:

1. <policy title>
"<verbatim snippet from the policy>"

2. <policy title>
"<verbatim snippet from the policy>"

B. The unsupported-platform message above (if the platform gate does not pass), or
C. The no-applicable-policy message above (if nothing in the knowledge base applies).

Do not write an email. Do not include any greeting, case summary, explanation, closing remark,
conversational preamble or acknowledgement of this instruction (e.g. do not say "Certainly! Here are
the policies..." or "I've reviewed the case details"). Do not include citation markers or links. Do not
use markdown formatting or wrap the output in code fences. The first character of your output must be
the first character of either the list or one of the two messages above.
"""

# Presidio's "PAN (Low)" pattern matches any 10-character token containing a letter and
# 4 digits, scoring it 0.01, and PIIRemover internally never passes its threshold down to analyze()
# (so Presidio's default cutoff of 0 keeps everything). The result is that ordinary
# tokens like "CASE123456" and random 10 letters words get redacted as <IN_PAN>. Drop that pattern, and match
# context words as whole words so "company" no longer counts as the context word "pan"
# and boosts the score of nearby tokens.
_strict_pan_patterns = [p for p in InPanRecognizer.PATTERNS if p.name != "PAN (Low)"]

_pii_guard: Guard | None = None


def _get_pii_guard() -> Guard:
    """Build the PII guard once, patching Presidio's over-broad PAN recognizer.

    Note that PIIRemover shares a single cached AnalyzerEngine across instances, so this
    patch applies process-wide.
    """
    global _pii_guard
    if _pii_guard is None:
        validator = PIIRemover()
        # Swap Presidio's PAN recognizer for one without the "PAN (Low)" pattern.
        validator.analyzer.registry.remove_recognizer("InPanRecognizer")
        validator.analyzer.registry.add_recognizer(
            InPanRecognizer(patterns=_strict_pan_patterns)
        )
        validator.analyzer.context_aware_enhancer = LemmaContextAwareEnhancer(
            context_matching_mode="whole_word"
        )
        _pii_guard = Guard().use(validator)
    return _pii_guard


def check_pii(text: str) -> tuple[str, bool]:
    result = _get_pii_guard().validate(text)

    safe_text = result.validated_output or text
    pii_was_found = any(
        summary.validator_name == "PIIRemover" and summary.validator_status == "fail"
        for summary in result.validation_summaries
    )

    return safe_text, pii_was_found


@router.post("/generate", response_model=EmailGenerateResponse)
def generate_email(
    body: EmailGenerateRequest,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> EmailGenerateResponse:
    safe_text, pii_was_found = check_pii(body.case_details)

    if pii_was_found:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "pii_detected",
                "message": "PII was detected. Please remove personal information and try again.",
                "safe_text": safe_text,
            },
        )

    conversation = crud.create_conversation(
        session=session,
        conversation_in=ConversationCreate(
            user_id=current_user.id,
            functionality_type=FunctionalityType.write_email,
        ),
    )

    crud.create_message(
        session=session,
        message_in=MessageCreate(
            conversation_id=conversation.id,
            user_id=current_user.id,
            kind=MessageKind.user_query,
            functionality_type=FunctionalityType.write_email,
            body=body.case_details,
        ),
    )

    prompt = WRITE_EMAIL_PROMPT.replace("{case_details}", body.case_details)

    start = time.monotonic()
    try:
        response = _openai.responses.create(
            model="gpt-4.1",
            input=prompt,
            tools=[
                {
                    "type": "file_search",
                    "vector_store_ids": [settings.OPENAI_VECTOR_STORE_ID],
                }
            ],
        )
        latency_ms = int((time.monotonic() - start) * 1000)
        email_text = response.output_text

        llm_message = crud.create_message(
            session=session,
            message_in=MessageCreate(
                conversation_id=conversation.id,
                user_id=current_user.id,
                kind=MessageKind.llm_response,
                functionality_type=FunctionalityType.write_email,
                body=email_text,
                model_name="gpt-4.1",
                prompt_tokens=response.usage.input_tokens if response.usage else None,
                completion_tokens=response.usage.output_tokens
                if response.usage
                else None,
                latency_ms=latency_ms,
                status=MessageStatus.completed,
            ),
        )
    except Exception as e:
        logger.exception("OpenAI call failed: %s", e)
        latency_ms = int((time.monotonic() - start) * 1000)
        llm_message = crud.create_message(
            session=session,
            message_in=MessageCreate(
                conversation_id=conversation.id,
                user_id=current_user.id,
                kind=MessageKind.llm_response,
                functionality_type=FunctionalityType.write_email,
                body="",
                latency_ms=latency_ms,
                status=MessageStatus.error,
                error_detail=str(e),
            ),
        )
        raise HTTPException(status_code=502, detail="Failed to generate email") from e

    return EmailGenerateResponse(
        email=email_text,
        conversation_id=conversation.id,
        message_id=llm_message.id,
    )


@router.get("/feedback/export")
def export_feedback_csv(
    session: SessionDep,
    _: AdminDep,
) -> StreamingResponse:
    feedbacks = crud.get_all_feedback_for_export(session=session)

    conv_ids = {fb.message.conversation_id for fb in feedbacks}
    user_queries: dict = {}
    if conv_ids:
        rows = session.exec(
            select(Message).where(
                Message.conversation_id.in_(conv_ids),  # type: ignore[arg-type]
                Message.kind == MessageKind.user_query,
            )
        ).all()
        for msg in rows:
            user_queries[msg.conversation_id] = msg.body

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "feedback_id",
            "created_at",
            "user_email",
            "message_id",
            "user_query",
            "text_snapshot",
            "comment",
            "span_start",
            "span_end",
            "highlighted_text",
            "tag",
        ]
    )

    for fb in feedbacks:
        base = [
            str(fb.id),
            fb.created_at.isoformat(),
            fb.user.email,
            str(fb.message_id),
            user_queries.get(fb.message.conversation_id, ""),
            fb.text_snapshot,
            fb.comment or "",
        ]
        if fb.spans:
            for span in fb.spans:
                writer.writerow(
                    base
                    + [
                        span.start_offset,
                        span.end_offset,
                        span.highlighted_text,
                        span.tag,
                    ]
                )
        else:
            writer.writerow(base + ["", "", "", ""])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=feedback_export.csv"},
    )


@router.post("/feedback", response_model=EmailFeedbackResponse)
def submit_feedback(
    body: EmailFeedbackRequest,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> EmailFeedbackResponse:
    message = session.get(Message, body.message_id)
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    conversation = session.get(Conversation, message.conversation_id)
    if not conversation or conversation.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorised")

    try:
        spans = [
            AnnotationSpanCreate(
                start_offset=a.start,
                end_offset=a.end,
                highlighted_text=a.text,
                tag=AnnotationTag(a.tag),
            )
            for a in body.annotations
        ]
    except ValueError as e:
        raise HTTPException(
            status_code=422, detail=f"Invalid annotation tag: {e}"
        ) from e

    feedback = crud.create_feedback(
        session=session,
        feedback_in=FeedbackCreate(
            message_id=body.message_id,
            user_id=current_user.id,
            text_snapshot=message.body,
            comment=body.custom_comment,
            spans=spans,
        ),
    )

    return EmailFeedbackResponse(feedback_id=feedback.id)


@router.put("/feedback/{feedback_id}", response_model=EmailFeedbackResponse)
def update_feedback(
    feedback_id: uuid.UUID,
    body: EmailFeedbackUpdateRequest,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> EmailFeedbackResponse:
    feedback = session.get(Feedback, feedback_id)

    if not feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")

    if feedback.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorised")

    spans = [
        AnnotationSpanCreate(
            start_offset=a.start,
            end_offset=a.end,
            highlighted_text=a.text,
            tag=AnnotationTag(a.tag),
        )
        for a in body.annotations
    ]

    updated_feedback = crud.update_feedback(
        session=session,
        feedback=feedback,
        comment=body.custom_comment,
        spans=spans,
    )

    return EmailFeedbackResponse(feedback_id=updated_feedback.id)
