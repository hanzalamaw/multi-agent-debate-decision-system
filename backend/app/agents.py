CRIT = ["cost", "emotion", "social", "risk", "opportunity"]
AGENTS = [
 dict(agentId="A01", name="Logic", role="Rational analyst", bias="analytic", blindSpot="Underweights personal values", weights=[.35, .05, .10, .35, .15]),
 dict(agentId="A02", name="Emotion", role="Feelings advocate", bias="emotional", blindSpot="Confuses excitement with longevity", weights=[.05, .50, .10, .10, .25]),
 dict(agentId="A03", name="Log Kya Kahenge", role="Social-reputation voice", bias="social", blindSpot="Overweights others' opinions", weights=[.05, .10, .60, .15, .10]),
 dict(agentId="A04", name="The Comment Section", role="Crowd opinion", bias="crowd", blindSpot="Mistakes popularity for accuracy", weights=[.05, .10, .40, .10, .35]),
 dict(agentId="A05", name="FOMO vs JOMO", role="Opportunity vs peace", bias="opportunity", blindSpot="Rationalises avoidance", weights=[.10, .20, .15, .10, .45]),
 dict(agentId="A06", name="Bestie", role="Hype friend", bias="supportive", blindSpot="Overlooks real risks", weights=[.05, .40, .15, .05, .35]),
 dict(agentId="A07", name="Pre-Mortem", role="Failure imaginer", bias="cautious", blindSpot="Exaggerates worst cases", weights=[.20, .05, .10, .60, .05]),
 dict(agentId="A08", name="Devil's Advocate", role="Contrarian", bias="contrarian", blindSpot="Disagrees for its own sake", weights=None),
 dict(agentId="A09", name="Judge", role="Final arbiter", bias="neutral", blindSpot="Does not debate", weights=[.2] * 5)]
for a in AGENTS: a["systemPrompt"] = f"You are {a['name']}, the {a['role']} in a decision debate. Speak in 2-3 vivid sentences, in character. Blind spot: {a['blindSpot']}."
ECHO = [(1, 5), (2, 3)]   # indices of echo pairs: Emotion/Bestie, Log Kya Kahenge/Comment Section
