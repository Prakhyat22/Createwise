from gtts import gTTS
import uuid

def dictate_lesson(text):
    tts = gTTS(text=text, lang='en')
    filename = f"audio_{uuid.uuid4().hex}.mp3"
    tts.save(filename)
    return filename
