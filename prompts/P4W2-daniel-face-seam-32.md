# Daniel32 — oprava technického kazu v dosazení tváře

Autor upozornil „Je tam kaz u obličeje“ na předloženou31. Ve zvětšeném náhledu je vidět rovný ořez obočí a zbytek cizího obrysu tváře/brady. Příčinou je skládací maska s oddělenými obdélníkovými oblastmi, nikoli nový požadavek na jinou identitu nebo výraz.

Oprava používá stejnou původní postavu29 a stejnou nezměněnou nativní tvář z vestavěného ImageGenu `P4W2-daniel-face-P5W5-31-02.png`. **Žádné nové generování nebo nové kreslení.** Původní generační zadání je `prompts/P4W2-daniel29-P5W5-face-31-02.md`.

Nová sestavená kopie je `04_objects/daniel/foglar/P4W2-daniel-32.png`. Vnější maska plynule pokračuje do čela nad obočím, aby neodřízla špičky tahů vodorovnou hranou. Místo původních obdélníků omezují použité rysy ručně vymezené oblasti s přechodem1,5px; oblast nosu zachovává návaznost jeho křivky, oblast úst a tváře vylučuje generovanou druhou čelist. Původní tmavé tahy ofiny nad obočím jsou chráněné. Původní vnější obrys hlavy, čelist a tělo zůstávají ze29. Celá alpha původní29 se kopíruje beze změny.

Přesné body masek, použitý nativní vstup, souřadnice plátna a otisky souborů jsou v `00_draft/storyplot/P4W2-daniel31-face-seam-42/correction.json`; vzorkování obličejového výřezu je stejné jako v31, pouze upravená skládací maska. Jde o odvozenou kompozici, nikoli o neměnný nativní návrat celopostavového generování. Bez umístění do stránky, přenosu schválení nebo tiskového schválení. Původní29/31 i nativní obličej zůstávají zachované.
