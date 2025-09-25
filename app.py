import streamlit as st

def load_css(file_name):
    with open(file_name) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.set_page_config(
    page_title="AI Study Suite",
    page_icon="📚", # Favicon
    layout="wide"
)

load_css("style.css")

st.title("Welcome to the AI Study Suite")
st.markdown("""
This suite of tools is designed to supercharge your learning. Powered by Google's Gemini AI, 
it helps you transform your study materials into interactive learning experiences.
""")

col1, col2, col3 = st.columns(3)
with col1:
    with st.container():
        st.subheader("Quiz Generator")
        st.write("Upload your notes to generate interactive quizzes with various question types, get instant feedback, and find your weak spots.")
with col2:
    with st.container():
        st.subheader("Study Notes Creator")
        st.write("Condense long PDFs into concise summaries highlighting key concepts, definitions, and important facts for quick revision.")
with col3:
    with st.container():
        st.subheader("Formula Sheet Maker")
        st.write("Automatically extract important formulas from your notes and compile them into a clean, downloadable PDF cheat sheet.")

st.sidebar.success("Select a tool above to begin.")