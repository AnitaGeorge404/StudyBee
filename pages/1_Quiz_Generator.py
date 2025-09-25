import streamlit as st
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold
import fitz, docx, json, random, io
from fpdf import FPDF

# --- CONFIGURATION ---
try:
    from config import API_KEY
    genai.configure(api_key=API_KEY)
except ImportError:
    st.error("🚨 config.py file not found! Please create it and add your API_KEY.")
    st.stop()

def load_css(file_name):
    with open(file_name) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.set_page_config(page_title="Quiz Generator", page_icon="⚡", layout="wide")
load_css("style.css")
st.header("Advanced Quiz Generator")

# --- HELPER FUNCTIONS ---
@st.cache_data(show_spinner=False)
def extract_text(uploaded_file):
    # (This function is unchanged)
    if uploaded_file.type == "application/pdf":
        try:
            pdf_document = fitz.open(stream=uploaded_file.read(), filetype="pdf")
            return "".join(page.get_text() for page in pdf_document)
        except Exception: return None
    elif uploaded_file.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        try:
            doc = docx.Document(uploaded_file)
            return "\n".join([para.text for para in doc.paragraphs])
        except Exception: return None
    return None

def generate_quiz_from_text(text, num_questions, quiz_type, difficulty, topic):
    model = genai.GenerativeModel('gemini-2.5-flash')
    topic_instruction = f"The quiz MUST focus exclusively on the topic of '{topic}'." if topic else ""
    prompt = f"""
    Create a quiz with {num_questions} questions of type '{quiz_type}' and difficulty '{difficulty}'.
    {topic_instruction}
    Response must be a valid JSON list of objects with keys: "question", "options", "answer", "explanation", "source_snippet".
    Text: \"\"\"{text}\"\"\"
    """
    
    # --- ✅ CHANGE HERE: Added safety settings to be less restrictive ---
    safety_settings = {
        HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
    }

    try:
        # --- ✅ CHANGE HERE: Call the API with the new safety settings ---
        response = model.generate_content(prompt, safety_settings=safety_settings)
        
        # --- ✅ CHANGE HERE: Check for blocks *before* accessing text ---
        if not response.parts:
            block_reason = response.prompt_feedback.block_reason.name if response.prompt_feedback else "Unknown"
            st.error(f"Quiz Generation Failed: The response was blocked by the safety filter. Reason: **{block_reason}**")
            st.info("This can happen with certain academic texts. Try modifying your document or settings.")
            return None

        cleaned_response = response.text.strip().replace("```json", "").replace("```", "")
        return json.loads(cleaned_response, strict=False)
        
    except Exception as e:
        st.error(f"Quiz Generation Error: {e}")
        st.info("The AI may have failed to generate a valid response. Please try adjusting the topic or difficulty.")
        return None

# --- EXPORT FUNCTIONS (Unchanged) ---
def export_as_pdf(quiz_data):
    # ... (code is the same as before) ...
    pdf = FPDF()
    pdf.add_page(); pdf.set_font("Arial", 'B', 16); pdf.cell(0, 10, "Quiz", 0, 1, 'C'); pdf.ln(10); pdf.set_font("Arial", '', 12)
    for i, q in enumerate(quiz_data):
        question = q['question'].encode('latin-1', 'replace').decode('latin-1')
        answer = q['answer'].encode('latin-1', 'replace').decode('latin-1')
        pdf.multi_cell(0, 10, f"Q{i+1}: {question}")
        if q['options']:
            for opt in q['options']:
                option = opt.encode('latin-1', 'replace').decode('latin-1')
                pdf.cell(0, 10, f"  - {option}"); pdf.ln(5)
        pdf.ln(5); pdf.set_font("Arial", 'B', 12); pdf.multi_cell(0, 10, f"Answer: {answer}"); pdf.set_font("Arial", '', 12); pdf.ln(10)
    return bytes(pdf.output(dest='S'))
def export_as_docx(quiz_data):
    # ... (code is the same as before) ...
    doc = docx.Document(); doc.add_heading('Quiz', 0)
    for i, q in enumerate(quiz_data):
        doc.add_paragraph(f"Q{i+1}: {q['question']}", style='List Number')
        if q['options']:
            for opt in q['options']:
                doc.add_paragraph(f"  - {opt}", style='List Bullet')
        doc.add_paragraph(f"Answer: {q['answer']}").bold = True; doc.add_paragraph()
    bio = io.BytesIO(); doc.save(bio); return bio.getvalue()
def export_as_html(quiz_data):
    # ... (code is the same as before) ...
    html = "<html><body><h1>Quiz</h1>"
    for i, q in enumerate(quiz_data):
        html += f"<h3>Q{i+1}: {q['question']}</h3>"
        if q['options']: html += "".join([f"<li>{opt}</li>" for opt in q['options']])
        html += f"<p><b>Answer:</b> {q['answer']}</p><hr>"
    return (html + "</body></html>").encode('utf-8')

