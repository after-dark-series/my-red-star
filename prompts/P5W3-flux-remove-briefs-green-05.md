# P5W3 Daniel 04 — anglický Flux prompt, odstranit slipy a připravit zelený klíč

2026-11-22. Autor výslovně požádal anglický prompt pro `P5W3-daniel-04.png` a RGB pozadí odstranitelné místním `make background`. Pouze příprava zadání; žádný Flux, generování, úprava PNG ani změna živého P5W3 se neprovedly.

Vstup: `04_objects/daniel/foglar/P5W3-daniel-04.png`, RGBA 1151 × 1367 px, SHA-256 `dd2a1b5421d5f0340d0b416d63088db91827d28158bd98d257862aa8d4695ad2`. Jediná samostatná postava Daniel s celou košilí a oběma vlastními rukama. Zelený klíč odpovídá `prompts/background.md` a `scripts/background.py`: RGB `(0,255,0)`, hex `#00FF00`.

## English prompt

```text
Edit the supplied P5W3-daniel-04.png. Daniel is an adult, exactly 18 years old. Make only these two changes:

1. Remove only Daniel's white briefs, including their waistband, seams and leg openings. Reconstruct the newly visible skin with natural, neutral anatomy consistent with his existing standing pose and proportions, without emphasizing intimate details. Preserve the oversized shirt EXACTLY: the same collar, sleeves, pockets, folds and long front panels. His anatomical LEFT shirt panel, on IMAGE RIGHT, must continue covering the same left half of his chest, abdomen, pelvis and thigh. Do not lift, open, shorten or remove the shirt to reveal areas it already covers. Preserve his own left hand gripping the shirt near his chest and his own right arm and relaxed hand hanging beside his injured right thigh. Keep his face, expression, gaze, hairstyle, existing superficial abrasions, body position and all original contours outside the briefs unchanged. Do not add replacement clothing, covering fabric, props or other people.

2. Replace the entire transparent background with a perfectly flat digital chroma-key background: EXACT RGB (0, 255, 0), HEX #00FF00. Every unobstructed background pixel, all four corners, every canvas edge and all genuine empty gaps around or between the body, arms and shirt must have this exact green value. Preserve opaque WHITE skin, eyes, hair highlights and clothing interiors, and BLACK ink and shadows. Green must never appear on the character. No background gradients, texture, noise, paper grain, vignette, cast shadows, lighting variation, green spill, green outlines or checkerboard.

Return ONE fully opaque RGB PNG, not a transparent RGBA image or JPEG. Preserve the original full 1151 × 1367 canvas, framing, crop, character scale and registration. Do not center, enlarge, extend or reposition Daniel. Keep the existing black-and-white pen-and-ink style. No text, labels, border, watermark or additional scene elements. The green background is a technical color key for later deterministic removal, not part of the illustration.
```

## Následné místní odstranění zeleného klíče

Výstup Fluxu nejprve uložit do pracovní složky například jako `exports/sources/04_objects/daniel/foglar/P5W3-daniel-04-flux/P5W3-daniel-04-flux_key.png`. Potom:

```sh
BACKGROUND_INPUT_IMAGE=exports/sources/04_objects/daniel/foglar/P5W3-daniel-04-flux/P5W3-daniel-04-flux_key.png \
BACKGROUND_OUTPUT_IMAGE=exports/sources/04_objects/daniel/foglar/P5W3-daniel-04-flux/P5W3-daniel-04-flux_clean.png \
make background
```

Tyto příkazy jsou připravené pro pozdější dodaný výstup; nyní nebyly spuštěné. Čistý RGBA výsledek vyžaduje kontrolu bílých vnitřků, hran a zachování plátna před případným použitím v P5W3. Samotný prompt ani existence budoucího souboru nic neaktivují a nepotvrzují tiskovou připravenost.
