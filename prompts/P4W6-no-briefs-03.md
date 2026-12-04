# P4W6 — požadavek bez slipů, generování odmítnuto

2026-11-22. Autor upřesnil P4W6 se zvednutým horním stehnem. Vestavěný ImageGen odmítl výstup přes bezpečnostní filtr (`moderation_blocked`, output stage); žádný výstupní PNG nevznikl. Původní P4W6-02, aktuální stránka a katalogy zůstávají beze změny. Nejde o dokončenou variantu ani autorské schválení.

Přesné vstupy a chybový záznam: `00_draft/storyplot/P4W6-no-briefs-03/inputs.json`, `failure.json`.

## Přesný odeslaný prompt

```text
Use case: precise-object-edit. Edit IMAGE 1, the existing complete black-and-white comic panel P4W6. IMAGE 2 is actual tent_ink for PEN TECHNIQUE ONLY; do not import its people, poses, hairstyles, furniture arrangement or paper tint.
MINIMAL CHANGE ONLY: Daniel is no longer wearing briefs. Remove all visible underwear, waistband, fabric side panel and elastic leg-opening trim from the existing narrow hip/pelvis area. Replace only those previously visible underwear patches by natural continuous outer hip skin consistent with his existing torso and thighs. Keep his existing superficial nonbleeding right-side abrasions.
The SAME ONE SMALL OPAQUE WHITE TOWEL stays draped over the LOWER LEFT UPPER THIGH AND ACROSS HIS GROIN, fully preserving privacy. Keep its same position, soft folds, hanging hem and the nurse's gloved cloth contact. The groin stays completely concealed by the towel and natural overlapping leg/pose; no visible genitals, no new exposure. Only its hidden upper edge may overlap slightly more if necessary to keep complete coverage. This is calm, nonsexual care of an injured adult.
BOTH Daniel and the nurse are adults EXACTLY 18 YEARS OLD, smooth fresh young adult faces, soft youthful features and ordinary young builds. Preserve their exact source identities, facial expressions, Daniel's short tousled dark hair and raised right thigh with bent knee. Preserve his one coherent pelvis, both bare feet/legs, relaxed left lower leg on the mattress, left forearm support, right arm in front of chest, head right looking left. Do not change any body position or anatomy.
Preserve the entire nurse, both complete arms and gloves, one glove supporting the raised right knee and the other setting the towel on the lower thigh; her shirt, bun, skirt and shoes remain unchanged. Preserve the original cot, white mattress, pillow on right, original tent, beams, floor planks, large floor basin and foreground table/supplies including the existing small dish. No additional people or props.
Keep the complete ORIGINAL square framing, full canvas, camera, scale and all furniture/contact positions. Return the full opaque comic panel on white, not a cutout, not a crop. The source ink drawing is locked except the local underwear removal; variable hand contours, selective black shadow shapes, quiet white areas and sparse directional hatching consistent with source and actual tent_ink. No text, bubbles, border, gray wash, paper tint or watermark.
```
