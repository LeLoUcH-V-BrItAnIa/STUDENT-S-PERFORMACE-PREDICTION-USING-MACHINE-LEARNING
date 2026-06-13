import streamlit as st
import numpy as np
import joblib
import google.generativeai as genai
import os
from dotenv import load_dotenv
import requests
import re

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

model = joblib.load('best_model.pkl')


st.title("🎓 Student Performance Predictor")
# --- Inputs (Changed to number inputs) ---
study_hours = st.number_input("Study Hours per Day", min_value=0.0, max_value=12.0, value=2.0)
attendance = st.number_input("Attendance Percentage", min_value=0.0, max_value=100.0, value=80.0)
sleep_hours = st.number_input("Sleep Hours per Day", min_value=0.0, max_value=12.0, value=7.0)

# --- Mental Health Related Questions ---
st.subheader("🧠 Lifestyle & Mental Wellbeing")

stress = st.number_input("Stress Level (1 = Low, 5 = High)", 1, 5, 3)
study_satisfaction = st.number_input("Study Satisfaction (1 = Low, 5 = High)", 1, 5, 3)
social_activity = st.number_input("Social Activity (1 = Low, 5 = High)", 1, 5, 3)

# --- Compute Mental Health Score (Auto) ---
mental_health = (
    (sleep_hours / 8) * 3 +
    ((6 - stress) / 5) * 3 +
    (study_satisfaction / 5) * 2 +
    (social_activity / 5) * 2
)

mental_health = round(max(1, min(10, mental_health)), 2)

st.info(f"🧠 Calculated Mental Health Score: {mental_health}/10")

# --- Part-time Job ---
part_time_job = st.selectbox("Part-time Job", ["No", "Yes"])
ptj_encoded = 1 if part_time_job == "Yes" else 0


# --- Prediction ---
if st.button("Predict Performance"):
    input_data = np.array([[study_hours, attendance, mental_health, sleep_hours, ptj_encoded]])
    prediction = model.predict(input_data)[0]
    
    prediction = max(0, min(100, prediction))
    st.success(f"📊 Predicted Performance Score: {prediction:.2f}")

    # --- AI Suggestions using Gemini ---
    with st.spinner("🤖 Generating personalized AI suggestions..."):
        prompt = f"""
        You are an educational performance coach AI.
        A student has the following data:
        - Study Hours per Day: {study_hours}
        - Attendance Percentage: {attendance}
        - Mental Health Score: {mental_health}/10
        - Sleep Hours: {sleep_hours}
        - Stress Level: {stress}/5
        - Study Satisfaction: {study_satisfaction}/5
        - Social Activity: {social_activity}/5
        - Part-time Job: {"Yes" if ptj_encoded == 1 else "No"}
        - Predicted Performance Score: {prediction:.2f}

        Based on this information, give a detailed but simple improvement plan.
        Include:
        1. Study routine suggestions
        2. Mental health/wellbeing advice
        3. Time management tips
        4. Sleep optimization
        5. Specific suggestions if the student has a part-time job
        Write in a friendly and motivational tone but do not add any extra lines just the points written up.
        """

        model_gemini = genai.GenerativeModel("models/gemma-4-26b-a4b-it")
        response = model_gemini.generate_content(prompt)
        ai_suggestion = response.text.strip()
        # Remove obvious reasoning junk at the beginning
        junk_patterns = [
            r"Role:.*?(?=1\.)",
            r"Input Data:.*?(?=1\.)",
            r"Requirements:.*?(?=1\.)",
            r"Constraint:.*?(?=1\.)",
            r"Self-Correction.*?(?=1\.)",
        ]

        for pattern in junk_patterns:
            ai_suggestion = re.sub(
                pattern,
                "",
                ai_suggestion,
                flags=re.DOTALL | re.IGNORECASE
            )

        # Find all major numbered sections
        matches = re.findall(
            r"(1\..*?)(?=1\.|$)",
            ai_suggestion,
            flags=re.DOTALL
        )

        # Keep the LAST generated full answer
        if matches:
            ai_suggestion = matches[-1].strip()

        # Final cleanup
        ai_suggestion = re.sub(r"\n\s*\n", "\n\n", ai_suggestion)

        
        st.subheader("💡 AI Suggestions to Improve Performance")
        st.markdown(ai_suggestion)
st.success('Want to enhance Study With AI')

if "show_helper" not in st.session_state:
    st.session_state.show_helper = False

if st.button("🌐 Study Helper"):
    st.session_state.show_helper = True

