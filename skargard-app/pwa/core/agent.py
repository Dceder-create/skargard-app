"""
Agent core – Claude-driven tool loop.
Handles function calling, tool dispatch and conversation history.
"""

import json
import os
from anthropic import Anthropic

from tools.smhi import get_wind, format_wind_summary
from tools.dockspot import search_harbours, check_availability

client = Anthropic()

# ── Tool definitions (sent to Claude) ──────────────────────────────────────

TOOLS = [
    {
        "name": "get_wind",
        "description": (
            "Hämta aktuell vindprognos från SMHI för en plats i Sverige. "
            "Returnerar vindhastighet (m/s), byvind, vindriktning och temperatur. "
            "Använd för frågor om vind, väder, segling och båtliv."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": (
                        "Platsnamn på svenska. Kända platser: stockholm, vaxholm, "
                        "sandhamn, nynashamn, furusund, baggensfjard. "
                        "Lämna tomt om du skickar lat/lon."
                    ),
                },
                "lat": {
                    "type": "number",
                    "description": "Latitud (WGS84), t.ex. 59.3293. Valfri om location anges.",
                },
                "lon": {
                    "type": "number",
                    "description": "Longitud (WGS84), t.ex. 18.0686. Valfri om location anges.",
                },
            },
            "required": [],
        },
    },
    {
        "name": "search_harbours",
        "description": (
            "Sök efter gästhamnar och marinor på Dockspot.se. "
            "Returnerar en lista med hamnar som matchar sökordet."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Sökord, t.ex. 'Vaxholm', 'Sandhamn', 'Stockholm'.",
                }
            },
            "required": ["query"],
        },
    },
    {
        "name": "check_availability",
        "description": (
            "Kontrollera tillgänglighet och info för en specifik hamn på Dockspot.se. "
            "Kräver en URL från search_harbours."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "harbour_url": {
                    "type": "string",
                    "description": "Full URL till hamnsidan, t.ex. https://www.dockspot.se/hamnar/vaxholm-gasthamn",
                }
            },
            "required": ["harbour_url"],
        },
    },
]

# ── Tool dispatcher ─────────────────────────────────────────────────────────

def dispatch_tool(name: str, inputs: dict) -> str:
    """Call the right tool function and return a JSON string result."""
    try:
        if name == "get_wind":
            result = get_wind(
                location=inputs.get("location", "stockholm"),
                lat=inputs.get("lat"),
                lon=inputs.get("lon"),
            )
            # Add a human-readable summary
            result["sammanfattning"] = format_wind_summary(result)
            return json.dumps(result, ensure_ascii=False, indent=2)

        elif name == "search_harbours":
            result = search_harbours(inputs["query"])
            return json.dumps(result, ensure_ascii=False, indent=2)

        elif name == "check_availability":
            result = check_availability(inputs["harbour_url"])
            return json.dumps(result, ensure_ascii=False, indent=2)

        else:
            return json.dumps({"error": f"Okänt verktyg: {name}"})

    except Exception as e:
        return json.dumps({"error": f"Verktygsfel ({name}): {e}"})

# ── Agent loop ───────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """Du är en personlig assistent för en båtentusiast i Stockholms skärgård.
Du hjälper med:
- Aktuell vindinfo och väderdata (via SMHI)
- Sökning och bokning av gästhamnar (via Dockspot)
- Praktiska frågor om båtliv i Stockholmsregionen

Svara alltid på svenska. Var koncis och praktisk.
När du rapporterar vind, ange alltid m/s, byvind och riktning.
"""

def run_agent(user_message: str, history: list) -> tuple[str, list]:
    """
    Run one turn of the agent loop.
    Returns (assistant_reply, updated_history).
    history is a list of {"role": ..., "content": ...} dicts.
    """
    history = history + [{"role": "user", "content": user_message}]

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=history,
        )

        # Append assistant turn
        history.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            # Extract text reply
            text = " ".join(
                block.text for block in response.content
                if hasattr(block, "text")
            )
            return text, history

        elif response.stop_reason == "tool_use":
            # Dispatch all tool calls, collect results
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    print(f"  → Verktyg: {block.name}({json.dumps(block.input, ensure_ascii=False)})")
                    result_str = dispatch_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_str,
                    })

            history.append({"role": "user", "content": tool_results})
            # Loop back to let Claude process the results

        else:
            return f"[Oväntat stop_reason: {response.stop_reason}]", history
