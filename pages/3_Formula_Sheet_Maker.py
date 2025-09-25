import streamlit as st
import google.generativeai as genai
import fitz
from fpdf import FPDF

try:
    from config import API_KEY
    genai.configure(api_key=API_KEY)
except ImportError:
    st.error("🚨 config.py file not found!")
    st.stop()

def load_css(file_name):
    with open(file_name) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.set_page_config(page_title="Formula Sheet Maker", page_icon="➗", layout="wide")
load_css("style.css")
st.header("Formula Sheet Maker")

@st.cache_data
def extract_text_from_pdf(pdf_file_contents):
    pdf_doc = fitz.open(stream=pdf_file_contents, filetype="pdf")
    return "".join(page.get_text() for page in pdf_doc)

def extract_formulas(text):
    model = genai.GenerativeModel('gemini-2.5-flash')
    prompt = f"Extract all mathematical/scientific formulas from this text. List each formula on a new line without explanation:\n\n{text}"
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"An error occurred: {e}"

def create_pdf(formulas_text, filename):
    pdf = FPDF()
    pdf.add_page(); pdf.set_font("Arial", 'B', 16); pdf.cell(0, 10, f"Formula Sheet: {filename}", 0, 1, 'C'); pdf.ln(10)
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 10, formulas_text.encode('latin-1', 'replace').decode('latin-1'))
    return bytes(pdf.output(dest='S'))

st.sidebar.header("Configuration")
uploaded_file = st.sidebar.file_uploader("Upload PDF", type=["pdf"])

if uploaded_file:
    with st.container():
        if st.button("Extract Formulas", use_container_width=True, type="primary"):
            with st.spinner("Scanning for formulas..."):
                full_text = extract_text_from_pdf(uploaded_file.read())
                if full_text:
                    st.session_state.formulas = extract_formulas(full_text)
                else:
                    st.error("Could not extract text from PDF.")

if 'formulas' in st.session_state and st.session_state.formulas:
    with st.container():
        st.subheader("Extracted Formulas")
        st.text_area("Formulas Found:", st.session_state.formulas, height=300)
        pdf_data = create_pdf(st.session_state.formulas, uploaded_file.name)
        st.download_button(
            label="Download Formula Sheet (PDF)",
            data=pdf_data,
            file_name=f"{uploaded_file.name.replace('.pdf', '')}_formulas.pdf",
            mime="application/pdf",
            use_container_width=True
        )
else:
    st.info("Upload your document in the sidebar to extract formulas.")