import asyncio
import csv
import os
import random
import subprocess
import tempfile
import threading
from datetime import datetime
from difflib import SequenceMatcher
import sys
from pathlib import Path
import tkinter.messagebox as messagebox

import customtkinter as ctk
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from modules.custom_practice import CustomPracticeWindow

import edge_tts
import speech_recognition as sr
from gtts import gTTS


try:
    import eng_to_ipa as ipa
except ImportError:
    ipa = None

# ----------------------------- Configuration -----------------------------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

BG = "#0B1020"
PANEL = "#141B2D"
PANEL_ALT = "#1B2540"
PURPLE = "#8B5CF6"
PURPLE_HOVER = "#7C3AED"
TEXT = "#F3F4F6"
MUTED = "#A5B4CF"
GREEN = "#34D399"
BORDER = "#2B3653"

LANGUAGES = {
    "English": {"code": "en-US", "voice": "en-IN-NeerjaNeural", "sentences": [
        "Tom replied in the negative.", "Practice makes progress every day.",
        "The quick brown fox jumps over the lazy dog.", "Please speak clearly and at a steady pace.",
        "Learning a language takes patience and practice."]},
    "Hindi": {"code": "hi-IN", "voice": "hi-IN-SwaraNeural", "sentences": [
        "आप कैसे हैं?", "मुझे नई भाषाएँ सीखना पसंद है।", "कृपया धीरे और स्पष्ट बोलिए।",
        "अभ्यास से आत्मविश्वास बढ़ता है।", "आज मौसम बहुत अच्छा है।"]},
    "Punjabi": {"code": "pa-IN", "voice": None, "sentences": [
        "ਸਤ ਸ੍ਰੀ ਅਕਾਲ। ਤੁਸੀਂ ਕਿਵੇਂ ਹੋ?", "ਮੈਨੂੰ ਨਵੀਆਂ ਭਾਸ਼ਾਵਾਂ ਸਿੱਖਣਾ ਪਸੰਦ ਹੈ।",
        "ਕਿਰਪਾ ਕਰਕੇ ਹੌਲੀ ਅਤੇ ਸਾਫ਼ ਬੋਲੋ।", "ਅਭਿਆਸ ਨਾਲ ਆਤਮ ਵਿਸ਼ਵਾਸ ਵਧਦਾ ਹੈ।",
        "ਅੱਜ ਮੌਸਮ ਬਹੁਤ ਵਧੀਆ ਹੈ।"]},
    "Spanish": {"code": "es-ES", "voice": "es-ES-ElviraNeural", "sentences": [
        "Hola, ¿cómo estás?", "Me gusta aprender idiomas nuevos.",
        "Por favor, habla despacio y con claridad.", "La práctica mejora la pronunciación.",
        "Hoy hace un día muy bonito."]},
    "French": {"code": "fr-FR", "voice": "fr-FR-DeniseNeural", "sentences": [
        "Bonjour, comment allez-vous ?", "J'aime apprendre de nouvelles langues.",
        "Parlez lentement et clairement, s'il vous plaît.", "La pratique améliore la prononciation.",
        "Il fait très beau aujourd'hui."]},
    "German": {"code": "de-DE", "voice": "de-DE-KatjaNeural", "sentences": [
        "Hallo, wie geht es dir?", "Ich lerne gerne neue Sprachen.",
        "Bitte sprechen Sie langsam und deutlich.", "Übung verbessert die Aussprache.",
        "Heute ist das Wetter sehr schön."]},
}

# ------------------------ Load the 12,000-sentence bank -------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SENTENCE_FILE = os.path.join(BASE_DIR, "practice_sentences_6_languages.csv")

