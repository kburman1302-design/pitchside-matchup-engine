import json
from pathlib import Path

# point this at your actual extracted folder
p = sorted(Path(r"C:\Users\kshit\OneDrive\Desktop\Cricket Pediction ML Project\ipl_json").glob("*.json"))[0]
with open(p) as f:
    m = json.load(f)

info = m["info"]
first_innings = m["innings"][0]
first_over = first_innings["overs"][0]
first_ball = first_over["deliveries"][0]

print("=== MATCH INFO ===")
print("date:", info["dates"][0])
print("teams:", info["teams"])
print("venue:", info.get("venue"))
print("season:", info.get("season"))
print("toss:", info.get("toss"))
print("outcome:", info.get("outcome"))

print("\n=== FIRST BALL ===")
print(json.dumps(first_ball, indent=2))

# also find a ball with a wicket
print("\n=== FIRST WICKET BALL ===")
for inn in m["innings"]:
    for ov in inn["overs"]:
        for ball in ov["deliveries"]:
            if ball.get("wickets"):
                print(json.dumps(ball, indent=2))
                break
        else:
            continue
        break
    else:
        continue
    break