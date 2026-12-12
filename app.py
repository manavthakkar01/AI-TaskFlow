
import streamlit as st
import pandas as pd
import os
from dotenv import load_dotenv

# ==========================================
# 1. IMPORTS
# ==========================================

from auth import (
    create_users_table,
    register_user,
    login_user,
    get_registered_users_count
)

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
# 2. CONFIGURATION
# ==========================================

load_dotenv()

st.set_page_config(
    page_title="AI TaskFlow",
    page_icon="🤖",
    layout="wide"
)

# Create users table
create_users_table()

# Initialize session
if "user" not in st.session_state:
    st.session_state.user = None

# Gemini API key
try:
    secret_key = st.secrets.get("GEMINI_API_KEY", "")
except Exception:
    secret_key = ""

if secret_key:
    os.environ["GEMINI_API_KEY"] = secret_key

api_ready = bool(
    os.getenv("GEMINI_API_KEY", "").strip()
)


# ==========================================
# 3. LOGIN AND REGISTRATION
# ==========================================

if st.session_state.user is None:

    st.title("🤖 AI TaskFlow")

    st.caption(
        "Smart Support Ticket Assistant | "
        "AI-powered support management"
    )

    st.divider()

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:

        st.subheader("Welcome to AI TaskFlow")

        login_tab, register_tab = st.tabs([
            "Login",
            "Register"
        ])

        # ----------------------------------
        # LOGIN
        # ----------------------------------

        with login_tab:

            st.markdown("### Login to your account")

            login_email = st.text_input(
                "Email address",
                key="login_email"
            )

            login_password = st.text_input(
                "Password",
                type="password",
                key="login_password"
            )

            if st.button(
                "Login",
                type="primary",
                use_container_width=True
            ):

                if not login_email.strip() or not login_password:

                    st.warning(
                        "Please enter email and password."
                    )

                else:

                    # IMPORTANT:
                    # Your auth.py returns 3 values.
                    success, user_data, message = login_user(
                        login_email,
                        login_password
                    )

                    if success:

                        st.session_state.user = user_data

                        st.success(message)

                        st.rerun()

                    else:

                        st.error(message)

        # ----------------------------------
        # REGISTRATION
        # ----------------------------------

        with register_tab:

            st.markdown("### Create a new account")

            reg_name = st.text_input(
                "Full name",
                key="reg_name"
            )

            reg_email = st.text_input(
                "Email address",
                key="reg_email"
            )

            reg_password = st.text_input(
                "Create password",
                type="password",
                key="reg_password"
            )

            confirm_password = st.text_input(
                "Confirm password",
                type="password",
                key="confirm_password"
            )

            if st.button(
                "Register",
                type="primary",
                use_container_width=True
            ):

                if (
                    not reg_name.strip()
                    or not reg_email.strip()
                    or not reg_password
                    or not confirm_password
                ):

                    st.warning(
                        "Please complete all fields."
                    )

                elif reg_password != confirm_password:

                    st.error(
                        "Passwords do not match."
                    )

                else:

                    success, message = register_user(
                        reg_name,
                        reg_email,
                        reg_password
                    )

                    if success:

                        st.success(message)

                        st.info(
                            "Please open the Login tab to access your account."
                        )

                    else:

                        st.error(message)

    # Stop application until login
    st.stop()


# ==========================================
# 4. POSTHOG ANALYTICS
# ==========================================

track_app_opened()


# ==========================================
# 5. APPLICATION HEADER
# ==========================================

st.title("🤖 AI TaskFlow")

st.caption(
    "Smart Support Ticket Assistant | "
    "AI-powered triage, prioritization and reply drafting"
)


# ==========================================
# 6. SIDEBAR
# ==========================================

with st.sidebar:

    st.header("Account")

    st.success(
        f"Welcome, {st.session_state.user['name']}!"
    )

    st.caption(
        st.session_state.user["email"]
    )

    if st.button(
        "Logout",
        use_container_width=True
    ):

        st.session_state.user = None

        st.rerun()

    st.divider()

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

    # Registered users count
    st.metric(
        "Total Registered Users",
        get_registered_users_count()
    )

    st.caption(
        "Powered by Gemini AI and PostHog Analytics"
    )


# ==========================================
# 7. APPLICATION TABS
# ==========================================

tab1, tab2, tab3 = st.tabs([
    "Analyze ticket",
    "Bulk CSV",
    "Ticket history"
])


# ==========================================
# 8. SINGLE TICKET ANALYSIS
# ==========================================

with tab1:

    st.subheader("Create and analyze a support ticket")

    customer = st.text_input(
        "Customer name",
        value=st.session_state.user["name"],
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

    if st.button(
        "Analyze ticket",
        type="primary"
    ):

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

                    # Track successful ticket analysis
                    track_ticket_analyzed(result)

                st.success(
                    f"Analysis complete. Ticket #{ticket_id} saved."
                )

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
# 9. BULK CSV ANALYSIS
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

            required_columns = {
                "subject",
                "message"
            }

            if not required_columns.issubset(df.columns):

                st.error(
                    "CSV must contain subject and message columns."
                )

            elif df.empty:

                st.warning(
                    "The uploaded CSV is empty."
                )

            elif df[["subject", "message"]].isna().any().any():

                st.error(
                    "Please remove rows with empty subject or message."
                )

            elif (
                df["subject"].astype(str).str.strip().eq("").any()
                or df["message"].astype(str).str.strip().eq("").any()
            ):

                st.error(
                    "Subject and message cannot be empty."
                )

            elif st.button(
                "Analyze uploaded tickets",
                type="primary"
            ):

                with st.spinner("Processing tickets..."):

                    output = analyze_csv(df)

                # Track bulk analysis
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
# 10. TICKET HISTORY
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

            st.info(
                "No tickets saved yet."
            )

    except Exception as error:

        st.error(
            f"Could not load ticket history: {error}"
        )


# ==========================================
# 11. FOOTER
# ==========================================

st.divider()

st.caption(
    "AI TaskFlow | Smart Support Ticket Assistant | "
    "Built with Python, Streamlit, Gemini API and PostHog"
)
