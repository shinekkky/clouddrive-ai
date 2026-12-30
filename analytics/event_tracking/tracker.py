"""Event schema + validation (implemented).

These event names are the analytics data contract — the backend stores them in
`user_events` and the metrics layer aggregates them. Keep names stable: they are
the join keys for every funnel.
"""

from __future__ import annotations

# Canonical event names (analytics/metrics join on these strings).
SEARCH_PERFORMED = "search_performed"
SEARCH_RESULT_CLICKED = "search_result_clicked"
SEARCH_ZERO_RESULT = "search_zero_result"
SEARCH_FEEDBACK = "search_feedback"

FILE_UPLOADED = "file_uploaded"
FILE_DOWNLOADED = "file_downloaded"
FILE_RENAMED = "file_renamed"
FILE_DELETED = "file_deleted"

ORG_SUGGESTION_SHOWN = "org_suggestion_shown"
ORG_SUGGESTION_ACCEPTED = "org_suggestion_accepted"
ORG_UNDO = "org_undo"

RECOMMENDATION_SHOWN = "recommendation_shown"
RECOMMENDATION_CLICKED = "recommendation_clicked"
RECOMMENDATION_HIDDEN = "recommendation_hidden"

ASSISTANT_QUERY = "assistant_query"
ASSISTANT_HELPFUL = "assistant_helpful"

# Round 3 — organization / assistant / search events
FILE_CLASSIFICATION_GENERATED = "file.classification.generated"
FILE_CLASSIFICATION_ACCEPTED = "file.classification.accepted"
FILE_CLASSIFICATION_REJECTED = "file.classification.rejected"
FILE_TAG_GENERATED = "file.tag.generated"
FILE_DUPLICATE_DETECTED = "file.duplicate.detected"
FILE_SIMILARITY_DETECTED = "file.similarity.detected"
ORG_SUGGESTION_REJECTED = "organization.suggestion.rejected"
ORG_ACTION_EXECUTED = "organization.action.executed"
ORG_ACTION_UNDONE = "organization.action.undone"
ASSISTANT_CONVERSATION_CREATED = "assistant.conversation.created"
ASSISTANT_QUESTION_SUBMITTED = "assistant.question.submitted"
ASSISTANT_ANSWER_GENERATED = "assistant.answer.generated"
ASSISTANT_ANSWER_REFUSED = "assistant.answer.refused"
ASSISTANT_CITATION_CLICKED = "assistant.citation.clicked"
ASSISTANT_SUMMARY_GENERATED = "assistant.summary.generated"
ASSISTANT_COMPARE_GENERATED = "assistant.compare.generated"
SEARCH_RESULT_OPENED = "search.result.opened"

# Round 4 — additional product events (canonical names)
SEARCH_SUBMITTED = "search_submitted"
FILE_OPENED = "file_opened"
FILE_PREVIEWED = "file_previewed"
ORGANIZATION_SUGGESTION_VIEWED = "organization_suggestion_viewed"
ORGANIZATION_OPERATION_UNDONE = "organization_operation_undone"
ASSISTANT_QUESTION_SUBMITTED = "assistant_question_submitted"
ASSISTANT_ANSWER_GENERATED = "assistant_answer_generated"
ASSISTANT_ANSWER_REFUSED = "assistant_answer_refused"
ASSISTANT_CITATION_CLICKED = "assistant_citation_clicked"
FILE_COMPARISON_COMPLETED = "file_comparison_completed"
FILE_SUMMARY_GENERATED = "file_summary_generated"

ALL_EVENT_NAMES = frozenset(
    {
        SEARCH_PERFORMED,
        SEARCH_RESULT_CLICKED,
        SEARCH_ZERO_RESULT,
        SEARCH_FEEDBACK,
        FILE_UPLOADED,
        FILE_DOWNLOADED,
        FILE_RENAMED,
        FILE_DELETED,
        ORG_SUGGESTION_SHOWN,
        ORG_SUGGESTION_ACCEPTED,
        ORG_UNDO,
        RECOMMENDATION_SHOWN,
        RECOMMENDATION_CLICKED,
        RECOMMENDATION_HIDDEN,
        ASSISTANT_QUERY,
        ASSISTANT_HELPFUL,
    }
)


def is_known_event(name: str) -> bool:
    return name in ALL_EVENT_NAMES
