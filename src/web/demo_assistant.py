"""Deterministic assistant for the synthetic demo; makes no LLM/API calls."""

from datetime import date

from src.web import queries


SUGGESTIONS = (
    "Show my top tracks by listening hours.",
    "Show monthly listening trends.",
    "Compare listening by device.",
    "What is the overall skip rate?",
)


def respond(question, context=None):
    text = question.casefold()
    if any(word in text for word in ("skip", "skipped")):
        intent = "summary"
    elif any(word in text for word in ("month", "monthly", "trend")):
        intent = "monthly"
    elif any(word in text for word in ("device", "iphone", "mac", "tablet", "console")):
        intent = "devices"
    elif any(word in text for word in ("track", "song", "played", "top")):
        intent = "tracks"
    elif context and any(word in text for word in ("same", "that", "what about", "and ")):
        intent = context.get("intent", "summary")
    else:
        return (
            "This offline demo supports top tracks, monthly listening, device usage, "
            "and skip-rate summaries over fictional data. Try one of the suggested questions.",
            context,
        )

    mode, summary = queries.summary()
    if intent == "summary":
        reply = (
            f"Synthetic demo data: {summary['listening_events']:,} events across "
            f"{summary['unique_tracks']:,} fictional tracks, {summary['listening_hours']} listening hours, "
            f"and a {summary['skip_rate_percent']}% count-weighted skip rate. "
            f"Date coverage is {summary['dated_events']:,}/{summary['listening_events']:,} events."
        )
    elif intent == "monthly":
        rows = queries.monthly()
        reply = "Synthetic monthly listening (latest 6 months):\n" + "\n".join(
            f"{row['listening_month']}: {row['listening_events']:,} events, {row['listening_minutes']} minutes"
            for row in rows[-6:]
        )
    elif intent == "devices":
        rows = queries.devices()
        reply = "Synthetic listening by device:\n" + "\n".join(
            f"{row['device_type']}: {row['listening_events']:,} events, {row['listening_hours']} hours"
            for row in rows
        )
    else:
        order = "events" if "most played" in text or "event count" in text else "hours"
        rows = queries.tracks(order=order, limit=5)
        reply = "Synthetic top tracks:\n" + "\n".join(
            f"{index}. {row['song_name']} — {row['album_name']}: {row['listening_events']:,} events, {row['listening_hours']} hours"
            for index, row in enumerate(rows, 1)
        )
    reply += "\n\nThis is deterministic demo logic over fictional data; no LLM request was made."
    return reply, {"intent": intent, "generated_at": date.today().isoformat()}
