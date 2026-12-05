# KZ AI Lite

A lightweight AI assistant built with Python and Tkinter, powered by Qwen 2.5 3B through Ollama.

KZ AI Lite runs locally on your computer and supports offline conversations without requiring a paid AI API key or cloud service.

## Features

- Local AI conversations
- Offline support
- Powered by Qwen 2.5 3B
- Uses Ollama
- Lightweight Python and Tkinter interface
- Simple dark-themed design
- No API key required

## Requirements

Before installing KZ AI Lite, make sure you have:

- Windows 10 or Windows 11
- Python 3.12
- Ollama
- Qwen 2.5 3B model

## Installation

### 1. Install Python

Download Python 3.12 from the official website:

https://www.python.org/downloads/

During installation, enable **Add Python to PATH** if the installer offers this option.

### 2. Install Ollama

Download Ollama from its official website:

https://ollama.com/download

Install Ollama and make sure it is running.

### 3. Download the AI model

Open PowerShell or Windows Terminal and run:

```powershell
ollama pull qwen2.5:3b
```

This downloads the model used by KZ AI Lite.

### 4. Download KZ AI Lite

Download or clone this repository from GitHub.

If you download it as a ZIP file, extract it to your Desktop.

Make sure the folder is named:

`KZ_AI-LITE`

### 5. Install the required Python package

Open PowerShell and navigate to the KZ AI Lite folder:

```powershell
cd "$env:USERPROFILE\Desktop\KZ_AI-LITE"
```

Then install the required package:

```powershell
python -m pip install requests
```

### 6. Run KZ AI Lite

Make sure you are still inside the KZ AI Lite folder in PowerShell.

Run:

```powershell
python kz_ai_lite.py
```

KZ AI Lite should now start.

## Offline Mode

KZ AI Lite uses Ollama to run the AI model locally.

After downloading the model, basic conversations can work without an internet connection.

No paid API key or cloud AI service is required.

## Important Notes

- Ollama must be installed and running.
- The Qwen 2.5 3B model must be downloaded before using the app.
- AI performance depends on your computer and the model.
- This project is provided as Python source code.
- Review the source code before running it.

## License

See the repository for license information.
