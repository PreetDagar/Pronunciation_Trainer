import asyncio
import os
import random
import subprocess
import tempfile
import tkinter as tk
from difflib import SequenceMatcher
from tkinter import ttk, messagebox

import edge_tts
import speech_recognition as sr


# Speech-recognition language tags supported by Google's web speech service.
LANGUAGES = {
    "English": {
        "code": "en-US",
        "sentences": [
            "Practice makes progress.",
            "The quick brown fox jumps over the lazy dog.",
            "I would like to improve my pronunciation.",
            "Learning a language takes patience and practice.",
            "Please speak clearly and at a steady pace.",
        ],
    },
    "Hindi": {
        "code": "hi-IN",
        "sentences": [
            "नमस्ते, आप कैसे हैं?",
            "मुझे हिंदी बोलने का अभ्यास करना है।",
            "आज मौसम बहुत अच्छा है।",
            "धीरे और साफ़ बोलने का अभ्यास करें।",
            "नियमित अभ्यास से सुधार होता है।",
        ],
    },
    "Punjabi": {
        "code": "pa-IN",
        "sentences": [
            "ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਤੁਸੀਂ ਕਿਵੇਂ ਹੋ?",
            "ਮੈਂ ਪੰਜਾਬੀ ਬੋਲਣ ਦਾ ਅਭਿਆਸ ਕਰਨਾ ਚਾਹੁੰਦਾ ਹਾਂ।",
            "ਅੱਜ ਮੌਸਮ ਬਹੁਤ ਵਧੀਆ ਹੈ।",
            "ਹੌਲੀ ਅਤੇ ਸਾਫ਼ ਬੋਲਣ ਦਾ ਅਭਿਆਸ ਕਰੋ।",
            "ਨਿਯਮਿਤ ਅਭਿਆਸ ਨਾਲ ਸੁਧਾਰ ਹੁੰਦਾ ਹੈ।",
        ],
    },
    "Spanish": {
        "code": "es-ES",
        "sentences": [
            "Hola, ¿cómo estás?",
            "Quiero mejorar mi pronunciación.",
            "La práctica diaria ayuda a aprender.",
            "Por favor, habla despacio y con claridad.",
        ],
    },
    "French": {
        "code": "fr-FR",
        "sentences": [
            "Bonjour, comment allez-vous ?",
            "Je veux améliorer ma prononciation.",
            "La pratique quotidienne aide à progresser.",
            "Veuillez parler lentement et clairement.",
        ],
    },
    "German": {
        "code": "de-DE",
        "sentences": [
            "Hallo, wie geht es dir?",
            "Ich möchte meine Aussprache verbessern.",
            "Regelmäßiges Üben hilft beim Lernen.",
            "Bitte sprechen Sie langsam und deutlich.",
        ],
    },
}


# These Edge TTS voice IDs were confirmed in the user's installed voice list.
# Punjabi was not present in that list, so it is intentionally not mapped.
NEURAL_VOICES = {
    "English": "en-IN-NeerjaNeural",
    "Hindi": "hi-IN-SwaraNeural",
    "Spanish": "es-ES-ElviraNeural",
    "French": "fr-FR-DeniseNeural",
    "German": "de-DE-KatjaNeural",
}


def similarity(a, b):
    """Return text similarity; this is not a phonetic/accent measurement."""
    a = " ".join(a.casefold().split())
    b = " ".join(b.casefold().split())
    return SequenceMatcher(None, a, b).ratio() * 100


class PronunciationTrainerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Multilingual Pronunciation Trainer")
        self.root.geometry("850x560")
        self.root.minsize(680, 460)

        self.recognizer = sr.Recognizer()
        self.total_score = 0
        self.attempts = 0
        self.language_var = tk.StringVar(value="English")

        header = ttk.Frame(root, padding=12)
        header.pack(fill="x")

        ttk.Label(header, text="Language:").pack(side="left")
        self.language_box = ttk.Combobox(
            header,
            textvariable=self.language_var,
            values=list(LANGUAGES.keys()),
            state="readonly",
            width=14,
        )
        self.language_box.pack(side="left", padx=(6, 18))
        self.language_box.bind(
            "<<ComboboxSelected>>", self.change_language
        )

        self.score_label = ttk.Label(
            header, text="Score: 0/0 (0%)"
        )
        self.score_label.pack(side="right")

        main = ttk.Frame(root, padding=(12, 0, 12, 12))
        main.pack(fill="both", expand=True)

        ttk.Label(main, text="Practice sentence").pack(
            anchor="w", pady=(8, 3)
        )
        self.sentence_text = tk.Text(
            main, height=4, wrap="word", font=("Arial", 16)
        )
        self.sentence_text.pack(fill="x", pady=(0, 10))

        ttk.Label(
            main, text="Text recognized from your speech"
        ).pack(anchor="w")
        self.user_text = tk.Text(
            main, height=4, wrap="word", font=("Arial", 14), fg="blue"
        )
        self.user_text.pack(fill="x", pady=(3, 10))

        self.accuracy_label = ttk.Label(
            main, text="Text similarity: —", font=("Arial", 14, "bold")
        )
        self.accuracy_label.pack(anchor="w", pady=(0, 10))

        buttons = ttk.Frame(main)
        buttons.pack(fill="x", pady=4)

        ttk.Button(
            buttons,
            text="▶ Play sentence",
            command=self.play_pronunciation,
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            buttons,
            text="🎤 Record",
            command=self.record_pronunciation,
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            buttons,
            text="Next sentence ➜",
            command=self.load_random_sentence,
        ).pack(side="right")

        self.status_label = ttk.Label(
            main, text="", wraplength=780
        )
        self.status_label.pack(anchor="w", pady=(12, 0))

        self.load_random_sentence()

    def change_language(self, _event=None):
        self.load_random_sentence()
        lang = self.language_var.get()
        self.status_label.config(
            text=(
                f"Selected {lang}. Speech recognition uses "
                f"{LANGUAGES[lang]['code']}. Text similarity is a "
                "practice aid, not a full accent assessment."
            )
        )

    def load_random_sentence(self):
        lang = self.language_var.get()
        sentence = random.choice(LANGUAGES[lang]["sentences"])

        self.sentence_text.delete("1.0", tk.END)
        self.sentence_text.insert(tk.END, sentence)
        self.user_text.delete("1.0", tk.END)
        self.accuracy_label.config(text="Text similarity: —")
        self.status_label.config(text=f"Ready to practice in {lang}.")

    def play_pronunciation(self):
        sentence = self.sentence_text.get("1.0", tk.END).strip()
        lang = self.language_var.get()

        if not sentence:
            messagebox.showwarning(
                "No sentence",
                "Please select or enter a sentence first.",
            )
            return

        voice = NEURAL_VOICES.get(lang)
        if voice is None:
            messagebox.showinfo(
                "Punjabi voice unavailable",
                "No Punjabi voice was found in the Edge TTS voice list "
                "available in your current setup.\n\n"
                "Punjabi sentence selection and microphone recognition "
                "are still available. Playback for the other five "
                "languages uses Edge TTS.",
            )
            self.status_label.config(
                text="Punjabi playback is not configured; recording is available."
            )
            return

        audio_path = None

        try:
            self.status_label.config(
                text=f"Generating {lang} speech... Please wait."
            )
            self.root.update_idletasks()

            with tempfile.NamedTemporaryFile(
                suffix=".mp3", delete=False
            ) as audio_file:
                audio_path = audio_file.name

            async def generate_speech():
                communicate = edge_tts.Communicate(
                    text=sentence,
                    voice=voice,
                )
                await communicate.save(audio_path)

            asyncio.run(generate_speech())

            self.status_label.config(
                text=f"Playing {lang} pronunciation..."
            )
            self.root.update_idletasks()

            subprocess.run(["afplay", audio_path], check=True)

            self.status_label.config(
                text=f"Finished playing the {lang} sentence."
            )

        except Exception as exc:
            messagebox.showerror(
                "Speech playback error",
                "Could not generate or play speech.\n\n"
                f"Details: {exc}\n\n"
                "Check your internet connection and confirm that "
                "the Edge TTS voice is available.",
            )
            self.status_label.config(text="Speech playback failed.")

        finally:
            if audio_path and os.path.exists(audio_path):
                try:
                    os.remove(audio_path)
                except OSError:
                    pass

    def record_pronunciation(self):
        lang = self.language_var.get()
        self.user_text.delete("1.0", tk.END)
        self.user_text.insert(
            tk.END, "Listening... Speak the full sentence."
        )
        self.root.update_idletasks()

        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(
                    source, duration=0.5
                )
                audio = self.recognizer.listen(
                    source, timeout=5, phrase_time_limit=20
                )

            spoken = self.recognizer.recognize_google(
                audio, language=LANGUAGES[lang]["code"]
            )
            target = self.sentence_text.get("1.0", tk.END).strip()
            score = similarity(spoken, target)

            self.user_text.delete("1.0", tk.END)
            self.user_text.insert(tk.END, spoken)
            self.accuracy_label.config(
                text=f"Text similarity: {score:.1f}%"
            )

            self.attempts += 1
            if score >= 85:
                self.total_score += 1

            pct = 100 * self.total_score / self.attempts
            self.score_label.config(
                text=(
                    f"Score: {self.total_score}/{self.attempts} "
                    f"({pct:.1f}%)"
                )
            )

            if score >= 85:
                status = "Good work!"
            else:
                status = (
                    "Try again: listen to the sentence and repeat it. "
                    "The percentage compares recognized text, not actual "
                    "accent quality."
                )
            self.status_label.config(text=status)

        except sr.WaitTimeoutError:
            self.user_text.delete("1.0", tk.END)
            self.user_text.insert(
                tk.END, "No speech detected before timeout. Try again."
            )

        except sr.UnknownValueError:
            self.user_text.delete("1.0", tk.END)
            self.user_text.insert(
                tk.END,
                "Speech was not understood. Try speaking more clearly.",
            )

        except sr.RequestError as exc:
            messagebox.showerror(
                "Speech recognition service error", str(exc)
            )

        except Exception as exc:
            messagebox.showerror(
                "Recording error",
                f"{exc}\n\nCheck microphone permission and make sure "
                "PyAudio is installed in your project environment.",
            )


if __name__ == "__main__":
    root = tk.Tk()
    app = PronunciationTrainerGUI(root)
    root.mainloop()
