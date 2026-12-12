import streamlit as st
import pandas as pd
import os
from dotenv import load_dotenv
from taskflow import analyze_ticket, save_ticket, get_tickets, analyze_csv

load_dotenv()
st.set_page_config(page_title="AI TaskFlow", page_icon="🤖", layout="wide")
st.title("🤖 AI TaskFlow")
st.caption("Smart Support Ticket Assistant | AI-powered triage, prioritization and reply drafting")

with st.sidebar:
    st.header("Settings")
    st.write("AI mode:", "Gemini API connected" if os.getenv("GEMINI_API_KEY") else "Demo mode (no API key)")
    st.info("The app works without an API key using a local fallback. Add a Gemini key for LLM analysis.")

tab1, tab2, tab3 = st.tabs(["Analyze ticket", "Bulk CSV", "Ticket history"])
with tab1:
    st.subheader("Create and analyze a support ticket")
    customer = st.text_input("Customer name", placeholder="e.g. Alex")
    subject = st.text_input("Subject", placeholder="e.g. Unable to log in")
    message = st.text_area("Customer message", height=150, placeholder="Describe the customer's issue...")
    if st.button("Analyze ticket", type="primary"):
        if not subject.strip() or not message.strip():
            st.warning("Please enter both a subject and a message.")
        else:
            with st.spinner("Analyzing ticket..."):
                result = analyze_ticket(subject, message)
                ticket_id = save_ticket(customer.strip() or "Guest", subject, message, result)
            st.success(f"Analysis complete. Ticket #{ticket_id} saved.")
            c1, c2, c3 = st.columns(3)
            c1.metric("Category", result["category"])
            c2.metric("Priority", result["priority"])
            c3.metric("Sentiment", result["sentiment"])
            st.markdown("**Issue summary**")
            st.write(result["summary"])
            st.markdown("**Suggested reply**")
            st.info(result["reply"])
            st.caption("AI output should be reviewed by a human before sending.")

with tab2:
    st.subheader("Process multiple tickets")
    st.write("Upload a CSV containing `subject` and `message` columns.")
    sample = pd.DataFrame([{"subject":"Payment failed","message":"My payment was deducted but my order is not confirmed."}])
    st.download_button("Download sample CSV", sample.to_csv(index=False), "sample_tickets.csv", "text/csv")
    upload = st.file_uploader("Upload ticket CSV", type=["csv"])
    if upload:
        try:
            df = pd.read_csv(upload)
            if not {"subject", "message"}.issubset(df.columns):
                st.error("CSV must contain subject and message columns.")
            elif st.button("Analyze uploaded tickets"):
                with st.spinner("Processing tickets..."):
                    output = analyze_csv(df)
                st.dataframe(output, use_container_width=True)
                st.download_button("Download analysis", output.to_csv(index=False), "ticket_analysis.csv", "text/csv")
        except Exception as e:
            st.error(f"Could not read CSV: {e}")

with tab3:
    st.subheader("Saved ticket history")
    history = get_tickets()
    if history:
        cols = ["ID","Customer","Subject","Message","Category","Priority","Sentiment","Summary","Reply","Created"]
        hist_df = pd.DataFrame(history, columns=cols)
        st.dataframe(hist_df[["ID","Customer","Subject","Category","Priority","Sentiment","Created"]], use_container_width=True)
        selected = st.selectbox("View ticket", hist_df["ID"].tolist())
        row = hist_df[hist_df["ID"] == selected].iloc[0]
        st.markdown(f"**Customer message:** {row['Message']}")
        st.markdown(f"**Summary:** {row['Summary']}")
        st.info(row["Reply"])
    else:
        st.write("No tickets saved yet.")
