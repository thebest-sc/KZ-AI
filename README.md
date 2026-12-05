# KZ AI 2.0

A local AI assistant designed to run on your computer using Ollama.

KZ AI allows you to chat with a locally running AI model, use optional online search, and read supported files. It is designed to provide a simple AI experience without requiring cloud-based AI APIs.

## Features

- Local AI conversations powered by Ollama
- Offline chat support
- Optional online search
- File reading support
- Simple desktop interface
- No cloud AI API key required

## Requirements

- Windows
- Python
- Ollama
- A compatible local AI model

## Installation

1. Install Python from the official website.
2. Install Ollama.
3. Download a compatible model using Ollama.
4. Download or clone this repository.
5. Follow the setup instructions below.

## Setup

Open PowerShell and navigate to the project folder:

```powershell
cd "$env:USERPROFILE\Desktop\KZ_AI"
```

Install the required Python packages:

```powershell
pip install requests pypdf
```

Run KZ AI:

```powershell
python "kz_ai 2.0.py"
```

Make sure Ollama is running before starting the application.

## Offline Mode

KZ AI can communicate with a local Ollama model without sending your prompts to a cloud-based AI API.

Some optional features, such as online search, require an internet connection.

## Project

KZ AI is an independent project created to explore local AI, Python development, and lightweight desktop applications.

## License

See the repository for license information.
