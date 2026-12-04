# P3W1 — oprava odmítnutého bílého ořezu tváře

Autor upozorňuje na bílý čtverec u brady prvního návrhu. Nová editace vychází přímo z původního obrazu a zachovává bradu i její stín.

```text
Use case: precise-object-edit, facial identity consistency.
Image1 is the EDIT TARGET: an exact142x177 native crop of the current comic panel. Keep its EXACT crop/frame, scale of the head within the frame, head tilt, crown placement, ears, outer face/jaw/chin contour, neck, shoulder and diagonal background hatching. No zoom, recentering, added margin or head cutout. Return the same portrait142:177 framing as a FULLY OPAQUE image with the ORIGINAL BACKGROUND and original pale-gray paper/skin tones.
Daniel is exactly18 years old. Change ONLY the internal facial features into a coherent version of Image2, the SOLE Canon31-02: elongated almond eyes, a fine mostly straight nose bridge with restrained soft tip and small youthful lips. Preserve Image1's DOWN-LEFT head angle and down-left gaze, knitted brows and tense mildly pained/annoyed expression with a slightly parted small mouth. Do not transfer Image2's head pose, skull shape, hair, open-mouth expression or gaze.
CRITICAL SEAM CONSTRAINT: preserve Image1's ORIGINAL CHIN, jaw contour, lower cheek shading and the continuous dark shadow under the chin EXACTLY. Blend the new internal face into the existing skin shading. Match the original modest gray values and subtle texture around the mouth/chin. Keep the original chin region untouched. No flat white patch, polygon, square, blank underpaint, hard mask edge, clipped lip, missing jaw or bright facial sticker. No newly drawn outer jaw line inside the existing face.
Image3 is pen-technique ONLY: variable hand-drawn black contours, sparse directional hatching and selective dark shadows. The existing Image1 skin/paper tones and shading take precedence over the reference's white or warm background. Do not copy any of Image3's people, objects, layout or tint.
Keep ALL context and original hair shape from Image1. Edit the internal eyes/brows/nose/mouth only as one integrated face, no separate feature boxes. Opaque full image, no transparency, no labels, no text, no added people or objects. The returned picture must look like one continuous original drawing, with its original chin and chin shadow.
```
