# Learning Path Generator

An AI-powered Streamlit dashboard that turns a learning goal such as *"I want to learn Python basics in 5 days"* into a personalised day-by-day study plan, with videos, progress tracking and one-click export to Notion and Google Drive.

Built with **Google Gemini** for plan generation and **Composio MCP servers** (YouTube, Google Drive, Notion) for integrations.

## Features

- **Structured plan generation**: Gemini returns a validated, day-by-day plan with objectives, topics, tasks, hours and a practice exercise.
- **Interactive dashboard**: KPI cards, a roadmap with tick-off tasks, and live progress charts (hours per day, overall completion, completion by day).
- **YouTube integration**: finds a relevant tutorial for each day through the YouTube MCP server, and falls back to YouTube search links if MCP is not configured.
- **Export**: download the plan as Markdown or JSON, or save it to Notion and Google Drive through MCP.
- **Adjustable**: choose your level (Beginner, Intermediate, Advanced) and hours available per day.

## Tech Stack

| Area | Tools |
|---|---|
| Language | Python 3.10+ |
| UI | Streamlit, Plotly, Pandas |
| AI | Google Gemini (`google-genai`) |
| Integrations | Model Context Protocol (MCP) via Composio |
| Validation | Pydantic |

## How It Works

1. You enter a goal, level and daily study time.
2. Gemini generates a structured `LearningPlan` (JSON validated by Pydantic).
3. If a YouTube MCP URL is set, Gemini calls the YouTube tools to pick a video for each day.
4. The dashboard shows the roadmap and progress charts.
5. You can export the plan to Notion or Google Drive, where Gemini calls the MCP tools to create the page or document.

## Project Structure

```
learning-path-generator/
├── app.py              # Streamlit dashboard (UI)
├── utils.py            # Gemini + MCP logic, Markdown export
├── config.py           # Loads keys from .env / environment
├── requirements.txt    # Dependencies
└── .env.example        # Template for your keys
```

## Setup

### 1. Clone the repo
```bash
git clone https://github.com/YOUR-USERNAME/learning-path-generator.git
cd learning-path-generator
```

### 2. Create a virtual environment
```bash
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS / Linux
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Add your keys
Create a `.env` file in the project folder:
```
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
YOUTUBE_MCP_URL=
GOOGLE_DRIVE_MCP_URL=
NOTION_MCP_URL=
COMPOSIO_API_KEY=
```

- **Gemini API key** (required): get one at [Google AI Studio](https://aistudio.google.com).
- **MCP URLs and Composio API key** (optional): create MCP servers for YouTube, Google Drive and Notion in your [Composio](https://dashboard.composio.dev) dashboard. Without them, the app still works and uses YouTube search links.

> Never commit your `.env` file. It is listed in `.gitignore`.

### 5. Run the app
```bash
python -m streamlit run app.py
```
Open http://localhost:8501.

## Usage

1. Enter a goal, for example `I want to learn Python basics in 5 days`.
2. Choose your level and hours per day.
3. Click **Generate learning path**.
4. Tick tasks off in the **Roadmap** tab and watch the **Progress** tab update.
5. Use the **Export** tab to download or send the plan to Notion or Drive.

## Troubleshooting

| Problem | Fix |
|---|---|
| `404 NOT_FOUND` model error | Set `GEMINI_MODEL` in `.env` (or the sidebar) to a model your key can use |
| `429` quota error | Wait a minute and retry, or lower the number of days |
| YouTube MCP warning | Check the URL includes `user_id`; the app falls back to search links |
| Export buttons disabled | Add the matching MCP URL in `.env` or the sidebar |

## Future Improvements

- Save progress across sessions (SQLite)
- Daily quizzes generated from each lesson
- Calendar reminders for each study day

## Author

Built by Rohit Nijaguli, B.Tech CSE (AI/ML), Alliance University, Bengaluru.
