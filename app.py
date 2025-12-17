import streamlit as st
import json
import PyPDF2
import io
from model import get_output
import base64
from datetime import datetime
import time
import re
from history_manager import HistoryManager
import matplotlib.pyplot as plt
import numpy as np
import hashlib
import os
from datetime import timedelta

# Set wide layout and custom theme
st.set_page_config(
    page_title="Question Paper Generator Using Bloom's Taxonomy",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'About': "# Advanced Question Paper Generator\nCreate professional question papers with ease."
    }
)

# Custom CSS
st.markdown("""
    <style>
    /* Main container styling */
    .main {
        padding: 2rem;
        max-width: 1200px;
        margin: 0 auto;
        background-color: #f8f9fa;
    }
    
    /* Header styling */
    h1 {
        color: #2c3e50;
        text-align: center;
        font-size: 2.5rem;
        margin-bottom: 1.5rem;
        font-weight: 700;
    }
    
    h2, h3 {
        color: #34495e;
        margin-top: 2rem;
        margin-bottom: 1rem;
    }
    
    /* Button styling */
    .stButton>button {
        width: 100%;
        height: 3.5em;
        margin-top: 1em;
        background-color: #3498db;
        color: white;
        border: none;
        border-radius: 5px;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton>button:hover {
        background-color: #2980b9;
        transform: translateY(-2px);
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    /* Card styling */
    .metric-card {
        background-color: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        margin: 1rem 0;
        border: 1px solid #e1e8ed;
    }
    
    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 2rem;
        background-color: white;
        padding: 0.5rem;
        border-radius: 10px;
        margin-bottom: 1rem;
    }
    
    .stTabs [data-baseweb="tab"] {
        height: 3rem;
        background-color: transparent;
        border: none;
        color: #2c3e50;
        font-weight: 600;
    }
    
    /* Form styling */
    .stTextInput>div>div>input {
        border-radius: 5px;
        border: 1px solid #e1e8ed;
    }
    
    .stSelectbox>div>div>div {
        border-radius: 5px;
        border: 1px solid #e1e8ed;
    }
    
    /* Message styling */
    .success-message {
        padding: 1rem;
        background-color: #d4edda;
        color: #155724;
        border-radius: 5px;
        margin: 1rem 0;
        border-left: 4px solid #28a745;
    }
    
    .error-message {
        padding: 1rem;
        background-color: #f8d7da;
        color: #721c24;
        border-radius: 5px;
        margin: 1rem 0;
        border-left: 4px solid #dc3545;
    }
    
    /* History section styling */
    .history-card {
        background-color: white;
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
        border: 1px solid #e1e8ed;
    }
    
    /* PDF styling improvements */
    .pdf-content {
        font-family: "Times New Roman", Times, serif;
        line-height: 1.6;
    }
    
    .pdf-header {
        text-align: center;
        margin-bottom: 2rem;
    }
    
    .pdf-section {
        margin-top: 2rem;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)

def load_templates():
    try:
        with open("templates.json", "r") as f:
            templates = json.load(f)
    except FileNotFoundError:
        templates = {}
    return templates


def save_templates(templates):
    with open("templates.json", "w") as f:
        json.dump(templates, f, indent=4)


def extract_text_from_pdf(pdf_file):
    try:
        from PyPDF2 import PdfFileReader
        pdf_reader = PdfFileReader(pdf_file)
        text = ""
        for page in pdf_reader.pages:
            text += page.extractText() + "\n"
        
        # Clean up the extracted text
        text = text.strip()
        text = ' '.join(text.split())  # Remove extra whitespace
        return text
    except Exception as e:
        st.error(f"Error reading PDF: {str(e)}")
        return ""


# ...existing code...

def generate_prompt(num_mcq, num_5_marks, num_6_marks, num_7_marks, num_8_marks, difficulty_level, syllabus, subject="", topic="", with_answers=True, extra_param=None):
    # Function logic here
    requirements = {
        "syllabus": syllabus,
        "subject": subject,
        "topic": topic,
        "num_mcq": num_mcq,
        "num_5_marks": num_5_marks,
        "num_6_marks": num_6_marks,
        "num_7_marks": num_7_marks,
        "num_8_marks": num_8_marks,
        "difficulty": difficulty_level,
        "with_answers": with_answers
    }
    
    # Add Bloom's Taxonomy if available
    if 'blooms_taxonomy' in st.session_state and any(st.session_state.blooms_taxonomy.values()):
        requirements["blooms_taxonomy"] = st.session_state.blooms_taxonomy
        
        # Add instructions for Bloom's Taxonomy
        taxonomy_instructions = """
        Please distribute questions according to the following Bloom's Taxonomy levels:
        - Remember (Knowledge): {remember} questions (e.g., define, list, recall, name)
        - Understand (Comprehension): {understand} questions (e.g., explain, describe, summarize, classify)
        - Apply (Application): {apply} questions (e.g., solve, implement, use, demonstrate)
        - Analyze (Analysis): {analyze} questions (e.g., compare, contrast, examine, investigate)
        - Evaluate (Evaluation): {evaluate} questions (e.g., judge, critique, justify, assess)
        - Create (Synthesis): {create} questions (e.g., design, develop, formulate, create)
        
        For each question, indicate the Bloom's level in [brackets] at the end of the question.
        """.format(**st.session_state.blooms_taxonomy)
        
        requirements["taxonomy_instructions"] = taxonomy_instructions
    
    # Add previous paper content if available
    if 'previous_paper_content' in st.session_state and st.session_state.previous_paper_content:
        requirements["previous_paper"] = "Use the following previous year paper as a reference for style and format:\n\n" + st.session_state.previous_paper_content
    
    return requirements


def convert_to_pdf(content, metadata=None):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image
    from reportlab.lib.units import inch
    from reportlab.lib.colors import HexColor
    from io import BytesIO
    import re
    import matplotlib.pyplot as plt
    import numpy as np
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=72
    )
    
    # Create styles with better formatting
    styles = getSampleStyleSheet()
    
    custom_styles = {
        'Title': ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1,
            textColor=HexColor('#2c3e50'),
            fontName='Helvetica-Bold'
        ),
        'Header': ParagraphStyle(
            'CustomHeader',
            parent=styles['Normal'],
            fontSize=12,
            spaceAfter=20,
            alignment=1,
            textColor=HexColor('#34495e'),
            fontName='Helvetica'
        ),
        'Section': ParagraphStyle(
            'CustomSection',
            parent=styles['Heading2'],
            fontSize=14,
            spaceBefore=20,
            spaceAfter=20,
            textColor=HexColor('#2c3e50'),
            fontName='Helvetica-Bold'
        ),
        'Question': ParagraphStyle(
            'CustomQuestion',
            parent=styles['Normal'],
            fontSize=12,
            leading=16,
            spaceBefore=12,
            spaceAfter=12,
            leftIndent=20,
            fontName='Times-Roman'
        ),
        'Option': ParagraphStyle(
            'CustomOption',
            parent=styles['Normal'],
            fontSize=12,
            leading=14,
            leftIndent=40,
            spaceBefore=2,
            spaceAfter=2,
            fontName='Times-Roman'
        ),
        'Answer': ParagraphStyle(
            'CustomAnswer',
            parent=styles['Normal'],
            fontSize=12,
            leading=16,
            leftIndent=40,
            spaceBefore=6,
            spaceAfter=12,
            fontName='Times-Roman'
        )
    }
    
    def clean_html(text):
        # Convert <b> tags to reportlab bold
        text = text.replace('<b>', '<b>')
        text = text.replace('</b>', '</b>')
        # Handle other HTML-like formatting
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&amp;', '&')
        text = text.replace('**', '')
        return text
    
    def format_mcq(text):
        # Format MCQ options to look better
        text = re.sub(r'\b([a-d])\)', r'\1) ', text)  # Add space after option letters
        text = re.sub(r'\s{2,}', ' ', text)  # Remove extra spaces
        return text
    
    def create_blooms_taxonomy_chart():
        # Create a Bloom's Taxonomy pyramid chart if metadata is provided
        if not metadata or 'blooms_taxonomy' not in metadata:
            return None
            
        taxonomy_data = metadata['blooms_taxonomy']
        
        # Default values if not all levels are specified
        levels = ['Remember', 'Understand', 'Apply', 'Analyze', 'Evaluate', 'Create']
        values = [0, 0, 0, 0, 0, 0]
        
        # Update with actual values
        for i, level in enumerate(levels):
            if level.lower() in taxonomy_data:
                values[i] = taxonomy_data[level.lower()]
        
        # Create the chart
        plt.figure(figsize=(8, 6))
        plt.bar(levels, values, color=['#f1c40f', '#e67e22', '#e74c3c', '#9b59b6', '#3498db', '#2ecc71'])
        plt.title("Bloom's Taxonomy Distribution")
        plt.ylabel('Number of Questions')
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        # Save to BytesIO
        img_buffer = BytesIO()
        plt.savefig(img_buffer, format='png')
        img_buffer.seek(0)
        plt.close()
        
        return Image(img_buffer, width=400, height=300)
    
    story = []
    
    # Add Bloom's Taxonomy chart if metadata is provided
    blooms_chart = create_blooms_taxonomy_chart()
    if blooms_chart:
        story.append(Paragraph("Bloom's Taxonomy Analysis", custom_styles['Section']))
        story.append(blooms_chart)
        story.append(Spacer(1, 20))
    
    # Split content into lines and process
    lines = content.split('\n')
    in_mcq_section = False
    
    for line in lines:
        if not line.strip():
            continue
        
        line = clean_html(line)
        
        if 'Question Paper' in line or 'Answer Key' in line:
            story.append(Paragraph(line, custom_styles['Title']))
            story.append(Spacer(1, 20))
        elif 'Section' in line:
            in_mcq_section = 'Multiple Choice' in line
            story.append(Paragraph(line, custom_styles['Section']))
            story.append(Spacer(1, 10))
        elif line.startswith('Time:') or line.startswith('Max. Marks:') or line.startswith('Instructions:'):
            story.append(Paragraph(line, custom_styles['Header']))
        elif line.strip().startswith(('Q', '1.', '2.', '3.', '4.', '5.')):
            if in_mcq_section:
                line = format_mcq(line)
            story.append(Paragraph(line, custom_styles['Question']))
        else:
            story.append(Paragraph(line, custom_styles['Answer']))
            story.append(Spacer(1, 6))
    
    try:
        doc.build(story)
    except Exception as e:
        st.error(f"Error building PDF: {str(e)}")
        # Fallback to simpler formatting
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        story = [Paragraph(line, styles['Normal']) for line in content.split('\n') if line.strip()]
        doc.build(story)
    
    buffer.seek(0)
    return buffer


def generate_download_buttons(questions, answers, metadata=None, key_prefix=""):
    col1, col2, col3 = st.columns(3)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    with col1:
        # Add unique key for each download button
        st.download_button(
            "📄 Download Question Paper",
            convert_to_pdf(questions, metadata).getvalue(),  # Convert to PDF with metadata
            f"question_paper_{timestamp}.pdf",
            mime="application/pdf",
            key=f"{key_prefix}_question_paper"
        )

    with col2:
        if answers:
            st.download_button(
                "✅ Download Answer Key",
                convert_to_pdf(answers, metadata).getvalue(),  # Convert to PDF with metadata
                f"answer_key_{timestamp}.pdf",
                mime="application/pdf",
                key=f"{key_prefix}_answer_key"
            )
    
    with col3:
        if st.button("🔄 Reset", key=f"{key_prefix}_reset"):
            # Only clear form inputs, not generated content
            for key in list(st.session_state.keys()):
                if key not in ['generated_content']:
                    st.session_state.pop(key)
            st.rerun()


def store_in_history(questions, answers, metadata):
    # Add Bloom's Taxonomy data to metadata if available
    if 'blooms_taxonomy' in st.session_state:
        metadata['blooms_taxonomy'] = st.session_state.blooms_taxonomy
    
    history_manager = HistoryManager()
    history_manager.add_paper(questions, answers, metadata)


def show_history():
    if 'paper_history' in st.session_state and st.session_state.paper_history:
        st.markdown("---")
        st.markdown("### Generation History")
        
        for i, paper in enumerate(reversed(st.session_state.paper_history)):
            with st.expander(f"Paper {i+1} - Generated on {paper['timestamp']}"):
                tab1, tab2 = st.tabs(["📝 Question Paper", "✅ Answer Key"])
                
                with tab1:
                    st.markdown(paper['questions'])
                    st.download_button(
                        "📄 Download Question Paper",
                        convert_to_pdf(paper['questions']).getvalue(),
                        f"question_paper_{paper['timestamp']}.pdf",
                        mime="application/pdf",
                        key=f"history_{i}_question"
                    )
                
                if paper['answers']:
                    with tab2:
                        st.markdown(paper['answers'])
                        st.download_button(
                            "✅ Download Answer Key",
                            convert_to_pdf(paper['answers']).getvalue(),
                            f"answer_key_{paper['timestamp']}.pdf",
                            mime="application/pdf",
                            key=f"history_{i}_answer"
                        )


def add_blooms_taxonomy_tab():
    with st.expander("What is Bloom's Taxonomy?", expanded=False):
        st.markdown("""
        **Bloom's Taxonomy** is a hierarchical framework used to classify educational learning objectives into levels of complexity and specificity. The taxonomy was first introduced by Benjamin Bloom in 1956 and later revised in 2001.
        
        The six cognitive levels from lowest to highest are:
        
        1. **Remember**: Recall facts and basic concepts (e.g., define, list, memorize)
        2. **Understand**: Explain ideas or concepts (e.g., classify, describe, explain)
        3. **Apply**: Use information in new situations (e.g., execute, implement, solve)
        4. **Analyze**: Draw connections among ideas (e.g., differentiate, organize, compare)
        5. **Evaluate**: Justify a stand or decision (e.g., appraise, critique, judge)
        6. **Create**: Produce new or original work (e.g., design, develop, formulate)
        
        Distributing questions across these levels ensures a comprehensive assessment of student knowledge and abilities.
        """)
    
    # Get total questions
    if 'num_mcq' in st.session_state and 'num_5_marks' in st.session_state and 'num_6_marks' in st.session_state:
        total_questions = (
            st.session_state.get('num_mcq', 0) + 
            st.session_state.get('num_5_marks', 0) + 
            st.session_state.get('num_6_marks', 0) +
            st.session_state.get('num_7_marks', 0) +
            st.session_state.get('num_8_marks', 0)
        )
    else:
        total_questions = 0
    
    st.info(f"Total questions to distribute: {total_questions}")
    
    # Create a visual representation of the taxonomy
    col1, col2 = st.columns([1, 2])
    
    with col1:
        # Create a pyramid visualization
        levels = ['Remember', 'Understand', 'Apply', 'Analyze', 'Evaluate', 'Create']
        colors = ['#f1c40f', '#e67e22', '#e74c3c', '#9b59b6', '#3498db', '#2ecc71']
        
        fig, ax = plt.subplots(figsize=(5, 4))
        y_pos = np.arange(len(levels))
        
        # Create bars with increasing width to form a pyramid
        widths = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
        for i, (level, color, width) in enumerate(zip(levels, colors, widths)):
            ax.barh(y_pos[i], width, color=color, height=0.7, alpha=0.8)
            ax.text(width/2, y_pos[i], level, ha='center', va='center', color='white', fontweight='bold')
        
        ax.set_yticks([])
        ax.set_xticks([])
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['bottom'].set_visible(False)
        ax.spines['left'].set_visible(False)
        plt.title("Bloom's Taxonomy Pyramid")
        
        st.pyplot(fig)
    
    with col2:
        st.write("Specify the number of questions for each cognitive level:")
        
        # Input fields for each level with examples
        remember = st.number_input("Remember (Knowledge)", 
                                  min_value=0, 
                                  max_value=total_questions,
                                  value=min(total_questions // 6, total_questions),
                                  help="Questions that test recall of facts, terms, basic concepts, or answers. Example: Define, List, Name, State")
        
        understand = st.number_input("Understand (Comprehension)", 
                                    min_value=0, 
                                    max_value=total_questions,
                                    value=min(total_questions // 6, total_questions),
                                    help="Questions that test understanding of facts and ideas. Example: Explain, Summarize, Classify, Describe")
        
        apply = st.number_input("Apply (Application)", 
                               min_value=0, 
                               max_value=total_questions,
                               value=min(total_questions // 6, total_questions),
                               help="Questions that test ability to use acquired knowledge in new situations. Example: Solve, Implement, Use, Demonstrate")
        
        analyze = st.number_input("Analyze (Analysis)", 
                                 min_value=0, 
                                 max_value=total_questions,
                                 value=min(total_questions // 6, total_questions),
                                 help="Questions that test ability to examine and break information into parts. Example: Compare, Contrast, Examine, Investigate")
        
        evaluate = st.number_input("Evaluate (Evaluation)", 
                                  min_value=0, 
                                  max_value=total_questions,
                                  value=min(total_questions // 6, total_questions),
                                  help="Questions that test ability to present and defend opinions. Example: Judge, Critique, Justify, Assess")
        
        create = st.number_input("Create (Synthesis)", 
                                min_value=0, 
                                max_value=total_questions,
                                value=min(total_questions // 6, total_questions),
                                help="Questions that test ability to compile information together in a different way. Example: Design, Develop, Formulate, Create")
    
    # Validate total
    current_total = remember + understand + apply + analyze + evaluate + create
    if current_total != total_questions and total_questions > 0:
        st.warning(f"You've allocated {current_total} questions, but there are {total_questions} questions in total. Please adjust your distribution.")
    elif total_questions > 0:
        st.success(f"Perfect! All {total_questions} questions have been distributed.")
    
    # Create a horizontal bar chart showing the distribution
    if current_total > 0:
        fig, ax = plt.subplots(figsize=(10, 5))
        levels = ['Remember', 'Understand', 'Apply', 'Analyze', 'Evaluate', 'Create']
        values = [remember, understand, apply, analyze, evaluate, create]
        colors = ['#f1c40f', '#e67e22', '#e74c3c', '#9b59b6', '#3498db', '#2ecc71']
        
        ax.barh(levels, values, color=colors)
        ax.set_xlabel('Number of Questions')
        ax.set_title("Bloom's Taxonomy Distribution")
        
        # Add percentage labels
        for i, v in enumerate(values):
            if v > 0:
                percentage = (v / current_total) * 100
                ax.text(v + 0.1, i, f"{v} ({percentage:.1f}%)", va='center')
        
        st.pyplot(fig)
    
    # Save the distribution to session state
    st.session_state.blooms_taxonomy = {
        "remember": remember,
        "understand": understand,
        "apply": apply,
        "analyze": analyze,
        "evaluate": evaluate,
        "create": create
    }
    
    # Generate button
    if st.button("Apply Bloom's Taxonomy Distribution"):
        st.success("Bloom's Taxonomy distribution applied! Go to the Generate Paper tab to create your paper.")
        # Switch to the Generate Paper tab
        st.session_state.active_tab = "Generate Paper"
        st.rerun()


def add_signout_option():
    if st.sidebar.button("Sign Out"):
        # Clear all session state
        for key in list(st.session_state.keys()):
            st.session_state.pop(key)
        st.session_state.logged_in = False
        st.success("You have been signed out successfully!")
        st.rerun()


def subject_selection():
    predefined_subjects = [
        "Computer Science", 
        "Mathematics", 
        "Physics", 
        "Chemistry", 
        "Biology",
        "Data Structures and Algorithms",
        "Operating Systems",
        "Database Management",
        "Artificial Intelligence",
        "Machine Learning",
        "Custom"
    ]
    
    subject_choice = st.selectbox(
        "Select Subject",
        options=predefined_subjects,
        index=0
    )
    
    if subject_choice == "Custom":
        custom_subject = st.text_input("Enter Custom Subject")
        return custom_subject if custom_subject else "Custom"
    
    return subject_choice


def hash_password(password):
    """Hash a password for storing."""
    salt = os.urandom(32)  # A new salt for this user
    pwdhash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return salt + pwdhash

def verify_password(stored_password, provided_password):
    """Verify a stored password against one provided by user"""
    salt = stored_password[:32]  # The salt is stored at the beginning
    stored_hash = stored_password[32:]
    pwdhash = hashlib.pbkdf2_hmac('sha256', provided_password.encode('utf-8'), salt, 100000)
    return pwdhash == stored_hash

def load_users():
    """Load users from users.json file"""
    try:
        with open("users.json", "r") as f:
            users = json.load(f)
    except FileNotFoundError:
        users = {}
        save_users(users)
    return users

def save_users(users):
    """Save users to users.json file"""
    with open("users.json", "w") as f:
        json.dump(users, f, indent=4)

def login_user(username, password):
    """Login a user and return success status"""
    users = load_users()
    if username in users:
        stored_password = bytes.fromhex(users[username]["password"])
        if verify_password(stored_password, password):
            return True
    return False

def register_user(username, password, email=""):
    """Register a new user and return success status"""
    users = load_users()
    if username in users:
        return False  # User already exists
    
    # Hash the password and store the user
    hashed_password = hash_password(password)
    users[username] = {
        "password": hashed_password.hex(),
        "email": email,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    save_users(users)
    return True

def auth_page():
    """Display login/register page and handle authentication"""
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
        
    if 'username' not in st.session_state:
        st.session_state.username = ""
        
    if st.session_state.logged_in:
        return True
        
    st.title("Welcome to Question Paper Generator")
    
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        st.subheader("Login")
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        
        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("Login", key="login_button"):
                if login_user(username, password):
                    st.session_state.logged_in = True
                    st.session_state.username = username
                    st.success("Login successful!")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("Invalid username or password")
    
    with tab2:
        st.subheader("Register")
        new_username = st.text_input("Username", key="register_username")
        new_password = st.text_input("Password", type="password", key="register_password")
        confirm_password = st.text_input("Confirm Password", type="password", key="confirm_password")
        email = st.text_input("Email (optional)", key="register_email")
        
        if st.button("Register", key="register_button"):
            if not new_username or not new_password:
                st.error("Username and password are required")
            elif new_password != confirm_password:
                st.error("Passwords do not match")
            else:
                if register_user(new_username, new_password, email):
                    st.success("Registration successful! Please login.")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("Username already exists")
    
    return False

def upload_previous_paper():
    st.subheader("Upload Previous Year Question Paper")
    
    uploaded_file = st.file_uploader("Upload a PDF or text file", type=["pdf", "txt"])
    
    if uploaded_file is not None:
        paper_content = ""
        
        # Process the uploaded file
        if uploaded_file.type == "application/pdf":
            try:
                pdf_reader = PyPDF2.PdfReader(uploaded_file)
                for page in pdf_reader.pages:
                    paper_content += page.extract_text() + "\n"
            except Exception as e:
                st.error(f"Error reading PDF: {str(e)}")
                return None
        else:  # Text file
            paper_content = uploaded_file.getvalue().decode("utf-8")
        
        st.success("Previous year paper uploaded successfully!")
        
        # Display the content
        with st.expander("View Paper Content", expanded=False):
            st.text_area("Paper Content", paper_content, height=300)
        
        # Analyze the paper
        st.subheader("Paper Analysis")
        
        # Count questions
        question_count = len(re.findall(r'\d+\.\s+', paper_content))
        st.write(f"Estimated number of questions: {question_count}")
        
        # Try to identify MCQs
        mcq_count = len(re.findall(r'\([a-d]\)', paper_content, re.IGNORECASE))
        st.write(f"Estimated number of MCQs: {mcq_count}")
        
        # Customize based on previous paper
        st.subheader("Customize New Paper Based on Previous Paper")
        
        col1, col2 = st.columns(2)
        
        with col1:
            use_similar_structure = st.checkbox("Use similar structure", value=True)
            extract_topics = st.checkbox("Extract topics from previous paper", value=True)
        
        with col2:
            maintain_difficulty = st.checkbox("Maintain similar difficulty level", value=True)
            use_similar_format = st.checkbox("Use similar formatting", value=True)
        
        # Extract potential topics
        if extract_topics:
            # Simple topic extraction based on common keywords
            topics = []
            common_topics = ["arrays", "linked lists", "trees", "graphs", "sorting", "searching", 
                            "dynamic programming", "recursion", "algorithms", "data structures",
                            "memory management", "operating systems", "networking", "databases"]
            
            for topic in common_topics:
                if re.search(r'\b' + topic + r'\b', paper_content, re.IGNORECASE):
                    topics.append(topic.title())
            
            if topics:
                st.write("Detected topics:")
                for topic in topics:
                    st.write(f"- {topic}")
                
                selected_topics = st.multiselect("Select topics to include", topics, default=topics)
                if selected_topics:
                    st.session_state.extracted_topics = ", ".join(selected_topics)
            else:
                st.write("No specific topics detected. Please specify topics manually.")
        
        # Set session state variables based on analysis
        if use_similar_structure and question_count > 0:
            # Estimate MCQs vs. descriptive questions
            st.session_state.num_mcq = mcq_count if mcq_count > 0 else min(5, question_count // 3)
            remaining = question_count - st.session_state.num_mcq
            
            # Distribute remaining questions among 5, 6, 7, and 8-mark questions
            st.session_state.num_5_marks = remaining // 4
            st.session_state.num_6_marks = remaining // 4
            st.session_state.num_7_marks = remaining // 4
            st.session_state.num_8_marks = remaining - (st.session_state.num_5_marks + st.session_state.num_6_marks + st.session_state.num_7_marks)
            
            st.write(f"Suggested structure: {st.session_state.num_mcq} MCQs, {st.session_state.num_5_marks} 5-mark questions, {st.session_state.num_6_marks} 6-mark questions, {st.session_state.num_7_marks} 7-mark questions, {st.session_state.num_8_marks} 8-mark questions")
        
        if maintain_difficulty:
            # Try to estimate difficulty
            difficulty_keywords = {
                "Easy": ["basic", "simple", "elementary", "straightforward"],
                "Medium": ["intermediate", "moderate", "average"],
                "Hard": ["advanced", "complex", "difficult", "challenging"]
            }
            
            difficulty_scores = {level: 0 for level in difficulty_keywords}
            
            for level, keywords in difficulty_keywords.items():
                for keyword in keywords:
                    difficulty_scores[level] += len(re.findall(r'\b' + keyword + r'\b', paper_content, re.IGNORECASE))
            
            max_difficulty = max(difficulty_scores, key=difficulty_scores.get)
            if difficulty_scores[max_difficulty] > 0:
                st.session_state.difficulty_level = max_difficulty
                st.write(f"Detected difficulty level: {max_difficulty}")
            else:
                st.session_state.difficulty_level = "Medium"
                st.write("Could not detect difficulty level. Set to Medium by default.")
        
        # Store the paper content for reference
        st.session_state.previous_paper_content = paper_content
        
        if st.button("Use This Configuration"):
            st.success("Configuration applied! Go to the Generate Paper tab to create your paper.")
            # Switch to the Generate Paper tab
            st.session_state.active_tab = "Generate Paper"
            st.rerun()
        
        return paper_content
    
    return None

def main():
    # Check if user is authenticated
    if not auth_page():
        return
        
    # Initialize session state for storing generated content
    if 'generated_content' not in st.session_state:
        st.session_state.generated_content = None
    
    # Display welcome message with username
    st.sidebar.markdown(f"### Welcome, {st.session_state.username}!")
    
    # Header with custom styling
    st.markdown("""
        <h1 style='text-align: center; color: #1f77b4;'>
            Advanced Question Paper Generator
        </h1>
        <p style='text-align: center; font-size: 1.2em; color: #666;'>
            Generate professional question papers with automated answer keys
        </p>
        <hr>
    """, unsafe_allow_html=True)

    # Load templates
    templates = load_templates()
    
    # Sidebar for template selection and user options
    with st.sidebar:
        st.header("Templates")
        selected_template = st.selectbox("Select Template", ["Custom"] + list(templates.keys()), index=0)
        
        if st.button("Save Current as Template"):
            template_name = st.text_input("Template Name")
            if template_name:
                # Save current settings as template
                current_settings = {
                    "question_types": {
                        "MCQ": st.session_state.get('MCQ', True),
                        "Descriptive": st.session_state.get('Descriptive', True)
                    },
                    "num_mcq": st.session_state.get('num_mcq', 5),
                    "num_3_marks": st.session_state.get('num_3_marks', 5),
                    "num_5_marks": st.session_state.get('num_5_marks', 3),
                    "num_6_marks": st.session_state.get('num_6_marks', 0),
                    "num_7_marks": st.session_state.get('num_7_marks', 0),
                    "num_8_marks": st.session_state.get('num_8_marks', 0),
                    "total_marks": st.session_state.get('total_marks', 50),
                    "selected_option": st.session_state.get('difficulty_level', 'Medium'),
                    "include_answers": st.session_state.get('include_answers', True),
                    "blooms_taxonomy": st.session_state.get('blooms_taxonomy', {})
                }
                templates[template_name] = current_settings
                save_templates(templates)
                st.success(f"Template '{template_name}' saved successfully!")
        
        # Add signout option
        add_signout_option()

    # Main content area with tabs for different sections
    tab1, tab2 = st.tabs(["📝 Generate Paper", "📚 History"])
    
    with tab1:
        # Create columns for the main sections
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.header("Syllabus Input")
            
            input_method = st.radio("Select syllabus input method:", ["Use predefined subjects", "Paste syllabus text", "Upload syllabus PDF"])
            
            syllabus_content = ""
            subject = ""
            selected_topic = ""
            
            if input_method == "Use predefined subjects":
                subject = subject_selection()
                selected_topic = st.text_input("Enter specific topic (optional):", 
                                              value=st.session_state.get('extracted_topics', ''))
                syllabus_content = f"Subject: {subject}\nTopic: {selected_topic}"
            
            elif input_method == "Paste syllabus text":
                syllabus_content = st.text_area("Paste syllabus content here:", height=150)
                subject = "Custom"
            
            elif input_method == "Upload syllabus PDF":
                uploaded_file = st.file_uploader("Upload syllabus PDF", type="pdf")
                if uploaded_file is not None:
                    try:
                        syllabus_content = extract_text_from_pdf(uploaded_file)
                        st.success("PDF uploaded successfully!")
                        subject = "Custom"
                    except Exception as e:
                        st.error(f"Error reading PDF: {str(e)}")
            
            # Previous year paper upload (optional)
            with st.expander("Upload Previous Year Paper (Optional)", expanded=False):
                prev_paper_file = st.file_uploader("Upload previous year paper", type=["pdf", "txt"], key="prev_paper")
                
                if prev_paper_file is not None:
                    paper_content = ""
                    
                    # Process the uploaded file
                    if prev_paper_file.type == "application/pdf":
                        try:
                            paper_content = extract_text_from_pdf(prev_paper_file)
                        except Exception as e:
                            st.error(f"Error reading PDF: {str(e)}")
                    else:  # Text file
                        paper_content = prev_paper_file.getvalue().decode("utf-8")
                    
                    st.success("Previous year paper uploaded successfully!")
                    
                    # Store the paper content for reference
                    st.session_state.previous_paper_content = paper_content
                    
                    # Try to extract topics
                    common_topics = ["arrays", "linked lists", "trees", "graphs", "sorting", "searching", 
                                    "dynamic programming", "recursion", "algorithms", "data structures",
                                    "memory management", "operating systems", "networking", "databases"]
                    
                    topics = []
                    for topic in common_topics:
                        if re.search(r'\b' + topic + r'\b', paper_content, re.IGNORECASE):
                            topics.append(topic.title())
                    
                    if topics:
                        st.write("Detected topics:")
                        for topic in topics:
                            st.write(f"- {topic}")
                        
                        selected_topics = st.multiselect("Select topics to include", topics, default=topics)
                        if selected_topics:
                            st.session_state.extracted_topics = ", ".join(selected_topics)
                            if not selected_topic:  # Only update if not already set
                                selected_topic = st.session_state.extracted_topics
        
        with col2:
            # Question paper configuration
            st.header("Question Paper Configuration")
            
            # Apply template if selected
            if selected_template != "Custom" and selected_template in templates:
                template = templates[selected_template]
                
                # Set session state from template
                st.session_state.MCQ = template["question_types"].get("MCQ", True)
                st.session_state.Descriptive = template["question_types"].get("Descriptive", True)
                st.session_state.num_mcq = template.get("num_mcq", 5)
                st.session_state.num_5_marks = template.get("num_5_marks", 3)
                st.session_state.num_6_marks = template.get("num_6_marks", 0)
                st.session_state.num_7_marks = template.get("num_7_marks", 0)
                st.session_state.num_8_marks = template.get("num_8_marks", 0)
                st.session_state.total_marks = template.get("total_marks", 50)
                st.session_state.difficulty_level = template.get("selected_option", "Medium")
                st.session_state.include_answers = template.get("include_answers", True)
                
                if "blooms_taxonomy" in template:
                    st.session_state.blooms_taxonomy = template["blooms_taxonomy"]
                
                st.info(f"Using template: {selected_template}")
            
            # Question types
            st.subheader("Question Types")
            mcq = st.checkbox("Multiple Choice Questions", value=st.session_state.get('MCQ', True), key='MCQ')
            descriptive = st.checkbox("Descriptive Questions", value=st.session_state.get('Descriptive', True), key='Descriptive')
            
            if mcq:
                num_mcq = st.number_input("Number of MCQs:", min_value=0, max_value=50, value=st.session_state.get('num_mcq', 5), key='num_mcq')
            else:
                num_mcq = 0
                st.session_state.num_mcq = 0
            
            if descriptive:
                num_5_marks = st.number_input("Number of 5-mark questions:", min_value=0, max_value=20, value=st.session_state.get('num_5_marks', 3), key='num_5_marks')
                num_6_marks = st.number_input("Number of 6-mark questions:", min_value=0, value=0, step=1, key='num_6_marks')
                num_7_marks = st.number_input("Number of 7-mark questions:", min_value=0, value=0, step=1, key='num_7_marks')
                num_8_marks = st.number_input("Number of 8-mark questions:", min_value=0, value=0, step=1, key='num_8_marks')
            else:
                num_5_marks = 0
                num_6_marks = 0
                num_7_marks = 0
                num_8_marks = 0
                st.session_state.num_5_marks = 0
                st.session_state.num_6_marks = 0
                st.session_state.num_7_marks = 0
                st.session_state.num_8_marks = 0
            
            # Calculate total marks
            total_marks = (num_mcq * 1) + (num_5_marks * 5) + (num_6_marks * 6) + (num_7_marks * 7) + (num_8_marks * 8)
            st.session_state.total_marks = total_marks
            st.metric("Total Marks", total_marks)
            
            # Additional settings
            st.subheader("Additional Settings")
            difficulty_level = st.selectbox("Difficulty Level:", ["Easy", "Medium", "Hard"], index=["Easy", "Medium", "Hard"].index(st.session_state.get('difficulty_level', 'Medium')), key='difficulty_level')
            include_answers = st.checkbox("Include Answer Key", value=st.session_state.get('include_answers', True), key='include_answers')
            
            # Bloom's Taxonomy
            with st.expander("Bloom's Taxonomy Distribution", expanded=False):
                st.write("Specify the number of questions for each cognitive level:")
                
                # Get total questions
                total_questions = num_mcq + num_5_marks + num_6_marks + num_7_marks + num_8_marks
                
                # Create columns for the taxonomy levels
                col1, col2 = st.columns(2)
                
                with col1:
                    remember = st.number_input("Remember (Knowledge)", 
                                              min_value=0, 
                                              max_value=total_questions,
                                              value=min(total_questions // 6, total_questions),
                                              help="Questions that test recall of facts, terms, basic concepts")
                    
                    understand = st.number_input("Understand (Comprehension)", 
                                                min_value=0, 
                                                max_value=total_questions,
                                                value=min(total_questions // 6, total_questions),
                                                help="Questions that test understanding of facts and ideas")
                    
                    apply = st.number_input("Apply (Application)", 
                                           min_value=0, 
                                           max_value=total_questions,
                                           value=min(total_questions // 6, total_questions),
                                           help="Questions that test ability to use acquired knowledge")
                
                with col2:
                    analyze = st.number_input("Analyze (Analysis)", 
                                             min_value=0, 
                                             max_value=total_questions,
                                             value=min(total_questions // 6, total_questions),
                                             help="Questions that test ability to examine information")
                    
                    evaluate = st.number_input("Evaluate (Evaluation)", 
                                              min_value=0, 
                                              max_value=total_questions,
                                              value=min(total_questions // 6, total_questions),
                                              help="Questions that test ability to present and defend opinions")
                    
                    create = st.number_input("Create (Synthesis)", 
                                            min_value=0, 
                                            max_value=total_questions,
                                            value=min(total_questions // 6, total_questions),
                                            help="Questions that test ability to compile information in a new way")
                
                # Validate total
                current_total = remember + understand + apply + analyze + evaluate + create
                if current_total != total_questions and total_questions > 0:
                    st.warning(f"You've allocated {current_total} questions, but there are {total_questions} questions in total.")
                elif total_questions > 0:
                    st.success(f"All {total_questions} questions have been distributed.")
                
                # Save the distribution to session state
                st.session_state.blooms_taxonomy = {
                    "remember": remember,
                    "understand": understand,
                    "apply": apply,
                    "analyze": analyze,
                    "evaluate": evaluate,
                    "create": create
                }
                
                # Create a horizontal bar chart showing the distribution
                if current_total > 0:
                    fig, ax = plt.subplots(figsize=(6, 3))
                    levels = ['Remember', 'Understand', 'Apply', 'Analyze', 'Evaluate', 'Create']
                    values = [remember, understand, apply, analyze, evaluate, create]
                    colors = ['#f1c40f', '#e67e22', '#e74c3c', '#9b59b6', '#3498db', '#2ecc71']
                    
                    ax.barh(levels, values, color=colors)
                    ax.set_xlabel('Number of Questions')
                    ax.set_title("Bloom's Taxonomy Distribution")
                    
                    # Add percentage labels
                    for i, v in enumerate(values):
                        if v > 0:
                            percentage = (v / current_total) * 100
                            ax.text(v + 0.1, i, f"{v} ({percentage:.1f}%)", va='center')
                    
                    st.pyplot(fig)
        
        # Generate button (centered and prominent)
        st.markdown("<hr>", unsafe_allow_html=True)
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            generate_button = st.button("🎯 Generate Question Paper", type="primary", use_container_width=True)
        
        # Handle paper generation
        if generate_button:
            if not syllabus_content:
                st.error("Please provide syllabus content.")
            elif not (mcq or descriptive):
                st.error("Please select at least one question type.")
            elif total_marks == 0:
                st.error("Total marks cannot be zero. Please add some questions.")
            else:
                try:
                    with st.spinner("Generating question paper..."):
                        # Generate prompt
                        prompt = generate_prompt(
                            num_mcq, 
                            num_5_marks, 
                            num_6_marks, 
                            num_7_marks, 
                            num_8_marks, 
                            difficulty_level, 
                            syllabus_content, 
                            subject, 
                            selected_topic, 
                            include_answers
                        )
                        
                        # Get output from model
                        output = get_output(prompt)
                        
                        # Split output into questions and answers
                        if "Answer Key" in output:
                            parts = output.split("Answer Key")
                            questions = parts[0].strip()
                            answers = "Answer Key" + parts[1].strip()
                        else:
                            questions = output
                            answers = ""
                        
                        # Store in session state
                        st.session_state.generated_content = {
                            "questions": questions,
                            "answers": answers if include_answers else ""
                        }
                    
                    # Display success message
                    st.success("Question paper generated successfully!")
                    
                    # Store in history
                    metadata = {
                        'subject': subject,
                        'topic': selected_topic,
                        'difficulty': difficulty_level,
                        'total_marks': total_marks,
                        'num_mcq': num_mcq,
                        'num_5_marks': num_5_marks,
                        'num_6_marks': num_6_marks,
                        'num_7_marks': num_7_marks,
                        'num_8_marks': num_8_marks,
                        'blooms_taxonomy': st.session_state.get('blooms_taxonomy', {})
                    }
                    store_in_history(questions, answers, metadata)
                    
                    # Display current generation
                    st.markdown("<hr>", unsafe_allow_html=True)
                    st.subheader("Generated Question Paper")
                    result_tab1, result_tab2 = st.tabs(["📝 Question Paper", "✅ Answer Key"])
                    
                    with result_tab1:
                        st.markdown(questions)
                    
                    with result_tab2:
                        st.markdown(answers)
                    
                    generate_download_buttons(questions, answers, metadata, "current")
                
                except Exception as e:
                    st.error(f"Error generating paper: {str(e)}")
                    if 'output' in locals() and output:
                        st.markdown(output)
    
    with tab2:
        show_history()

    # If a paper is selected from history, display it
    if 'selected_paper' in st.session_state:
        paper = st.session_state.selected_paper
        st.markdown("---")
        st.markdown(f"## Selected Paper: {paper['metadata'].get('subject', 'Custom')} - {paper['timestamp']}")
        
        history_tab1, history_tab2 = st.tabs(["📝 Question Paper", "✅ Answer Key"])
        
        with history_tab1:
            st.markdown(paper['questions'])
        
        if 'answers' in paper and paper['answers']:
            with history_tab2:
                st.markdown(paper['answers'])
        
        generate_download_buttons(
            paper['questions'], 
            paper.get('answers', ''), 
            paper.get('metadata', {}), 
            f"history_{paper['id']}"
        )
        
        if st.button("Close Selected Paper"):
            del st.session_state.selected_paper
            st.rerun()


if __name__ == "__main__":
    main()

