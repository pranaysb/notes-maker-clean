import os
from mistralai import Mistral
from groq import Groq
from docx import Document

# ---------------- CONFIG ----------------
IMAGE_FOLDER = "images"
OUTPUT_FILE = "cleaned_notes.docx"

# ----------------------------------------
mistral_client = Mistral(api_key=os.environ["MISTRAL_API_KEY"])
groq_client = Groq(api_key=os.environ["GROQ_API_KEY"])

# ----------------------------------------
def extract_text_from_images():
    all_text = []

    image_files = sorted([
        f for f in os.listdir(IMAGE_FOLDER)
        if f.lower().endswith((".png", ".jpg", ".jpeg"))
    ])

    for idx, image_name in enumerate(image_files, 1):
        print(f"📸 Processing image {idx}/{len(image_files)}: {image_name}")

        image_path = os.path.join(IMAGE_FOLDER, image_name)

        uploaded_file = mistral_client.files.upload(
            file={
                "file_name": image_name,
                "content": open(image_path, "rb"),
            },
            purpose="ocr"
        )

        response = mistral_client.ocr.process(
            model="mistral-ocr-latest",
            document={
                "type": "file",
                "file_id": uploaded_file.id
            }
        )

        for page in response.pages:
            if page.markdown:
                all_text.append(page.markdown)

    return "\n\n".join(all_text)


def clean_with_groq(raw_text):
    system_prompt = """You are an OCR post-processing assistant.

Clean and structure the text.
Do NOT add new information.
Preserve meaning, headings, numbering, and formatting.
"""

    response = groq_client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": raw_text}
        ],
        temperature=0.05,
        max_tokens=4096,
    )

    return response.choices[0].message.content


def save_docx(text, filename):
    doc = Document()
    doc.add_heading("Cleaned Notes", level=1)

    for line in text.split("\n"):
        doc.add_paragraph(line)

    doc.save(filename)


# ---------------- RUN PIPELINE ----------------
raw_text = extract_text_from_images()
cleaned_text = clean_with_groq(raw_text)
save_docx(cleaned_text, OUTPUT_FILE)

print(f"\n✅ Done! Output saved as: {OUTPUT_FILE}")