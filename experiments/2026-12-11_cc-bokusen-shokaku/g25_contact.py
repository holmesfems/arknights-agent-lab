"""Read-only evidence mosaic from D02. Game clock provided by Gemini."""
import csv
from g25_data_evidence import contact,CACHE,cv2

with open("gemini_review_out/telemetry/D02_telemetry_v2.csv",encoding="utf8") as f:
    rows=[(int(r["frame"]),float(r["est_game_t"])) for r in csv.DictReader(f) if r["est_game_t"]]
times=[84,85,86,87,88,89,90,91,92,93,94,95,96,97,98,99,100,101,103,105,107,108,109,110,111,112,113,114,115,116]
frames=[min(rows,key=lambda x:abs(x[1]-t))[0] for t in times]
contact(CACHE/"film/D02/battle.mp4",frames,6,
        lambda f:cv2.resize(f[110:490,915:1275],(180,190)),"D02-turn.jpg")
contact(CACHE/'film/D02/battle.mp4',[5646,5690,5720,5740,5761,5800],2,lambda f:f[275:550,830:1240],'D02-chain.jpg')
contact(CACHE/'film/D02/battle.mp4',list(range(5401,5470,6)),4,lambda f:f[85:280,850:1170],'D02-wall.jpg')
contact(CACHE/'film/D02/battle.mp4',[min(rows,key=lambda x:abs(x[1]-t))[0] for t in [116,118,119,120,121,122,123,124,126,128,130,132,134,136,138,140]],4,lambda f:cv2.resize(f[130:540,520:1100],(290,205)),'D02-middle.jpg')

