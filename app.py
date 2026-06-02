import streamlit as st
import sqlite3
import hashlib
from huggingface_hub import InferenceClient

# --- PAGE CONFIG ---
st.set_page_config(page_title="AI Chatbot System", page_icon="🤖", layout="centered")

# --- DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (username TEXT PRIMARY KEY, password TEXT)''')
    conn.commit()
    conn.close()

def make_hashes(password):
    return hashlib.sha256(str.encode(password)).hexdigest()

def login_user(username, password):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT password FROM users WHERE username = ?', (username,))
    data = c.fetchone()
    conn.close()
    if data:
        return make_hashes(password) == data[0]
    return False

def add_user(username, password):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    try:
        c.execute('INSERT INTO users(username, password) VALUES (?,?)', (username, make_hashes(password)))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

init_db()

# --- SESSION STATE ---
if "auth_status" not in st.session_state:
    st.session_state.auth_status = False
if "username" not in st.session_state:
    st.session_state.username = ""

# --- LOGIN & SIGN UP INTERFACE ---
if not st.session_state.auth_status:
    st.title("🔐 Multi-User AI Chatbot System")
    tab1, tab2 = st.tabs(["🔑 Sign In", "📝 Sign Up"])
    
    with tab1:
        with st.form("login_form"):
            u = st.text_input("Username").strip()
            p = st.text_input("Password", type="password")
            if st.form_submit_button("Sign In"):
                if u and p and login_user(u, p):
                    st.session_state.auth_status = True
                    st.session_state.username = u
                    st.session_state.messages = [{"role": "assistant", "content": f"Welcome {u}! I am Llama-3. How can I help you today?"}]
                    st.rerun()
                else:
                    st.error("Invalid Username or Password! ❌")

    with tab2:
        with st.form("signup_form"):
            nu = st.text_input("Choose Username").strip()
            np = st.text_input("Create Password", type="password")
            if st.form_submit_button("Create Account"):
                if nu and np and add_user(nu, np):
                    st.success("Account created successfully! Please Sign In. 🚀")
                else:
                    st.error("Username taken or invalid! ⚠️")

# --- MAIN CHAT ENGINE ---
else:
    # সাইডবারে লগআউট অপশন
    st.sidebar.title(f"Logged in as: {st.session_state.username} 👤")
    if st.sidebar.button("Log Out 🚪"):
        st.session_state.auth_status = False
        st.session_state.username = ""
        st.session_state.messages = []
        st.rerun()

    st.title("🤖 Your Personal AI Companion")
    st.write(f"Hello **{st.session_state.username}**! Ask me anything.")
    st.write("---")

    # --- HUGGING FACE API INITIALIZATION ---
    # ⚠️ ইমেইল ভেরিফাই করার পর যে টোকেনটা পাবে, সেটা নিচের কোটেশনের ভেতর বসাবে
    HF_TOKEN = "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"
    
    try:
        client = InferenceClient("meta-llama/Meta-Llama-3-8B-Instruct", token=HF_TOKEN)
    except Exception as e:
        st.error(f"Initialization Error: {e}")

    # চ্যাট ইতিহাস দেখানো
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])

    # ইউজার মেসেজ ইনপুট
    if user_prompt := st.chat_input("Type something..."):
        st.session_state.messages.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.write(user_prompt)

        # এআই রেসপন্স জেনারেট করা
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    response = client.chat_completion(
                        messages=[{"role": m["role"], "content": m["content"]} for m in st.session_state.messages],
                        max_tokens=500,
                        stream=False
                    )
                    
                    ai_out = response.choices[0].message.content
                    st.write(ai_out)
                    st.session_state.messages.append({"role": "assistant", "content": ai_out})
                    
                except Exception as err:
                    st.error(f"Chatbot Error: {err}")