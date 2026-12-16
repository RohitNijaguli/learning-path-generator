"""Backend logic: plan generation (Gemini) + MCP integrations (YouTube, Google Drive, Notion via Composio)."""
import asyncio
import json
import re
import time
import urllib.parse
from typing import List

from google import genai
from google.genai import types
from pydantic import BaseModel

import config


# ----------------------------------------------------------------------------- data model
class Day(BaseModel):
    day: int
    title: str
    objective: str
    topics: List[str]
    tasks: List[str]
    hours: float
    youtube_query: str
    practice: str


class LearningPlan(BaseModel):
    title: str
    summary: str
    level: str
    days: List[Day]


# ----------------------------------------------------------------------------- Gemini
def generate_plan(goal: str, api_key: str, model: str, level: str, hours_per_day: float) -> LearningPlan:
    """Ask Gemini for a structured day-by-day plan (validated against LearningPlan)."""
    client = genai.Client(api_key=api_key)
    prompt = f"""You are an expert curriculum designer.
Create a day-by-day learning path for this goal: "{goal}".
Learner level: {level}. Available time: about {hours_per_day} hours per day.
Rules:
- Respect any duration in the goal (e.g. "5 days"); if none is given, choose a sensible length (3-14 days).
- Each day: a clear title, one-sentence objective, 2-4 topics, 3-5 concrete checkable tasks,
  realistic hours, a short YouTube search query, and one hands-on practice exercise.
- Build difficulty gradually; the last day should be a small capstone or review.
- Keep the summary under 40 words."""
    last_err = None
    for attempt in range(3):
        try:
            resp = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=LearningPlan,
                    temperature=0.4,
                ),
            )
            if resp.parsed:
                return resp.parsed
            return LearningPlan.model_validate_json(resp.text)
        except Exception as e:  # transient 429/503 etc.
            last_err = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Gemini request failed: {last_err}")


# ----------------------------------------------------------------------------- MCP helpers
async def _run_mcp_agent(url: str, prompt: str, api_key: str, model: str) -> str:
    """Open a Composio MCP session and let Gemini call its tools to finish the prompt."""
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client

    headers = {"x-api-key": config.COMPOSIO_API_KEY} if config.COMPOSIO_API_KEY else {}
    async with streamablehttp_client(url, headers=headers) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            client = genai.Client(api_key=api_key)
            resp = await client.aio.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(tools=[session], temperature=0),
            )
            return resp.text or ""


def run_mcp(url: str, prompt: str, api_key: str, model: str) -> str:
    return asyncio.run(_run_mcp_agent(url, prompt, api_key, model))


def youtube_search_link(query: str) -> str:
    return "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(query)


def find_videos(plan: LearningPlan, api_key: str, model: str, url: str) -> dict:
    """Use the YouTube MCP server to find one real video per day. Returns {day: {title, url}}."""
    topics = "\n".join(f"Day {d.day}: {d.youtube_query}" for d in plan.days)
    prompt = f"""Use the YouTube tools to search for ONE good, beginner-friendly tutorial video for each query below.
{topics}
Reply with ONLY a JSON array, no markdown fences, like:
[{{"day": 1, "title": "video title", "url": "https://www.youtube.com/watch?v=..."}}]"""
    text = run_mcp(url, prompt, api_key, model)
    match = re.search(r"\[.*\]", text, re.S)
    if not match:
        raise RuntimeError("YouTube MCP did not return a parsable list.")
    items = json.loads(match.group(0))
    return {int(i["day"]): {"title": i.get("title", "Video"), "url": i["url"]} for i in items if i.get("url")}


def export_to_notion(plan: LearningPlan, markdown: str, api_key: str, model: str, url: str) -> str:
    prompt = f"""Use the Notion tools to create a new page titled "{plan.title}".
Put the following markdown as the page content (convert headings, bullets and checkboxes to Notion blocks).
Then reply with one short sentence confirming what you created and the page URL if available.

{markdown}"""
    return run_mcp(url, prompt, api_key, model)


def export_to_drive(plan: LearningPlan, markdown: str, api_key: str, model: str, url: str) -> str:
    prompt = f"""Use the Google Drive tools to create a new document named "{plan.title}" containing the text below.
Then reply with one short sentence confirming what you created and the file link if available.

{markdown}"""
    return run_mcp(url, prompt, api_key, model)


# ----------------------------------------------------------------------------- export
def plan_to_markdown(plan: LearningPlan, videos: dict | None = None) -> str:
    videos = videos or {}
    lines = [f"# {plan.title}", "", plan.summary, "", f"**Level:** {plan.level}", ""]
    for d in plan.days:
        lines += [f"## Day {d.day}: {d.title}", f"*{d.objective}* ({d.hours} h)", "", "**Topics**"]
        lines += [f"- {t}" for t in d.topics]
        lines += ["", "**Tasks**"]
        lines += [f"- [ ] {t}" for t in d.tasks]
        lines += ["", f"**Practice:** {d.practice}"]
        v = videos.get(d.day)
        link = v["url"] if v else youtube_search_link(d.youtube_query)
        title = v["title"] if v else f"Search: {d.youtube_query}"
        lines += [f"**Watch:** [{title}]({link})", ""]
    return "\n".join(lines)
