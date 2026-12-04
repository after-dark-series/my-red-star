# P8W3 — samostatná oprava kazu stanu

Vestavěný ImageGen opravuje useknutý konec dolní vodorovné tyče a vybělenou stopu na plátně. Jen místní oprava stávající kulisy, bez lidí a bez změny nábytku; původní odstraněný prostřední sloupek se nevrací. Nový návrh zatím vypnutý.

```text
Use case: precise-object-edit, local architecture/background repair.
Image1 is EDIT TARGET: exact910x310 native crop of the tent wall, no people. Keep EXACT910:310 framing/registration and original white-gray ink/paper values, no zoom/recenter/margins. Return FULLY OPAQUE crop with all original surrounding context.
Repair the ABRUPTLY TRUNCATED LOWER HORIZONTAL WALL RAIL at image-left. It currently ends at about(195,152) in mid-air with a white erased wedge. Continue this SAME existing rail naturally toward IMAGE-RIGHT until it meets the LEFT EDGE of the EXISTING RIGHT UPRIGHT at around(835,167). Follow the original gentle downward-right perspective/slope, same thickness, parallel hand-ink contours and sparse hatch. One continuous ordinary rail with a clean simple meeting at existing upright, not a taper/vanishing stub. Remove the cutout/erased wedge at old endpoint and restore coherent quiet canvas texture around it.
Preserve the existing RIGHT UPRIGHT's position/width and TOP HORIZONTAL RAIL exactly. NO new middle post, vertical support, connector pole, brace or other furniture. No new holes/gaps/seams or diagram marks. The previously removed central post must NOT return. Image2 shows the WHOLE existing empty furnished tent for geometry only; keep lamp/entrance/bench/clothesheap/chest/blankets/cot/pillow/floor unchanged and outside the repair. Do not output a new whole-room view or add furniture/people.
Image3 is PEN TECHNIQUE ONLY: variable black hand contours, selected black shadow and sparse directional hatching/quiet white. Its people/pose/room/tint are NOT inputs to scene. Match Image1's existing line weight and canvas hatch direction; no yellow paper/gray halo.
Change only the truncated lower rail/nearby damaged wall area. Output the same opaque local crop, preserve all other visible context including top rail/right post/pillow corner. No text/bubbles/frames/labels/redmarks/watermark, no people.
```
