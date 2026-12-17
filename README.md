# lol-ai-feedback

A personal, non-commercial tool that reviews my own League of Legends matches and gives short coaching-style feedback.

## How it works
1. Enter a Riot ID (gameName#tagLine) → get PUUID via ACCOUNT-V1
2. Fetch recent matches and timelines via MATCH-V5
3. Analyze per-minute stats and every death (nearby allies/enemies, gold difference, objective timers)
4. Flag likely mistakes with rule-based checks (later: a win-probability model)
5. Summarize as "Top 3 things to improve" feedback

## APIs used
- ACCOUNT-V1
- MATCH-V5 (match details, timelines)

## Tech stack
Python, requests, pandas, Streamlit

## Status
🚧 Work in progress

---
lol-ai-feedback isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
