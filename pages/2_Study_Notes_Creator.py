import streamlit as st
import google.generativeai as genai
import fitz

try:
    from config import API_KEY
    genai.configure(api_key=API_KEY)
except ImportError:
    st.error("🚨 config.py file not found!")
    st.stop()

def load_css(file_name):
    with open(file_name) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.set_page_config(page_title="Study Notes Creator", page_icon="📝", layout="wide")
load_css("style.css")
st.header("Study Notes Creator")

@st.cache_data
def extract_text_from_pdf(pdf_file_contents):
    pdf_doc = fitz.open(stream=pdf_file_contents, filetype="pdf")
    return "".join(page.get_text() for page in pdf_doc)

def generate_summary(text):
    model = genai.GenerativeModel('gemini-2.5-flash')
    prompt = f"Summarize the key concepts, definitions, and facts from this text into well-structured markdown notes:\n\n{text}"
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"An error occurred: {e}"

st.sidebar.header("Configuration")
uploaded_file = st.sidebar.file_uploader("Upload PDF", type=["pdf"])

if uploaded_file:
    with st.container():
        if st.button("Create Study Notes", use_container_width=True, type="primary"):
            with st.spinner("Condensing your document..."):
                full_text = extract_text_from_pdf(uploaded_file.read())
                if full_text:
                    summary = generate_summary(full_text)
                    st.session_state.summary = summary
                else:
                    st.error("Could not extract text from PDF.")

if 'summary' in st.session_state and st.session_state.summary:
    with st.container():
        st.subheader("Your Condensed Study Notes")
        st.markdown(st.session_state.summary)
else:
    st.info("Upload your document in the sidebar to generate study notes.")