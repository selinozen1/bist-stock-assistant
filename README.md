# BIST Stock Assistant

BIST Stock Assistant is a Turkish-language Streamlit dashboard for exploring stocks listed on Borsa Istanbul. It combines interactive charts, Python-calculated technical indicators, and AI explanations of market conditions and trade scenarios.

## Features

- Browse BIST 30 and BIST 100 or search by ticker. Price history comes from Yahoo Finance through `yfinance`.
- Switch between a beginner-friendly chart and a detailed candlestick view with moving averages, RSI, volume, and support and resistance levels.
- Ask the AI analyst for short-term, longer-term, risk, or what-if analysis. Python computes indicators, entry levels, stops, targets, and reward-to-risk ratios.
- Review recent news with source links and AI-generated sentiment labels.
- Replay pullback and breakout scenarios on historical daily candles. The simulator searches for a trigger within the selected window and tracks stop and target outcomes after a simulated entry.

## Getting Started

Use Python 3.12 and an NVIDIA API key with access to `nvidia/nemotron-3-super-120b-a12b`. The app also needs internet access to retrieve market data and download the embedding model on its first run.

```powershell
git clone https://github.com/selinozen1/bist-stock-assistant.git
cd bist-stock-assistant
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `NVIDIA_API_KEY` in `.env`, then start Streamlit.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open `http://localhost:8501` and use the registration form to create a local account. On macOS and Linux, use `.venv/bin/python` for the Python commands and `cp .env.example .env`.

### Optional PDF Search

To enable company-report retrieval, create a `hisse/` folder in the project root and place PDFs you are authorized to use in it. Run `python rag_hafiza.py` with the project's virtual environment to populate the local report index.

## Project Structure

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit dashboard, charts, and analyst chat |
| `ajan_merkezi.py` | Technical calculations, agent tools, news processing, and historical scoring |
| `kor_test_ui.py` | Historical test controls and results |
| `bist_hisseleri.py` | Index constituents and ticker lookup |
| `auth.py` / `bellek.py` | Authentication, SQLite storage, and conversation history |
| `rag_hafiza.py` | Optional PDF indexing into Chroma |

The stack includes Streamlit, Plotly, pandas, NumPy, LangChain, LangGraph, Chroma, and SQLite. API keys, local accounts and conversations, document indexes, and source PDFs stay outside Git.

## Historical Test Limitations

Daily candles give the open, high, low, and close. When an entry and an exit level occur within the same candle, their order may be uncertain. Simulated fills can also differ from executable prices when the market gaps. The historical scorer uses date-bounded price data. The accompanying AI report uses the same agent as the live dashboard, which has access to current-data tools.

This project is for educational research and strategy development.
