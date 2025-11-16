import os
import uuid
from io import BytesIO
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from openai import OpenAI
import fitz  # PyMuPDF
import docx
from gtts import gTTS
import google.generativeai as genai

# ---------- ENV & OPENAI ----------
dotenv_path = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(dotenv_path=dotenv_path)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("OPENAI_API_KEY not set. Create .env next to main.py with OPENAI_API_KEY=...")

client = OpenAI(api_key=OPENAI_API_KEY)

# ---------- FASTAPI ----------
app = FastAPI(title="WriteWise API", version="1.0")

# Allow everything locally (you can lock this down later)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"], allow_credentials=True
)

# Ensure static folder exists (for audio files, favicon, etc.)
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# ---------- HELPERS ----------
def extract_text_from_upload(file: UploadFile) -> str:
    try:
        filename = (file.filename or "").lower()
        if filename.endswith(".pdf"):
            data = file.file.read()
            pdf = fitz.open(stream=data, filetype="pdf")
            pages = [p.get_text() for p in pdf]
            return "\n".join(pages).strip()
        elif filename.endswith(".docx"):
            data = file.file.read()
            doc = docx.Document(BytesIO(data))
            return "\n".join(p.text for p in doc.paragraphs).strip()
        elif filename.endswith(".txt"):
            return file.file.read().decode("utf-8", errors="ignore").strip()
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type. Use PDF, DOCX or TXT.")
    finally:
        try:
            file.file.close()
        except Exception:
            pass

# def gpt_call(prompt: str) -> str:
#     try:
#         resp = client.chat.completions.create(
#             model="gpt-4o-mini",  # you can switch to "gpt-4o" if needed
#             messages=[
#                 {"role": "system", "content": "You are a helpful teaching assistant."},
#                 {"role": "user", "content": prompt}
#             ],
#             temperature=0.7,
#             max_tokens=800
#         )
#         return resp.choices[0].message.content.strip()
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"OpenAI error: {e}")

genai.configure(api_key="AIzaSyCe-6UTcznPOiD1bgVUQcRIa5kZszKSOvc")

def gpt_call(prompt: str) -> str:
    try:
        # Initialize the Gemini model
        model = genai.GenerativeModel("gemini-2.5-flash")  # or "gemini-1.5-pro" for more capability
        
        # Generate response
        response = model.generate_content(prompt)
        
        # Return the text part of the response
        return response.text.strip()
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gemini API error: {e}")

# ---------- ENDPOINTS ----------

@app.post("/upload/")
async def upload(file: UploadFile = File(...)):
    text = extract_text_from_upload(file)
    return {"text": text}

@app.post("/explain/")
async def explain(text: str = Form(...)):
    print("AAYO")
    print(text)
    prompt = f"Explain this lesson in simple terms for a student:\n\n{text}"
    return {"explanation": gpt_call(prompt)}

@app.post("/vocabulary/")
async def vocab(text: str = Form(...)):
    prompt = (
        "Identify up to 10 difficult words in the text. For each word, give a simple definition and a short example sentence.\n\n"
        f"{text}"
    )
    return {"vocabulary": gpt_call(prompt)}

@app.post("/writing-prompts/")
async def prompts(text: str = Form(...)):
    prompt = f"Create 3 creative or guided writing prompts based on this lesson. Return a numbered list:\n\n{text}"
    return {"prompts": gpt_call(prompt)}

@app.post("/evaluate/")
async def evaluate(
    lesson: str = Form(...),
    prompt_text: str = Form(...),
    student_text: str = Form(...),
):
    prompt = f"""
Evaluate this student writing for grammar, coherence, creativity, and relevance to the prompt and lesson.

Return:
- Strengths
- Issues
- Specific improvement suggestions
- Optional score out of 10

Lesson: {lesson}
Prompt: {prompt_text}
Student Writing: {student_text}
"""
    return {"feedback": gpt_call(prompt)}

@app.post("/dictate/")
async def dictate(text: str = Form(...)):
    text = (text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text is empty.")

    audio_name = f"lesson_audio_{uuid.uuid4().hex}.mp3"
    audio_path = os.path.join("static", audio_name)
    try:
        gTTS(text).save(audio_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS failed: {e}")

    # ✅ Return actual MP3 file in response
    return FileResponse(audio_path, media_type="audio/mpeg", filename=audio_name)
