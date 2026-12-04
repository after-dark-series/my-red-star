# P4W1 — Petra a zdravotnice klidně sledují Daniela a čekají

2026-11-23. Autor žádá dvě samostatné vrstvy, v nichž Petra i zdravotnice klidně sledují Daniela a čekají. Aktuální objekty jsou už nezávislé. Nové kandidáty zachovají jejich původní registraci, oděv a identitu: Petra08 stojí za židlí s celými roztrhanými kraťasy v levé ruce; zdravotnice06 sedí s oběma rukavicemi uvolněnými v klíně. Obě se dívají k Danielově tváři vpravo, s uzavřenými ústy. V kontrolním náhledu se vypne původní bublina s pokynem, neboť nové gesto je klidné čekání. Daniel, stan, lehátko a židle se nepřekreslují. Nové kresby se připraví vypnuté k posouzení; původní aktivní vrstvy zůstávají.

## Petra08 — přesný prompt vestavěnému ImageGenu

```text
Use case: precise-object-edit. Edit the FIRST attached transparent STANDING PETRA layer for a quiet waiting moment. Petra is EXACTLY18 YEARS OLD, a young adult with smooth fresh face, soft youthful features and ordinary young build.

Preserve her exact identity, original full1024x1536 canvas, standing body placement/scale, low light-blonde wavy ponytail, rolled-sleeve two-pocket shirt, belt and intact cuffed shorts. Keep her OWN LEFT forearm and bare hand holding the SAME ONE WHOLE EMPTY TORN DARK SHORTS garment at her waist: waistband, both empty hanging torn leg openings and every existing own hand/fabric contact remain intact. Her OWN RIGHT bare arm stays relaxed down at her side. The loose dark shorts are a separate held garment, not her intact shorts and contain no body. No towel or new prop.

CHANGE ONLY her HEAD/GAZE and calm expression: turn her head naturally toward IMAGE RIGHT, in an open three-quarter right view, chin level, BOTH eyes looking to the waiting patient Daniel's FACE offscreen right at approximately her eye height. She calmly watches him and waits. Lips gently closed, quiet neutral attentive expression, no speaking, pointing, smile, surprise or exaggerated emotion. Preserve head size/crown and neck/shoulder placement, update ponytail/head overlap coherently. Do not keep the source's leftward eye direction. Body/arms/shorts contacts do not move.

SECOND attached actual tent_ink is mandatory pen technique ONLY: variable hand-drawn contours, selective black shadow wedges, quiet white fields and sparse directional hatching. No smooth gray engraving or dense volume modeling. Do not import its people, poses, furniture or paper tint.

Return ONLY Petra and her own complete limbs/hands plus whole held torn dark shorts as ONE ordinary independent character object. Preserve the original full canvas and lower-leg crop, no centering, zoom or added feet. True transparent alpha0 exterior/gaps, opaque white figure/clothing interiors, black-and-white ink. No other person, nurse, Daniel, chair, cot, tent, floor, shadows, text, speech bubble, frame, paper or background. Her source pose/prop contacts stay the same; only gaze/head/expression are corrected toward image right.
```

## Zdravotnice06 — přesný prompt vestavěnému ImageGenu

