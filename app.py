
import streamlit as st
import pandas as pd
import os
from dotenv import load_dotenv

from analytics import (
    track_app_opened,
    track_ticket_analyzed,
    track_bulk_analysis
)

from taskflow import (
    analyze_ticket,
    save_ticket,
    get_tickets,
    analyze_csv
)


# ==========================================
# 1. CONFIGURATION
# ==========================================

load_dotenv()

st.set_page_config(
    page_title="AI TaskFlow",
    page_icon="🤖",
    layout="wide"
)

# Read Gemini key from Streamlit Secrets
try:
    secret_key = st.secrets.get("GEMINI_API_KEY", "")
except Exception:
    secret_key = ""

if secret_key:
    os.environ["GEMINI_API_KEY"] = secret_key

# Check Gemini API availability
api_ready = bool(
    os.getenv("GEMINI_API_KEY", "").strip()
)


# ==========================================
# 2. POSTHOG ANALYTICS
# ==========================================

track_app_opened()


# ==========================================
# 3. APPLICATION HEADER
# ==========================================

st.title("🤖 AI TaskFlow")

st.caption(
    "Smart Support Ticket Assistant | "
    "AI-powered triage, prioritization and reply drafting"
)


# ==========================================
# 4. SIDEBAR SETTINGS
# ==========================================

with st.sidebar:

    st.header("Settings")

    if api_ready:

        st.success(
            "Gemini AI is enabled. "
            "Tickets are analyzed using the Gemini API."
        )

    else:

        st.info(
            "Demo mode is active. "
            "Add a Gemini API key for AI-powered analysis."
        )

    st.divider()

    st.caption("Powered by Gemini AI and PostHog Analytics")


# ==========================================
# 5. APPLICATION TABS
# ==========================================

tab1, tab2, tab3 = st.tabs([
    "Analyze ticket",
    "Bulk CSV",
    "Ticket history"
])


# ==========================================
# 6. SINGLE TICKET ANALYSIS
# ==========================================

with tab1:

    st.subheader("Create and analyze a support ticket")

    customer = st.text_input(
        "Customer name",
        placeholder="e.g. Alex"
    )

    subject = st.text_input(
        "Subject",
        placeholder="e.g. Unable to log in"
    )

    message = st.text_area(
        "Customer message",
        height=150,
        placeholder="Describe the customer's issue..."
    )

    if st.button("Analyze ticket", type="primary"):

        if not subject.strip() or not message.strip():

            st.warning(
                "Please enter both a subject and a message."
            )

        else:

            try:

                with st.spinner("Analyzing ticket..."):

                    result = analyze_ticket(
                        subject.strip(),
                        message.strip()
                    )

                    ticket_id = save_ticket(
                        customer.strip() or "Guest",
                        subject.strip(),
                        message.strip(),
                        result
                    )

                    # Track only successfully saved tickets
                    track_ticket_analyzed(result)

                st.success(
                    f"Analysis complete. Ticket #{ticket_id} saved."
                )

                # Display results
                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Category",
                    result["category"]
                )

                c2.metric(
                    "Priority",
                    result["priority"]
                )

                c3.metric(
                    "Sentiment",
                    result["sentiment"]
                )

                st.markdown("### Issue summary")

                st.write(result["summary"])

                st.markdown("### Suggested reply")

                st.info(result["reply"])

                st.caption(
                    "AI output should be reviewed by a human before sending."
                )

            except Exception as error:

                st.error(
                    f"Ticket analysis failed: {error}"
                )


# ==========================================
# 7. BULK CSV ANALYSIS
# ==========================================

with tab2:

    st.subheader("Process multiple tickets")

    st.write(
        "Upload a CSV containing subject and message columns."
    )

    sample = pd.DataFrame([
        {
            "subject": "Payment failed",
            "message": (
                "My payment was deducted but "
                "my order is not confirmed."
            )
        },
        {
            "subject": "Login problem",
            "message": "I cannot reset my password."
        },
        {
            "subject": "Delivery delay",
            "message": "My order has not arrived yet."
        }
    ])

    st.download_button(
        "Download sample CSV",
        sample.to_csv(index=False),
        "sample_tickets.csv",
        "text/csv"
    )

    upload = st.file_uploader(
        "Upload ticket CSV",
        type=["csv"]
    )

    if upload:

        try:

            df = pd.read_csv(upload)

            required_columns = {"subject", "message"}

            if not required_columns.issubset(df.columns):

                st.error(
                    "CSV must contain subject and message columns."
                )

            elif df.empty:

                st.warning("The uploaded CSV is empty.")

            elif df[["subject", "message"]].isna().any().any():

                st.error(
                    "Please remove rows with empty subject or message."
                )

            elif st.button(
                "Analyze uploaded tickets",
                type="primary"
            ):

                with st.spinner("Processing tickets..."):

                    output = analyze_csv(df)

                # Track successful CSV processing
                track_bulk_analysis(len(output))

                st.success(
                    f"CSV analysis completed! "
                    f"{len(output)} tickets processed."
                )

                st.dataframe(
                    output,
                    use_container_width=True
                )

                st.download_button(
                    "Download analysis",
                    output.to_csv(index=False),
                    "ticket_analysis.csv",
                    "text/csv"
                )

        except Exception as error:

            st.error(
                f"Could not process CSV: {error}"
            )


# ==========================================
# 8. TICKET HISTORY
# ==========================================

with tab3:

    st.subheader("Saved ticket history")

    try:

        history = get_tickets()

        if history:

            cols = [
                "ID",
                "Customer",
                "Subject",
                "Message",
                "Category",
                "Priority",
                "Sentiment",
                "Summary",
                "Reply",
                "Created"
            ]

            hist_df = pd.DataFrame(
                history,
                columns=cols
            )

            st.dataframe(
                hist_df[
                    [
                        "ID",
                        "Customer",
                        "Subject",
                        "Category",
                        "Priority",
                        "Sentiment",
                        "Created"
                    ]
                ],
                use_container_width=True
            )

            selected = st.selectbox(
                "View ticket",
                hist_df["ID"].tolist()
            )

            row = hist_df[
                hist_df["ID"] == selected
            ].iloc[0]

            st.markdown(
                f"**Customer message:** {row['Message']}"
            )

            st.markdown(
                f"**Issue summary:** {row['Summary']}"
            )

            st.markdown("**Suggested reply**")

            st.info(row["Reply"])

        else:

            st.info("No tickets saved yet.")

    except Exception as error:

        st.error(
            f"Could not load ticket history: {error}"
        )


# ==========================================
# 9. FOOTER
# ==========================================

st.divider()

st.caption(
    "AI TaskFlow | Smart Support Ticket Assistant | "
    "Built with Python, Streamlit, Gemini API and PostHog"
)
