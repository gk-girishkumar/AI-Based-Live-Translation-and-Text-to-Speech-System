# Real-Time Multilingual Voice Translator (Advanced)

A complete Windows-ready real-time voice translation app using Python, SpeechRecognition, PyAudio, googletrans, gTTS, pygame, and tkinter.

## Features

- Microphone speech capture with ambient noise calibration
- Long utterance support (~10-20 seconds, phrase-level capture)
- Speech-to-text with SpeechRecognition (Google Web Speech backend)
- Auto source language detection
- Translation engine switcher (Google or Sarvam)
- Automatic translation fallback (preferred engine -> alternate engine)
- Text-to-speech playback with immediate interruption of previous audio
- Modern dark tkinter UI with:
  - Source language dropdown (Auto Detect + manual language selection)
  - Target language dropdown (22 languages)
  - Engine dropdown (Google/Sarvam)
  - Start/Stop controls
  - Color-coded status
  - Original and translated text panels
  - Timestamped translation history
- Threaded pipeline and queue-based UI updates to avoid UI freezing
- Graceful error handling (microphone, speech recognition, network/API failures, empty input)

## Supported Languages (22)

Spanish, Hindi, English, French, German, Arabic, Russian, Mandarin (Chinese), Portuguese, Italian, Japanese, Korean, Bengali, Marathi, Telugu, Tamil, Gujarati, Urdu, Kannada, Odia, Malayalam, Nepali

## Project Structure

```text
voice_translator/
|-- main.py
|-- speech_input.py
|-- translator.py
|-- speech_output.py
|-- ui.py
|-- utils.py
|-- requirements.txt
`-- README.md
```

## Requirements

- Windows 10/11
- Python 3.10+ (3.11 recommended)
- Working microphone and speakers/headphones
- Internet connection (required for Google STT, googletrans, gTTS, and Sarvam API)

Note:
- `tkinter`, `threading`, and `queue` are part of Python standard library.

## Setup (Windows PowerShell)

1. Open PowerShell in the `voice_translator` folder.
2. Create a virtual environment:

```powershell
py -m venv .venv
```

3. Activate it:

```powershell
.venv\Scripts\Activate.ps1
```

4. Upgrade pip:

```powershell
py -m pip install --upgrade pip
```

5. Install dependencies:

```powershell
pip install -r requirements.txt
```

### If PyAudio Fails to Install

Try:

```powershell
pip install pipwin
pipwin install pyaudio
```

## Sarvam API Configuration (Optional but Supported)

If you want to use Sarvam directly (or as fallback), set:

```powershell
setx SARVAM_API_KEY "your_sarvam_api_key"
setx SARVAM_TRANSLATE_URL "https://api.sarvam.ai/translate"
setx SARVAM_TIMEOUT_SECONDS "20"
```

Close and reopen PowerShell after `setx`.

If Sarvam is not configured or the language pair is unsupported by Sarvam, the app automatically falls back to Google translation.

## Run

```powershell
py main.py
```

## Usage

1. Select source language:
   - `Auto Detect` (recommended), or
   - manually choose spoken language.
2. Select target language.
3. Select translation engine (`Google` or `Sarvam`).
4. Click `Start Listening`.
5. Speak naturally for up to ~20 seconds.
6. On pause, the app:
   - transcribes speech
   - detects source language
   - translates text
   - speaks translated output
   - appends translation history with timestamp
7. Click `Stop` to stop the real-time loop.

## Status Colors

- Green: Listening
- Blue: Processing
- Red: Error
- Gray: Idle