```text
Use case: precise-object-edit. Edit the FIRST attached transparent SEATED NURSE layer for a quiet waiting moment. She is EXACTLY18 YEARS OLD, a young adult with smooth fresh face, soft youthful features and ordinary young build.

Keep her exact original identity, dark wavy bun with loose face strands, rolled-sleeve two-pocket shirt, belt, long skirt and seated body/pelvis at the same full1293x1216 source coordinates. Chair remains a separate absent object: preserve seat-plane support and the existing bottom crop. Do not move or resize the seated torso, hips or knees.

CHANGE HEAD, GAZE and ARMS: turn her head and BOTH eyes naturally toward IMAGE RIGHT and SLIGHTLY UP, at patient Daniel's FACE offscreen right above her seated eye level. Quiet calm attentive waiting, lips gently CLOSED, no speaking, smile, surprise or romantic expression. Head/neck stay in their original position with a coherent right three-quarter view and the same bun identity.

Remove the source's ENTIRE left-pointing gesture. Her OWN RIGHT upper arm descends naturally from its shoulder, elbow softly bent beside her waist, forearm rests across her lap. Her OWN LEFT arm bends naturally down, with its whole gloved hand resting lightly near or over her other glove on the upper lap. EXACTLY TWO complete own arms, elbows, wrists and GLOVED hands, relaxed fingers, NO pointing index, extended reaching hand, tool or contact with a patient. Both gloves lie visibly on her skirt at her lap, not floating beside the knee. Keep arm anatomy connected to the correct rolled sleeves. Calmly watching and waiting, no active treatment.

SECOND attached actual tent_ink is mandatory pen technique ONLY: variable hand-drawn contours, selective black shadow wedges, quiet white skin/fabric fields and sparse directional hatching. Do not copy its people, gestures, furniture arrangement or paper tint. Retain source nurse identity and youth.

Return ONLY this seated nurse, both whole own arms/gloves and skirt as ONE independent ordinary character object on true alpha0 exterior/gaps. Original full1293x1216 canvas, same absolute head/torso/pelvis placement and scale, large original transparent top/right areas, original lower crop. Do not center, enlarge, zoom, stretch or move the figure into the unused canvas. No chair/cot/tent/floor, other person, Daniel, Petra, basin, cloth, tweezers, tools, text, speech bubble, frame, paper, glow or shadow. Opaque white figure/garment interiors and black ink only.
```

## Nativní výsledky a společný náhled

Vestavěný ImageGen vrátil dvě nezávislé vrstvy:

- `04_objects/petra/foglar/P4W1-petra-08.png`:1024×1536 RGBA,alpha0–254,
  SHA256`acd0316a867bb2e659ca0de5601a78e17fdb7e53dbd43b580f2eea814f260aee`.
- `04_objects/nurse/foglar/P4W1-nurse-06.png`:1294×1216 RGBA,alpha0–255,
  SHA256`911ad4a9547b5a18df5aae884a980fa582ce259a71b9fde14700383502278c72`.

Obě PNG jsou převzaté byte-for-byte, bez převzorkování nebo změny alpha.
Všechny čtyři rohy obou PNG mají alpha0; šedé RGB v průhledném exteriéru
Petřina zdroje nejsou viditelný podklad. Žádná následná oprava alpha se nedělala.
Nové obrysy hlav/paží a drobné proporce se mohou lišit; nejde o pixelovou identitu.

Původní měřítka a hloubky zůstávají: Petra x−20,y143,scale0.47;
nurse x79.50411184210526,y89,scale0.5896381578947368. Posun nurse o půl
nativního pixelu kompenzuje rozdíl jediného pixelu návratové šířky. Crop
obou je původní(80,89,842,806). Asi638PPI Petra a509PPI nurse; celkový cíl600PPI
a tiskové schválení čekají.

Dvě nové karty jsou vypnuté k posouzení. Kontrolní sestavení místo původních07/05
zapíná08/06 a vypíná starou bublinu a text s pokynem o pytli. Původní bublina,
metadata a aktivní ženy zůstávají v živé scéně do posouzení. Daniel05B,
pevné kulisy a všechny ostatní vrstvy/okna i frozen inventury jsou zachované.
Přidání dvou vypnutých karet ponechalo živé obrazové pixely přesně stejné.
Publikační guard, rámování a vzorkování staged náhledu prošly.

Náhled: `exports/P4W1-women-waiting-08/candidate-panel.png`.
Původní XML/katalogy, přesné prompt hashe, přílohy a výsledky:
`00_draft/storyplot/P4W1-women-waiting-08/`.

## Aktivace obou schválených žen

2026-11-23 — Autor „Zapni“: samostatná Petra08 a zdravotnice06 jsou aktivní
v P4W1 v přesně posouzeném měřítku, posunu, ořezu a pořadí. Původní07/05
i bublina/text o pytli jsou zachované vypnuté. Živý scene a katalogy jsou
synchronizované, okno nemá aktivní repliky. Původní generation/bubbles pokyn
je zachovaný v záznamu a předchozím úplném XML, není v nové tiché scéně.
PNG bytes a alpha, Daniel05B, nábytek, ostatní okna a frozen inventury
zůstávají beze změny. Aktivní okno je přesně shodné se schváleným náhledem,
všechny pixely mimo P4W1 jsou nezměněné. Aktivace není schválení výrobního tisku.
Záznam: `00_draft/storyplot/P4W1-women-waiting-08/activation.json`.
Náhled: `exports/P4W1-women-waiting-08/P4W1-active.png`.
