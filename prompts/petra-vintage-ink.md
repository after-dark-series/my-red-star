# Petra — návrh hlavního avatara

První návrh samostatné Petry podle světlovlasé pomocnice ve scénách `tent`.
Autorské zadání: výraznější stylizace, starý komiks a čistá černobílá kresba.
Tento návrh nepřebírá schválení ani grafitové vzory ze sousedního projektu.

## Přesné zadání pro vestavěný ImageGen

Use case: style-transfer.
Asset type: one reusable full-body comic character avatar, isolated as a transparent PNG.

Input image 1 is the identity and clothing reference. Petra is ONLY the standing
light-haired adult woman holding a bottle behind the seated dark-haired nurse,
near the center-right of the image. Input image 2 confirms the same woman's
face, swept-back wavy hair and ponytail: she is the light-haired woman leaning
forward to the right of the seated nurse. Both images are identity/style
references; do not reproduce their medical scene.

Create a single standalone full-body portrait of THIS SAME ADULT WOMAN,
clearly in her twenties. Preserve her recognizable face, lightly wavy swept-back
light hair tied into a low ponytail, practical bearing and natural adult
proportions. Her hair should read as light through large white areas and a few
well-placed black strands, not a solid black hairstyle. Keep the collared camp
shirt with two chest pockets and sleeves rolled to the elbows, tucked into
high-waisted cuffed shorts, with a simple dark belt and rectangular buckle.
Complete her otherwise unseen feet with simple practical low canvas shoes.

Show exactly one whole figure from head to shoes, in a relaxed upright
three-quarter-front standing pose, face turned toward the viewer. Both hands
are visible and empty, arms resting naturally with a small gap from the torso.
Give her a restrained, friendly but self-possessed expression. Leave a modest
clear margin around the hair, hands and shoes. This is an identity avatar for
many future poses, not a pose performing treatment.

Style: deliberately designed and visibly stylized BLACK-AND-WHITE vintage
European adventure-comic pen-and-ink drawing, using the old-comic flavor of
the supplied images. Push the graphic simplification further than the source:
clear economical facial planes, confident rhythmic outlines with deliberate
thick/thin variation, simplified hair masses and readable clothing folds.
Use selective crisp hatching for form and a few controlled black accents.
Keep broad white areas and a light, legible face with actual facial features.
The result should feel more constructed and stylized than a naturalistic
illustration, while remaining human and recognizably this woman. This book's
working Corbusier direction is independent of the other project's loose
graphite sketch aesthetic; the supplied vintage comic references take priority.

Palette: black ink and white only, with neutral grayscale only for antialiased
line edges. Remove the references' yellowed paper and sepia completely. Keep
the figure's skin and cloth interiors opaque WHITE; transparency belongs
outside the silhouette and in the real gaps between limbs. The background must
be genuinely transparent, not a painted checkerboard. No paper grain, yellow,
brown or cream wash, gray watercolor fill, graphite smudging or blurred pencil.

Output exactly one person. No nurse, patients, tent, bottle, medical props,
scene background, frame, lettering, labels, signature, duplicated views or
cropped body parts. Use the highest available native portrait detail; do not
simulate resolution by enlarging a small raster. Keep the result suitable as
a clean reusable character reference.

## Cílené dočištění průhlednosti

Use case: background-extraction.
Edit target: the attached generated full-body Petra avatar.

Keep the existing woman, her face, hairstyle, pose, proportions, clothing,
black pen lines, white interior fills, hatching and full-body framing unchanged.
Change ONLY the background alpha: remove the entire broad light-gray luminous
halo and any shadow or haze surrounding her. Everything outside the actual
drawn silhouette must be fully transparent (alpha zero), including the spaces
between the arms and torso, between the legs, and around the shoes and hair.
Keep the woman's white skin/clothing fills solid opaque white and the ink
opaque black, with only a narrow antialiased edge. This is a clean paper-cutout
comic asset, not a figure with glow, lighting effects, fog or cast shadow.
The canvas itself is transparent, never a black or gray painted background and
never a drawn checkerboard. Return exactly the same single character with
clean alpha and no new design changes.
