"""Generates data/dilemmas.csv: 300 labelled dilemmas (60 per class), templated + Roman Urdu. Replace with real data if you have it."""
import csv, random, sys
from pathlib import Path
rng = random.Random(42)
V = {
 "Career": (["accept a job offer at a startup", "switch from engineering to product management", "quit my job to freelance", "ask my manager for a promotion", "take a remote role abroad", "join my family business", "leave a stable corporate job", "change my career to design", "negotiate my salary at the new company", "work two jobs"],
            ["The salary is lower but the role has growth.", "My manager is toxic but the team is good.", "I have an interview next week.", "My resume needs work and I fear the job market.", "The company culture feels right.", "Naukri ka masla hai."],
            ["Will it hurt my career path?", "Is the promotion worth the stress?", "What about my long term profession?", "Will recruiters respect this?"]),
 "Study": (["do a masters in computer science", "take a gap year before university", "switch my major to data science", "study for the CSS exam", "drop out of my degree for a bootcamp", "pick between two universities", "pursue a PhD", "retake my entrance exam", "enrol in a diploma course", "learn full time instead of working"],
           ["My CGPA is average and the semester is heavy.", "The tuition fees are high but the scholarship is partial.", "I love the subject but the exams are brutal.", "Professors here are great.", "Parhai mushkil lag rahi hai.", "Admission deadline is close."],
           ["Will the degree be worth it?", "How do I handle the coursework?", "Is the curriculum good enough?", "Will my grades suffer?"]),
 "Relocation": (["move to Dubai for work", "relocate to another city", "migrate to Canada", "move out of my parents house", "buy a flat near the office", "shift to a quieter town", "move abroad with my spouse", "rent in a new neighbourhood", "return to my hometown", "move countries for better life"],
                ["The visa process is long and the cost of living is high.", "I would leave my friends and family behind.", "The commute here is exhausting.", "Housing is cheaper there.", "Shehar badalna hai.", "The weather and lifestyle appeal to me."],
                ["Will I feel homesick in a foreign country?", "Is the neighbourhood safe?", "How do I settle in the new city?", "What about the movers and the lease?"]),
 "Financial": (["invest my savings in stocks", "take a bank loan to start a business", "buy gold instead of property", "pay off my debt first", "put money into a mutual fund", "buy a car on instalments", "lend money to a relative", "start a monthly SIP", "spend savings on a wedding", "buy crypto"],
               ["Inflation is eating my savings and the interest rate is high.", "My budget is tight with rent and bills.", "The returns look attractive but risky.", "Paisa bachana mushkil hai.", "I have an emergency fund of three months.", "The market is volatile."],
               ["Will I lose my capital?", "Is the profit worth the risk?", "How will the loan repayment affect my cash flow?", "Should I save or invest the money?"]),
 "Personal": (["end a long friendship", "tell my parents the truth about my plans", "get engaged this year", "forgive my friend", "adopt a pet", "take a break from social media", "confront my sibling", "propose to my partner", "set boundaries with family", "go to a solo trip to heal"],
              ["I feel anxious and overwhelmed lately.", "My family expects me to behave differently.", "It would make me happy but I feel guilty.", "My heart says yes but my mind disagrees.", "Dil aur dimagh mein jang hai.", "I value my peace and my relationships."],
              ["Will I regret it later?", "How will my loved ones feel?", "Is this about my happiness or their approval?", "Can I live with this feeling?"])}
def gen():
    rows = []
    for lab, (acts, ctx, qs) in V.items():
        seen = set()
        while len(seen) < 60:
            t = f"Should I {rng.choice(acts)}? {rng.choice(ctx)} {rng.choice(ctx)} {rng.choice(qs)}"
            if rng.random() < .15: t = t.replace("Should I", "Mujhe sochna hai ke should I")
            seen.add(t)
        rows += [(t, lab) for t in seen]
    rng.shuffle(rows); return rows
if __name__ == "__main__":
    out = Path(__file__).resolve().parents[2] / "data" / "dilemmas.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["text", "label"]); w.writerows(gen())
    print("wrote", out)
