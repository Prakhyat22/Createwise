import openai
import os
from fpdf import FPDF
import uuid

openai.api_key = os.getenv("OPENAI_API_KEY")

def explain_lesson(text):
    prompt = f"""
You are a helpful teacher who explains technical content to students.

- Read the following content
- Identify each program or topic
- For each one, write a short, simple explanation
- Use bullet points
- DO NOT explain code line by line
- Explain what it does, and why it's useful

Content:
{text}
"""
    response = openai.ChatCompletion.create(
        model="gpt-4",  # or use "gpt-3.5-turbo"
        messages=[{"role": "user", "content": prompt}]
    )
    explanation = response.choices[0].message.content.strip()

    # Create PDF from explanation
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    for line in explanation.split('\n'):
        pdf.multi_cell(0, 10, line)

    filename = f"explanation_{uuid.uuid4().hex[:8]}.pdf"
    filepath = os.path.join("generated", filename)
    os.makedirs("generated", exist_ok=True)
    pdf.output(filepath)

    return explanation, filepath
