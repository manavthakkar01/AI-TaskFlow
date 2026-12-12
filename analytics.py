
import streamlit as st
import uuid
from posthog import Posthog


@st.cache_resource
def get_analytics_client():
    """Create one reusable PostHog client."""

    try:
        token = st.secrets["POSTHOG_API_KEY"]
        host = st.secrets.get(
            "POSTHOG_HOST",
            "https://us.i.posthog.com"
        )

        if not token:
            return None

        return Posthog(
            project_api_key=token,
            host=host
        )

    except Exception:
        return None


def get_visitor_id():
    """
    Generate an anonymous ID for the current Streamlit session.

    This is a session identifier, not a verified person or
    persistent cross-device visitor identifier.
    """

    if "analytics_visitor_id" not in st.session_state:
        st.session_state.analytics_visitor_id = str(uuid.uuid4())

    return st.session_state.analytics_visitor_id


def track_event(event_name, properties=None):
    """Send an analytics event to PostHog."""

    client = get_analytics_client()

    if client is None:
        return False

    try:
        client.capture(
            distinct_id=get_visitor_id(),
            event=event_name,
            properties=properties or {}
        )

        client.flush()
        return True

    except Exception as error:
        print(f"PostHog tracking error: {error}")
        return False


def track_app_opened():
    """Track one app-open event per Streamlit session."""

    if "app_open_tracked" not in st.session_state:
        success = track_event("app_opened")

        if success:
            st.session_state.app_open_tracked = True


def track_ticket_analyzed(result):
    """Track successful ticket analysis."""

    return track_event(
        "ticket_analyzed",
        {
            "category": result.get("category"),
            "priority": result.get("priority"),
            "sentiment": result.get("sentiment")
        }
    )


def track_bulk_analysis(ticket_count):
    """Track successful bulk CSV analysis."""

    return track_event(
        "bulk_csv_analyzed",
        {
            "ticket_count": int(ticket_count)
        }
    )
