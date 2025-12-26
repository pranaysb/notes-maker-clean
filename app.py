import streamlit as st
import os
from mistralai import Mistral
from groq import Groq
from docx import Document

# ---------------- CONFIG ----------------
MISTRAL_API_KEY = os.environ["MISTRAL_API_KEY"]
GROQ_API_KEY = os.environ["GROQ_API_KEY"]

mistral = Mistral(api_key=MISTRAL_API_KEY)
groq = Groq(api_key=GROQ_API_KEY)

# ---------------- UI ----------------
st.set_page_config(page_title="Notes to DOC", layout="centered")
st.title("📄 Notes to Document")
st.write("Upload images → Get a clean DOC file")

uploaded_files = st.file_uploader(
    "Upload images (JPG / PNG)",
    type=["jpg", "jpeg", "png"],
    accept_multiple_files=True
)

# ---------------- OCR ----------------
def extract_text(images):
    all_text = []

    for img in images:
        uploaded = mistral.files.upload(
            file={
                "file_name": img.name,
                "content": img.read(),
            },
            purpose="ocr"
        )

        response = mistral.ocr.process(
            model="mistral-ocr-latest",
            document={
                "type": "file",
                "file_id": uploaded.id
            }
        )

        for page in response.pages:
            if page.markdown:
                all_text.append(page.markdown)

    return "\n\n".join(all_text)


# ---------------- CLEAN TEXT ----------------
def clean_text(text):
    system_prompt = """
You are an OCR post-processing assistant.

Do NOT add new information.
Fix spelling, grammar, and structure.
Preserve meaning exactly.
"""

    response = groq.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text}
        ],
        temperature=0.05,
        max_tokens=4096,
    )

    return response.choices[0].message.content


# ---------------- DOC GENERATION ----------------
def create_doc(text):
    doc = Document()
    doc.add_heading("Cleaned Notes", level=1)

    for line in text.split("\n"):
        doc.add_paragraph(line)

    file_path = "cleaned_notes.docx"
    doc.save(file_path)
    return file_path


# ---------------- MAIN FLOW ----------------
if uploaded_files:
    if st.button("✨ Generate Document"):
        with st.spinner("Processing..."):
            raw_text = extract_text(uploaded_files)
            cleaned = clean_text(raw_text)
            doc_path = create_doc(cleaned)

        st.success("Done!")
        with open(doc_path, "rb") as f:
            st.download_button(
                label="📥 Download DOC",
                data=f,
                file_name="cleaned_notes.docx"
            )