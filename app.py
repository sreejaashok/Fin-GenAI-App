import streamlit as st
import sqlite3
import pandas as pd
import os
from langchain_openai import AzureChatOpenAI
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent
from config import AZURE_CONFIG
from scripts.db_manager import initialize_system

# --- 1. APP CONFIGURATION ---
st.set_page_config(page_title="Financial AI Agent", layout="wide")
print("Application")
# Auto-initialize database and folders on first run
if 'db_ready' not in st.session_state:
    initialize_system()
    st.session_state['db_ready'] = True

# --- 2. SIDEBAR (USER LOGIN) ---
with st.sidebar:
    st.title("🔐 Access Portal")
    current_user = st.selectbox(
        "Select User Profile:", 
        ["Sreeja", "Alice", "Bob", "Deepak"],
        help="Switching users will filter the database and AI context."
    )
    
    st.divider()
    st.info(f"Logged in as: **{current_user}**")
    
    if st.button("Emergency DB Reset", help="Deletes and recreates the database if schema errors occur."):
        if os.path.exists('database/finance.db'):
            os.remove('database/finance.db')
        st.rerun()

# --- 3. MAIN INTERFACE (SPLIT SCREEN) ---
st.title("💰 Personal Finance AI")
st.markdown(f"Welcome back, **{current_user}**. Here is your financial overview.")

col_left, col_right = st.columns([1, 1], gap="large")

# --- LEFT COLUMN: DATA TABLE ---
with col_left:
    st.subheader("📊 Your Transactions")
    try:
        conn = sqlite3.connect('database/finance.db')
        # Only fetch data for the logged-in user
        query_str = "SELECT date, description, category, amount, type FROM transactions WHERE user_name = ?"
        df = pd.read_sql_query(query_str, conn, params=(current_user,))
        
        if not df.empty:
            st.dataframe(df, use_container_width=True, height=500)
            
            # Quick Analytics
            total_spent = df[df['type'] == 'Expense']['amount'].sum()
            total_income = df[df['type'] == 'Income']['amount'].sum()
            
            m1, m2 = st.columns(2)
            m1.metric("Total Expenses", f"${total_spent:,.2f}")
            m2.metric("Total Income", f"${total_income:,.2f}")
        else:
            st.warning("No transactions found for this user.")
        conn.close()
    except Exception as e:
        st.error(f"Table Error: {e}")

# --- RIGHT COLUMN: CHAT INTERFACE ---
with col_right:
    st.subheader("💬 Ask your Financial Agent")
    
    # Session state for chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Chat Input
    if user_input := st.chat_input("Ex: How much did I spend on Groceries last month?"):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        # Agent Logic
        with st.spinner("Agent is querying the database..."):
            try:
                db = SQLDatabase.from_uri("sqlite:///database/finance.db")
                llm = AzureChatOpenAI(
                    azure_deployment=AZURE_CONFIG["AZURE_DEPLOYMENT_NAME"],
                    api_key=AZURE_CONFIG["AZURE_OPENAI_API_KEY"],
                    azure_endpoint=AZURE_CONFIG["AZURE_OPENAI_ENDPOINT"],
                    api_version=AZURE_CONFIG["AZURE_API_VERSION"],
                    temperature=0
                )
                
                # We use a strict prompt to guide the agent through the 'ReAct' loop
                agent = create_sql_agent(
                    llm, 
                    db=db, 
                    verbose=True, 
                    handle_parsing_errors="Check your output format! Ensure you provide a 'Final Answer:' prefix.",
                    agent_type="openai-tools"
                )
                
                # Context injection: Forces the LLM to filter by user_name
                secure_prompt = (
                    f"Context: You are a secure financial assistant for {current_user}. "
                    f"STRICT RULE: You must ONLY query data where user_name = '{current_user}'. "
                    f"User Query: {user_input}"
                )
                
                response = agent.invoke({"input": secure_prompt})
                ai_answer = response["output"]
                
                # Display and Save
                with st.chat_message("assistant"):
                    st.markdown(ai_answer)
                st.session_state.messages.append({"role": "assistant", "content": ai_answer})

            except Exception as e:
                # RECOVERY LOGIC: If the agent finds the answer but fails to format it,
                # we extract the text from the error message.
                error_msg = str(e)
                if "Could not parse LLM output: " in error_msg:
                    clean_answer = error_msg.split("Could not parse LLM output: ")[-1]
                    with st.chat_message("assistant"):
                        st.markdown(clean_answer)
                    st.session_state.messages.append({"role": "assistant", "content": clean_answer})
                else:
                    st.error(f"Agent Error: {e}")