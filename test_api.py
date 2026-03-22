#!/usr/bin/env python3
"""Test script for the PM Market Intelligence Agent API."""
import httpx
import json
import asyncio
import sys


async def test(company: str = "Stripe", product: str = "Stripe Connect"):
    print(f"\n{'='*60}")
    print(f"Company: {company}")
    print(f"Product: {product}")
    print('='*60)

    async with httpx.AsyncClient(timeout=300) as client:
        async with client.stream(
            "POST",
            "http://localhost:8000/briefing",
            json={"company_name": company, "product_name": product},
        ) as response:
            if response.status_code != 200:
                print(f"Error: HTTP {response.status_code}")
                return

            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue
                raw = line[6:].strip()
                if raw == "[DONE]":
                    break

                try:
                    event = json.loads(raw)
                except json.JSONDecodeError:
                    continue

                stage = event.get("stage", "")
                message = event.get("message", "")

                if stage == "complete":
                    briefing = event["briefing"]
                    print(f"\n{'='*60}")
                    print(f"  BRIEFING: {briefing['company_name']}")
                    print('='*60)

                    sections = [
                        ("OVERVIEW", briefing["company_overview"], False),
                        ("RECENT MOVES", briefing["recent_moves"], True),
                        ("STRENGTHS", briefing["strengths"], True),
                        ("RED FLAGS", briefing["red_flags"], True),
                        ("COMPETITIVE LANDSCAPE", briefing["competitive_landscape"], False),
                        ("PM INSIGHTS", briefing["pm_insights"], True),
                        ("AI INSIGHTS", briefing["ai_insights"], True),
                        ("FINANCIAL INSIGHTS", briefing["financial_insights"], True),
                        ("INTERVIEW ANGLES", briefing["interview_angles"], True),
                        ("QUESTIONS TO ASK", briefing["questions_to_ask"], True),
                        ("SOURCES", briefing["sources"], True),
                    ]

                    for title, content, is_list in sections:
                        print(f"\n## {title}")
                        if is_list:
                            for item in content:
                                print(f"  • {item}")
                        else:
                            print(f"  {content}")

                    print(f"\n{'='*60}")
                    print("✅ Briefing complete!")

                elif stage == "error":
                    print(f"❌ Error: {message}")
                else:
                    symbol = {"researching": "🔍", "analyzing": "🧠", "writing": "✍️", "started": "🚀"}.get(stage, "·")
                    print(f"{symbol} [{stage.upper()}] {message}")


if __name__ == "__main__":
    company = sys.argv[1] if len(sys.argv) > 1 else "Stripe"
    product = sys.argv[2] if len(sys.argv) > 2 else "Stripe Connect"
    asyncio.run(test(company, product))