if st.session_state.show_helper:
    BACKEND_URL = "https://webscarping-app-2.onrender.com"  # Flask

    # st.set_page_config(page_title="AI Notes Maker", layout="wide")
    st.title("📚 AI Notes Maker")

    st.write("Paste your topic URL and questions. Maximum 3 questions at a time.")

    url = st.text_input("Webpage URL (GfG, TutorialsPoint, etc.)")

    questions_input = st.text_area(
        "Questions (one per line)",
        height=200,
        placeholder="What is deadlock?\nExplain Banker's algorithm.\nDefine process and thread.",
    )

    if "page_text" not in st.session_state:
        st.session_state.page_text = ""
    if "qa" not in st.session_state:
        st.session_state.qa = []
    if "generated_questions" not in st.session_state:
        st.session_state.generated_questions = []

    if "selected_questions" not in st.session_state:
        st.session_state.selected_questions = []


    col1, col2 = st.columns(2)

    with col1:
        if st.button("1️⃣ Scrape Page Text"):
            if not url:
                st.error("Please enter a URL.")
            else:
                with st.spinner("Scraping page..."):
                    try:
                        resp = requests.post(f"{BACKEND_URL}/scrape", json={"url": url})
                        data = resp.json()
                        if resp.status_code == 200:
                            st.session_state.page_text = data["pageText"]
                            st.success("Page text extracted!")
                            st.text_area(
                                "Extracted text (preview)",
                                st.session_state.page_text[:3000],
                                height=300,
                            )
                        else:
                            st.error(f"Error: {data.get('error')}")
                    except Exception as e:
                        st.error(f"Request failed: {e}")

    with col2:
        if st.button("2️⃣ Generate Answers with Gemini"):
            if not st.session_state.page_text:
                st.error("Scrape the page first (step 1).")
            else:
                questions = [
                    q.strip() for q in questions_input.splitlines() if q.strip()
                ]
                if not questions:
                    st.error("Please enter at least one question.")
                else:
                    with st.spinner("Calling Gemini to answer questions..."):
                        try:
                            resp = requests.post(
                                f"{BACKEND_URL}/answer-questions",
                                json={
                                    "pageText": st.session_state.page_text,
                                    "questions": questions,
                                },
                            )
                            print(resp.json())
                            data = resp.json()
                            if resp.status_code == 200:
                                st.session_state.qa = data["qa"]
                                st.success("Answers generated!")
                            else:
                                st.error(f"Error: {data.get('error')}")
                        except Exception as e:
                            st.error(f"Request failed: {e}")
                            

    st.markdown("---")
    st.subheader("🧠 Generate Questions from This Page. ")

    col1, col2, col3 = st.columns(3)

    with col1:
        num_questions = st.number_input(
            "Number of questions",
            min_value=1,
            max_value=20,
            value=5
        )

    with col2:
        marks = st.selectbox(
            "Marks level",
            [5, 10, 15]
        )

    with col3:
        difficulty = st.selectbox(
            "Difficulty",
            ["easy", "exam", "hard"]
        )

    if st.button("📝 Generate Questions"):
        if not st.session_state.page_text:
            st.error("Scrape the page first.")
        else:
            with st.spinner("Generating questions......."):
                resp = requests.post(
                    f"{BACKEND_URL}/generate-questions",
                    json={
                        "pageText": st.session_state.page_text,
                        "num_questions": num_questions,
                        "marks": marks,
                        "difficulty": difficulty
                    }
                )
                print(resp.json())

                if resp.status_code == 200:
                    st.session_state.generated_questions = resp.json()["questions"]
                    st.success("Questions generated! Select the ones you want to use below.")
                else:
                    st.error("Failed to generate questions")
                    st.code(resp.text)
    if st.session_state.generated_questions:
        st.markdown("### 📋 Generated Questions")

        selected = []

        for i, q in enumerate(st.session_state.generated_questions):
            checked = st.text(q)
            if checked:
                selected.append(q)

        st.session_state.selected_questions = selected



    st.markdown("---")
    st.subheader("📄 Generated Notes")
    if st.session_state.qa:
        for i, item in enumerate(st.session_state.qa, start=1):
            st.markdown(f"### Q{i}. {str(item['question'])}")
            if not item.get("found", True):
                st.markdown("**⚠ Not clearly available in the given page.**")
            st.write(item["answer"])
            with st.expander("Source snippet from page"):
                st.write(item.get("source_snippet", ""))

        # Export DOCX
        if st.button("⬇️ Download as DOCX"):
            with st.spinner("Generating DOCX..."):
                try:
                    resp = requests.post(
                        f"{BACKEND_URL}/export-docx",
                        json={
                            "qa": st.session_state.qa,
                            "title": "Study Notes",
                        },
                    )
                    if resp.status_code == 200:
                        st.download_button(
                            "Download File",
                            data=resp.content,
                            file_name="study_notes.docx",
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        )
                    else:
                        data = resp.json()
                        st.error(f"Error: {data.get('error')}")
                except Exception as e:
                    st.error(f"Request failed: {e}")
    else:
        st.info("Run steps 1 and 2 to see generated notes here.")
