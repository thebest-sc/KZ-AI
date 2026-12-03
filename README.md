# KZ AI 2.0

A lightweight AI assistant that runs locally on your computer using Ollama.

KZ AI supports offline conversations with a local AI model. It also includes optional online search and file reading features.

## Features

- Local AI conversations with Ollama
- Offline mode
- Optional internet search
- Chat history
- Copy messages
- File reading support
- Simple dark-themed interface
- Mouse wheel and arrow-key scrolling

## Requirements

Before installing KZ AI, make sure you have:

- Windows 10 or Windows 11
- Python 3.12
- Ollama
- A downloaded AI model

## Installation

### 1. Install Python

Download Python 3.12 from the official website:

https://www.python.org/downloads/

During installation, enable **Add Python to PATH** if the installer offers this option.

### 2. Install Ollama

Download Ollama from its official website:

https://ollama.com/download

Install it and open Ollama.

### 3. Download the AI model

Open PowerShell or Windows Terminal and run:

```powershell
ollama pull qwen2.5:7b
```

This downloads the model used by KZ AI.

The model requires several gigabytes of storage and memory. Make sure your computer has enough available resources.

### 4. Download KZ AI

Download or clone this repository:

https://github.com/thebest-sc/KZ-AI

Extract the files if you downloaded a ZIP archive.

### 5. Install the required Python package

Open PowerShell in the KZ AI folder and run:

```powershell
python -m pip install pypdf
```

This package enables PDF reading.

### 6. Run KZ AI

In PowerShell, navigate to the folder containing the Python file.

For example:

```powershell
cd "$env:USERPROFILE\Desktop\KZ_AI"
```

Then run:

```powershell
python "kz_ai 2.0.py"
```

Make sure Ollama is installed and the required model has been downloaded.

## Offline and Online Mode

KZ AI uses a local model for conversations, so basic AI functionality does not require an API key.

Internet access is only needed for online search and downloading software or models.

## Important Notes

- KZ AI is a personal and community project.
- The project does not require a paid AI API key for local conversations.
- Performance depends on your computer and the selected model.
- This project is provided as source code. Review the code before running it.

## License

See the repository for license information.
