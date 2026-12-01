# SpeakWise – Multilingual Pronunciation Trainer

SpeakWise is a Python-based desktop application designed to help users improve their pronunciation and speaking skills through interactive language practice, speech recognition, and instant feedback.

The application provides a multilingual learning experience with a user-friendly graphical interface, allowing users to practice sentences, listen to reference pronunciations, record their speech, and evaluate their spoken responses.

## Features

- **Multilingual Practice:** Practice sentences in English, Hindi, Punjabi, Spanish, French, and German.
- **Speech Recognition:** Convert recorded speech into text using SpeechRecognition.
- **Pronunciation Feedback:** Compare recognized speech with the reference sentence using text similarity scoring.
- **Text-to-Speech:** Listen to reference pronunciations using Edge TTS and gTTS.
- **Practice Dataset:** Includes a dataset containing 12,000 practice sentences across six languages.
- **Performance Tracking:** Track total attempts, best similarity score, and average similarity.
- **Interactive GUI:** Dark-themed desktop interface developed using CustomTkinter.
- **Audio Recording:** Record spoken responses through a microphone for evaluation.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core application development |
| CustomTkinter | Graphical user interface |
| SpeechRecognition | Speech-to-text conversion |
| PyAudio | Microphone input and audio recording |
| Edge TTS | Text-to-speech generation |
| gTTS | Text-to-speech support |
| Pandas | Dataset handling |
| Difflib | Text similarity comparison |

## Project Structure

```text
SpeakWise/
│
├── gui_trainer-2.py
├── gui_trainer.py
├── SpeakWise_gui_trainer_updated.py
├── main.py
├── audio_utils.py
├── word_matcher.py
│
├── practice_sentences_6_languages.csv
├── data_en.csv
│
├── create_data.py
├── real_time_test.py
├── test_manual.py
├── test_pronunciation.py
│
├── README.md
└── requirements.txt
```

*Note: The project structure may vary depending on the latest implementation.*

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/PreetDagar/Pronunciation_Trainer.git
```

### 2. Navigate to the Project Directory

```bash
cd Pronunciation_Trainer
```

### 3. Create a Virtual Environment

```bash
python3 -m venv .venv
```

Activate it:

**macOS / Linux**
```bash
source .venv/bin/activate
```

**Windows**
```bash
.venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

Make sure microphone and audio dependencies, particularly PyAudio, are installed correctly for your operating system.

### 5. Run SpeakWise

```bash
python gui_trainer-2.py
```

## How It Works

1. Launch the SpeakWise desktop application.
2. Select a language from the available language options.
3. Choose a sentence from the practice dataset.
4. Listen to the reference pronunciation.
5. Record your voice using the microphone.
6. The speech recognition system converts your recording into text.
7. The recognized text is compared with the reference sentence.
8. View your similarity score and track your practice performance.

## Pronunciation Evaluation

SpeakWise uses text-based similarity comparison to evaluate spoken responses.

The recognized sentence is compared with the expected sentence using Python's `difflib.SequenceMatcher`.

**Important:** The similarity score measures textual similarity between recognized and reference text. It is not a direct acoustic or phoneme-level pronunciation assessment.

## Future Improvements

- Advanced phoneme-level pronunciation evaluation.
- Real-time pronunciation feedback.
- Personalized learning recommendations.
- Expanded language and sentence datasets.
- Improved speech recognition accuracy.
- Enhanced progress analytics and performance visualization.

## Learning Outcomes

Developing SpeakWise provided practical experience in:

- Python application development.
- Speech recognition and text-to-speech integration.
- Audio processing and microphone handling.
- Dataset management and text processing.
- GUI development using CustomTkinter.
- Integrating multiple Python libraries into a desktop application.

## Author

**Preet Dagar**

- GitHub: [@PreetDagar](https://github.com/PreetDagar)
- Project Repository: [SpeakWise – Pronunciation Trainer](https://github.com/PreetDagar/Pronunciation_Trainer)

