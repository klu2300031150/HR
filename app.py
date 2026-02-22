import streamlit as st
from bias_detector import (
    clean_text,
    detect_bias,
    calculate_bias_score,
    highlight_text,
    read_uploaded_file,
)

st.set_page_config(page_title="HR Bias Detector", layout="wide")

st.title("HR Bias Detector in Job Descriptions")

uploaded_file = st.file_uploader(
    "Upload Job Description",
    type=["txt", "doc", "docx", "pdf"],
)

# If a file is uploaded, extract text; otherwise allow manual input
extracted_text = ""
if uploaded_file is not None:
    extracted_text = read_uploaded_file(uploaded_file)

text = st.text_area("Paste a job description to analyze:", value=extracted_text, height=300)

if st.button("Analyze"):
    if not text.strip():
        st.warning("Please enter job description text to analyze.")
    else:
        detected = detect_bias(text)
        score = calculate_bias_score(text, detected)

        # Determine bias level
        if score <= 2:
            level = "Low"
        elif score <= 8:
            level = "Medium"
        else:
            level = "High"

        st.subheader("Bias Score")
        st.metric(label="Bias (%)", value=f"{score}")
        st.write("**Bias level:**", level)

        st.subheader("Detected biased words")
        if detected:
            for item in detected:
                st.write(f"- **{item['word']}** → {item['suggestion']} (occurrences: {item['count']})")
        else:
            st.success("No biased words detected.")

        st.subheader("Highlighted text")
        st.markdown(highlight_text(text, detected), unsafe_allow_html=True)