# --- UI LAYOUT (Unchanged) ---
if 'quiz_data' not in st.session_state: st.session_state.quiz_data = None
if 'quiz_submitted' not in st.session_state: st.session_state.quiz_submitted = False

with st.sidebar:
    # ... (code is the same as before) ...
    st.header("Configuration")
    with st.container():
        st.subheader("1. Input Material")
        input_tabs = st.tabs(["Upload", "Paste Text"])
        with input_tabs[0]:
            uploaded_file = st.file_uploader("PDF or DOCX", type=['pdf', 'docx'], label_visibility="collapsed")
        with input_tabs[1]:
            pasted_text = st.text_area("Paste text", height=200, label_visibility="collapsed")
        
        st.subheader("2. Quiz Settings")
        num_questions = st.number_input("Number of Questions", min_value=3, max_value=20, value=5)
        quiz_type = st.selectbox("Question Type", ["MCQs with Smart Distractors", "True/False", "Fill-in-the-Blanks", "Short Answer / Open-Ended"])
        difficulty = st.select_slider("Difficulty", options=['Easy', 'Medium', 'Hard'], value='Medium')
        topic = st.text_input("Focus Topic (Optional)")

    if st.button("Generate Quiz", use_container_width=True, type="primary"):
        # ... (code is the same as before) ...
        st.session_state.quiz_data = None; st.session_state.quiz_submitted = False
        source_text = extract_text(uploaded_file) if uploaded_file else pasted_text
        if source_text:
            with st.spinner(f"Building your '{difficulty}' quiz..."):
                st.session_state.quiz_data = generate_quiz_from_text(source_text, num_questions, quiz_type, difficulty, topic)
        else:
            st.error("Please provide study material.")

if not st.session_state.quiz_data:
    # ... (code is the same as before) ...
    st.info("Configure your quiz in the sidebar to get started.")

if st.session_state.quiz_data and not st.session_state.quiz_submitted:
    # ... (code is the same as before) ...
    with st.container():
        st.header(f"Your Quiz on '{topic if topic else 'General Topics'}'")
        user_answers = {}
        with st.form("quiz_form"):
            for i, q in enumerate(st.session_state.quiz_data):
                st.markdown(f"**Question {i+1}:** {q['question']}")
                options = q.get('options', [])
                user_answers[i] = st.radio(f"Options", options, key=f"q_{i}", label_visibility="collapsed") if options else st.text_input(f"Answer", key=f"q_{i}", label_visibility="collapsed")
            if st.form_submit_button("Submit Quiz"):
                st.session_state.user_answers = user_answers
                st.session_state.quiz_submitted = True
                st.rerun()

if st.session_state.quiz_submitted:
    # ... (code is the same as before) ...
    with st.container():
        st.header("Quiz Results")
        score = sum(1 for i, q in enumerate(st.session_state.quiz_data) if str(st.session_state.user_answers.get(i, "")).strip().lower() == str(q['answer']).strip().lower())
        
        c1, c2, c3 = st.columns(3)
        c1.metric(label="Score", value=f"{int((score/len(st.session_state.quiz_data))*100)}%")
        c2.metric(label="Correct", value=f"{score}/{len(st.session_state.quiz_data)}")
        c3.metric(label="Incorrect", value=f"{len(st.session_state.quiz_data)-score}/{len(st.session_state.quiz_data)}")
        
        st.subheader("Export")
        c1, c2, c3 = st.columns(3)
        c1.download_button("PDF", export_as_pdf(st.session_state.quiz_data), file_name="quiz.pdf", use_container_width=True)
        c2.download_button("Word Doc", export_as_docx(st.session_state.quiz_data), file_name="quiz.docx", use_container_width=True)
        c3.download_button("HTML", export_as_html(st.session_state.quiz_data), file_name="quiz.html", use_container_width=True)
        
    st.header("Detailed Review")
    for i, q in enumerate(st.session_state.quiz_data):
        with st.container():
            user_ans = st.session_state.user_answers.get(i, "Not answered")
            correct_ans = q['answer']
            if str(user_ans).strip().lower() == str(correct_ans).strip().lower():
                st.success(f"**Question {i+1}:** {q['question']} - Correct!")
            else:
                st.error(f"**Question {i+1}:** {q['question']} - Incorrect.")
                st.info(f"**Your answer:** {user_ans}")
                st.info(f"**Correct answer:** {correct_ans}")
            
            with st.expander("Show Explanation & Source"):
                st.markdown(f"**Explanation:** {q.get('explanation', 'N/A')}")
                st.info(f"**Source:** {q.get('source_snippet', 'N/A')}")