try:
    sentence_bank = {language: [] for language in LANGUAGES}

    with open(SENTENCE_FILE, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        required_columns = {"language", "sentence"}
        if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
            raise ValueError(
                "CSV must contain 'language' and 'sentence' columns."
            )

        for row in reader:
            language = (row.get("language") or "").strip()
            sentence = (row.get("sentence") or "").strip()
            if language in sentence_bank and sentence:
                sentence_bank[language].append(sentence)

    for language, sentences in sentence_bank.items():
        # Keep the old built-in sentences as a fallback if a CSV language is absent.
        if len(sentences) < 2000:
            raise ValueError(
                f"{language} has only {len(sentences)} sentences; expected 2,000."
            )
        LANGUAGES[language]["sentences"] = sentences[:2000]

    print("Loaded 2,000 practice sentences per language (12,000 total).")

except (OSError, KeyError, ValueError, csv.Error) as error:
    raise RuntimeError(
        "Could not load the practice sentence dataset.\n"
        f"Expected file: {SENTENCE_FILE}\n"
        f"Details: {error}\n"
        "Place practice_sentences_6_languages.csv next to gui_trainer.py."
    ) from error


class PronunciationTrainer(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SpeakWise | Multilingual Pronunciation Trainer")
        self.geometry("1120x800")
        self.minsize(900, 680)
        self.configure(fg_color=BG)

        self.language = ctk.StringVar(value="English")
        self.sentence = ""
        self.history = []
        self.attempts = 0
        self.scores = []
        self.busy = False
        self.last_score = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._build_header()
        self._build_dashboard()
        self._build_main_area()
        self._build_footer()
        self.next_sentence(first=True)
        self._refresh_dashboard()

    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=26, pady=(22, 14))
        header.grid_columnconfigure(0, weight=1)
        brand = ctk.CTkFrame(header, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            brand, text="SpeakWise",
            font=ctk.CTkFont(size=28, weight="bold"), text_color=TEXT
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand, text="MULTILINGUAL PRONUNCIATION TRAINER",
            font=ctk.CTkFont(size=10, weight="bold"), text_color=MUTED
        ).pack(anchor="w", pady=(1, 0))

        langbox = ctk.CTkFrame(
            header, fg_color=PANEL, corner_radius=12,
            border_width=1, border_color=BORDER
        )
        langbox.grid(row=0, column=1, sticky="e")
        ctk.CTkLabel(
            langbox, text="PRACTICE LANGUAGE", text_color=MUTED,
            font=ctk.CTkFont(size=10, weight="bold")
        ).pack(anchor="w", padx=12, pady=(8, 0))
        self.language_menu = ctk.CTkOptionMenu(
            langbox, values=list(LANGUAGES.keys()), variable=self.language,
            command=self._on_language_change, fg_color=PANEL_ALT,
            button_color=PURPLE, button_hover_color=PURPLE_HOVER,
            dropdown_fg_color=PANEL, text_color=TEXT, width=170
        )
        self.language_menu.pack(padx=10, pady=(2, 8))
        self.custom_practice_button = ctk.CTkButton(
            langbox, text="✎  Custom Practice", height=32,
            corner_radius=9, fg_color=PURPLE,
            hover_color=PURPLE_HOVER, text_color=TEXT,
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self.open_custom_practice
        )
        self.custom_practice_button.pack(
            padx=10, pady=(0, 9), fill="x"
        )

    def open_custom_practice(self):
        # Reuse the existing window if Custom Practice is already open.
        existing = getattr(self, "_custom_practice_window", None)
        if existing is not None:
            try:
                if existing.window.winfo_exists():
                    existing.window.lift()
                    existing.window.focus_force()
                    return
            except Exception:
                pass

        self._custom_practice_window = CustomPracticeWindow(self)

    def _build_dashboard(self):
        dash = ctk.CTkFrame(self, fg_color="transparent")
        dash.grid(row=1, column=0, sticky="ew", padx=26, pady=(0, 14))
        for col in range(3):
            dash.grid_columnconfigure(col, weight=1)
        self.attempt_value = self._metric_card(
            dash, 0, "TOTAL ATTEMPTS", "0", "Across this session"
        )
        self.best_value = self._metric_card(
            dash, 1, "BEST SIMILARITY", "—", "Your highest score"
        )
        self.average_value = self._metric_card(
            dash, 2, "AVERAGE SIMILARITY", "—", "Session average"
        )

    def _metric_card(self, parent, col, title, value, caption):
        card = ctk.CTkFrame(
            parent, fg_color=PANEL, corner_radius=16,
            border_width=1, border_color=BORDER
        )
        card.grid(
            row=0, column=col, sticky="ew",
            padx=(0 if col == 0 else 7, 0 if col == 2 else 7)
        )
        ctk.CTkLabel(
            card, text=title, text_color=MUTED,
            font=ctk.CTkFont(size=10, weight="bold")
        ).pack(anchor="w", padx=16, pady=(13, 2))
        value_label = ctk.CTkLabel(
            card, text=value, text_color=TEXT,
            font=ctk.CTkFont(size=27, weight="bold")
        )
        value_label.pack(anchor="w", padx=16)
        ctk.CTkLabel(
            card, text=caption, text_color=MUTED,
            font=ctk.CTkFont(size=11)
        ).pack(anchor="w", padx=16, pady=(0, 13))
        return value_label

    def _build_main_area(self):
        area = ctk.CTkFrame(self, fg_color="transparent")
        area.grid(row=2, column=0, sticky="nsew", padx=26, pady=(0, 14))
        area.grid_columnconfigure(0, weight=6)
        area.grid_columnconfigure(1, weight=5)
        area.grid_rowconfigure(0, weight=1)

        practice = ctk.CTkFrame(
            area, fg_color=PANEL, corner_radius=18,
            border_width=1, border_color=BORDER
        )
        practice.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        practice.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            practice, text="PRACTICE SESSION", text_color=MUTED,
            font=ctk.CTkFont(size=11, weight="bold")
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(20, 5))
        ctk.CTkLabel(
            practice, text="Listen. Speak. Improve.", text_color=TEXT,
            font=ctk.CTkFont(size=22, weight="bold")
        ).grid(row=1, column=0, sticky="w", padx=20)
        ctk.CTkLabel(
            practice,
            text="Read the sentence, listen to the example, then record your voice.",
            text_color=MUTED, font=ctk.CTkFont(size=12),
            wraplength=460, justify="left"
        ).grid(row=2, column=0, sticky="w", padx=20, pady=(5, 18))

        sentence_box = ctk.CTkFrame(
            practice, fg_color=PANEL_ALT, corner_radius=14
        )
        sentence_box.grid(
            row=3, column=0, sticky="ew", padx=18, pady=(0, 14)
        )
        ctk.CTkLabel(
            sentence_box, text="SENTENCE TO PRACTICE", text_color="#C4B5FD",
            font=ctk.CTkFont(size=10, weight="bold")
        ).pack(anchor="w", padx=16, pady=(14, 4))
        self.sentence_label = ctk.CTkLabel(
            sentence_box, text="", text_color=TEXT,
            font=ctk.CTkFont(size=21, weight="bold"),
            wraplength=450, justify="left"
        )
        self.sentence_label.pack(anchor="w", padx=16, pady=(0, 15), fill="x")
        self.ipa_label = ctk.CTkLabel(
            practice, text="", text_color=MUTED,
            font=ctk.CTkFont(size=12), wraplength=470, justify="left"
        )
        self.ipa_label.grid(
            row=4, column=0, sticky="w", padx=20, pady=(0, 10)
        )

        ctk.CTkLabel(
            practice, text="SESSION PROGRESS", text_color=MUTED,
            font=ctk.CTkFont(size=10, weight="bold")
        ).grid(row=5, column=0, sticky="w", padx=20)
        self.progress = ctk.CTkProgressBar(
            practice, progress_color=PURPLE, fg_color=PANEL_ALT, height=8
        )
        self.progress.grid(
            row=6, column=0, sticky="ew", padx=20, pady=(7, 4)
        )
        self.progress.set(0)
        self.progress_label = ctk.CTkLabel(
            practice, text="0 attempts", text_color=MUTED,
            font=ctk.CTkFont(size=11)
        )
        self.progress_label.grid(row=7, column=0, sticky="w", padx=20)

        controls = ctk.CTkFrame(practice, fg_color="transparent")
        controls.grid(
            row=8, column=0, sticky="ew", padx=18, pady=(18, 20)
        )
        controls.grid_columnconfigure((0, 1), weight=1)
        self.play_button = ctk.CTkButton(
            controls, text="▶  Play example", height=42, corner_radius=11,
            fg_color=PANEL_ALT, hover_color=BORDER, text_color=TEXT,
            command=self.play_pronunciation
        )
        self.play_button.grid(
            row=0, column=0, sticky="ew", padx=(0, 6), pady=(0, 8)
        )
        self.record_button = ctk.CTkButton(
            controls, text="●  Record my voice", height=42,
            corner_radius=11, fg_color=PURPLE,
            hover_color=PURPLE_HOVER, command=self.record_pronunciation
        )
        self.record_button.grid(
            row=0, column=1, sticky="ew", padx=(6, 0), pady=(0, 8)
        )
        self.next_button = ctk.CTkButton(
            controls, text="Next sentence  →", height=38, corner_radius=11,
            fg_color="transparent", border_width=1, border_color=BORDER,
            hover_color=PANEL_ALT, command=self.next_sentence
        )
        self.next_button.grid(
            row=1, column=0, columnspan=2, sticky="ew"
        )

        results = ctk.CTkFrame(
            area, fg_color=PANEL, corner_radius=18,
            border_width=1, border_color=BORDER
        )
        results.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        results.grid_columnconfigure(0, weight=1)
        results.grid_rowconfigure(6, weight=1)
        ctk.CTkLabel(
            results, text="YOUR RESULTS", text_color=MUTED,
            font=ctk.CTkFont(size=11, weight="bold")
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(20, 5))
        ctk.CTkLabel(
            results, text="Similarity score", text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold")
        ).grid(row=1, column=0, sticky="w", padx=18)
        score_row = ctk.CTkFrame(results, fg_color="transparent")
        score_row.grid(
            row=2, column=0, sticky="ew", padx=18, pady=(8, 12)
        )
        self.score_value = ctk.CTkLabel(
            score_row, text="—", text_color=PURPLE,
            font=ctk.CTkFont(size=38, weight="bold")
        )
        self.score_value.pack(side="left")
        self.score_message = ctk.CTkLabel(
            score_row, text="Complete an attempt to see your score.",
            text_color=MUTED, font=ctk.CTkFont(size=11),
            wraplength=170, justify="left"
        )
        self.score_message.pack(side="left", padx=(12, 0))
        ctk.CTkLabel(
            results, text="RECOGNIZED SPEECH", text_color=MUTED,
            font=ctk.CTkFont(size=10, weight="bold")
        ).grid(row=3, column=0, sticky="w", padx=18)
        self.recognized_box = ctk.CTkTextbox(
            results, height=76, fg_color=PANEL_ALT, border_width=0,
            corner_radius=10, text_color=TEXT,
            font=ctk.CTkFont(size=12), wrap="word"
        )
        self.recognized_box.grid(
            row=4, column=0, sticky="ew", padx=18, pady=(6, 16)
        )
        self.recognized_box.insert("1.0", "Your recognized words will appear here.")
        self.recognized_box.configure(state="disabled")
        ctk.CTkLabel(
            results, text="RECENT PRACTICE HISTORY", text_color=MUTED,
            font=ctk.CTkFont(size=10, weight="bold")
        ).grid(row=5, column=0, sticky="nw", padx=18)
        self.history_box = ctk.CTkTextbox(
            results, fg_color=PANEL_ALT, border_width=0,
            corner_radius=10, text_color=TEXT,
            font=ctk.CTkFont(size=11), wrap="word"
        )
        self.history_box.grid(
            row=6, column=0, sticky="nsew", padx=18, pady=(6, 18)
        )
        self.history_box.insert("1.0", "Your last five attempts will appear here.")
        self.history_box.configure(state="disabled")

    def _build_footer(self):
        self.status_label = ctk.CTkLabel(
            self, text="Ready to practice", text_color=MUTED,
            font=ctk.CTkFont(size=11)
        )
        self.status_label.grid(
            row=3, column=0, sticky="w", padx=28, pady=(0, 12)
        )

    def _on_language_change(self, _value=None):
        self.next_sentence(first=True)
        self._set_status(f"Language changed to {self.language.get()}")

    def next_sentence(self, first=False):
        choices = LANGUAGES[self.language.get()]["sentences"]
        new_sentence = random.choice(choices)
        if len(choices) > 1:
            while new_sentence == self.sentence:
                new_sentence = random.choice(choices)
        self.sentence = new_sentence
        self.sentence_label.configure(text=self.sentence)

        # The installed eng_to_ipa library supports English only.
        if ipa and self.language.get() == "English":
            try:
                ipa_text = ipa.convert(self.sentence)
                self.ipa_label.configure(
                    text=f"IPA guide: {ipa_text}" if ipa_text else ""
                )
            except Exception:
                self.ipa_label.configure(text="")
        else:
            self.ipa_label.configure(text="")

        self._set_status("New sentence ready" if not first else "Ready to practice")

    def play_pronunciation(self):
        if self.busy:
            return
        sentence, language = self.sentence, self.language.get()
        self._set_busy(True, "Preparing example audio…")
        threading.Thread(
            target=self._play_worker, args=(sentence, language), daemon=True
        ).start()

    def _play_worker(self, sentence, language):
        audio_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
                audio_path = tmp.name

            if language == "Punjabi":
                # Edge TTS Punjabi voice was not available in the installed voice list.
                gTTS(text=sentence, lang="pa").save(audio_path)
            else:
                voice = LANGUAGES[language]["voice"]

                async def generate():
                    communicate = edge_tts.Communicate(sentence, voice)
                    await communicate.save(audio_path)

                asyncio.run(generate())

            subprocess.run(["afplay", audio_path], check=True)
            self.after(0, lambda: self._finish_busy("Example audio played"))
        except Exception as exc:
            self.after(
                0, lambda err=str(exc): self._show_error("Audio playback failed", err)
            )
        finally:
            if audio_path and os.path.exists(audio_path):
                try:
                    os.remove(audio_path)
                except OSError:
                    pass

    def record_pronunciation(self):
        if self.busy:
            return
        sentence, language = self.sentence, self.language.get()
        self._set_busy(True, "Listening… speak after the prompt.")
        threading.Thread(
            target=self._record_worker, args=(sentence, language), daemon=True
        ).start()

    def _record_worker(self, sentence, language):
        recognizer = sr.Recognizer()
        try:
            with sr.Microphone() as source:
                self.after(0, lambda: self._set_status("Listening — speak now…"))
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = recognizer.listen(source, timeout=8, phrase_time_limit=15)

            self.after(0, lambda: self._set_status("Recognizing speech…"))
            spoken = recognizer.recognize_google(
                audio, language=LANGUAGES[language]["code"]
            )
            # This is text similarity from speech recognition, not a direct acoustic
            # measurement of accent or phoneme quality.
            score = round(
                SequenceMatcher(
                    None, sentence.casefold().strip(), spoken.casefold().strip()
                ).ratio() * 100
            )
            self.after(
                0,
                lambda s=spoken, sc=score, sent=sentence, lang=language:
                    self._show_result(sent, s, sc, lang)
            )
        except sr.WaitTimeoutError:
            self.after(
                0,
                lambda: self._show_error(
                    "No speech detected",
                    "Please try again and start speaking after clicking Record."
                )
            )
        except sr.UnknownValueError:
            self.after(
                0,
                lambda: self._show_error(
                    "Speech not understood",
                    "Try speaking a little more slowly and clearly."
                )
            )
        except sr.RequestError as exc:
            self.after(
                0, lambda err=str(exc): self._show_error("Speech recognition error", err)
            )
        except Exception as exc:
            self.after(
                0, lambda err=str(exc): self._show_error("Recording failed", err)
            )

    def _show_result(self, sentence, spoken, score, language):
        self.attempts += 1
        self.scores.append(score)
        self.last_score = score
        self.score_value.configure(
            text=f"{score}%", text_color=GREEN if score >= 85 else PURPLE
        )

        if score >= 90:
            msg = "Excellent match!"
        elif score >= 75:
            msg = "Good work — keep practicing."
        elif score >= 50:
            msg = "Getting there. Try once more."
        else:
            msg = "Try speaking more slowly."
        self.score_message.configure(text=msg)

        self.recognized_box.configure(state="normal")
        self.recognized_box.delete("1.0", "end")
        self.recognized_box.insert("1.0", spoken)
        self.recognized_box.configure(state="disabled")

        self.history.insert(0, {
            "time": datetime.now().strftime("%H:%M"),
            "language": language,
            "score": score,
            "sentence": sentence,
            "spoken": spoken
        })
        self.history = self.history[:5]
        self._refresh_history()
        self._refresh_dashboard()
        self._set_busy(False, f"Attempt scored {score}% similarity")

    def _refresh_dashboard(self):
        self.attempt_value.configure(text=str(self.attempts))
        self.best_value.configure(text=f"{max(self.scores)}%" if self.scores else "—")
        self.average_value.configure(
            text=f"{round(sum(self.scores) / len(self.scores))}%"
            if self.scores else "—"
        )
        self.progress.set(min(self.attempts / 10, 1.0))
        self.progress_label.configure(
            text=f"{self.attempts}/10 attempts toward session goal"
            if self.attempts < 10
            else f"{self.attempts} attempts completed — great consistency!"
        )

    def _refresh_history(self):
        self.history_box.configure(state="normal")
        self.history_box.delete("1.0", "end")
        if not self.history:
            self.history_box.insert("1.0", "Your last five attempts will appear here.")
        else:
            for item in self.history:
                self.history_box.insert(
                    "end",
                    f"{item['time']}  •  {item['language']}  •  {item['score']}%\n"
                    f"{item['sentence']}\nYou said: {item['spoken']}\n\n"
                )
        self.history_box.configure(state="disabled")

    def _set_busy(self, busy, status=None):
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.play_button.configure(state=state)
        self.record_button.configure(state=state)
        self.next_button.configure(state=state)
        self.language_menu.configure(state=state)
        if status:
            self._set_status(status)

    def _finish_busy(self, status):
        self._set_busy(False, status)

    def _set_status(self, text):
        self.status_label.configure(text=text)

    def _show_error(self, title, message):
        self._set_busy(False, title)
        messagebox.showerror(title, message, parent=self)


if __name__ == "__main__":
    app = PronunciationTrainer()
    app.mainloop()
