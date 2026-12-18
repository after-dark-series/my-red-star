# Pracovní soubory a vnější artefakty

## Soubory, jejichž umístění agent řídí

Vlastní pomocné skripty, stažené pracovní kopie, diagnostiku, dočasné náhledy
a zkušební checkouty ukládej do `<repo>/cache/codex/<úloha>/`. Převezmi existující
ekvivalent jen tehdy, když ho projekt výslovně předepisuje. Nezakládej vlastní
pracovní adresáře v `/tmp`, domovské složce nebo sousedních projektech.

Pro vlastní procesy nejprve vytvoř `<úloha>/tmp` a nastav `TMPDIR`, `TMP` a `TEMP`
na jeho absolutní cestu. U nových Python procesů tím bude dostupné i standardní
`tempfile`; již běžící proces může mít původní umístění zapamatované. Ověř skutečnou
cestu, nespoléhej jen na nastavení proměnné. Nastavení nepřenášej do globálního
profilu shellu nebo cizích aplikací. Python, pip, npm a další nástroje směruj na
projektové cache, pokud jejich rozhraní tuto možnost nabízí.

Krátkodobé atomické soubory vedle svého cíle uvnitř repozitáře jsou v pořádku;
odstraň je ve `finally`. Kanonické zdroje a konečné výstupy patří do jejich
zavedených projektových složek, nikoli do pracovní cache.

Na konci úlohy odstraň vlastní nepotřebné mezikroky a pomocné generátory. Ponech
potřebný zdroj, objednaný výstup a přiměřený důkaz ověření. Pro každý drobný zásah
nevyráběj úplné kopie katalogů, celých stránek a instrukcí. Pro návrat používej
ověřený Git baseline nebo omezenou lokální zálohu. Pracovní data označ účelem
a podmínkou odstranění; nekopíruj do evidence obsah obrázků nebo celé logy.

## Umístění řízená aplikací nebo nástrojem

Neslibuj, že všechny bajty Codexu vznikají uvnitř repozitáře. V tomto prostředí
jsou mimo projekt například `~/.codex/generated_images`, `~/.codex/worktrees`,
`~/.codex/sessions` a systémové adresáře dočasných souborů. Skutečné umístění ověř
z výstupu nástroje a prostředí; nepovažuj tyto příklady za záruku na jiném počítači.

Má-li nástroj parametr výstupní cesty, nasměruj ho do projektu. Pokud ho nemá,
převezmi potřebný výstup do projektu bez ztráty původních bajtů a zapiš skutečnou
vnější cestu. Nevymýšlej nepodporované nastavení vestavěného generátoru a neměň
globální `CODEX_HOME` jen kvůli jedné úloze. Výsledný obrázek nekonvertuj ani
nepřekóduj pouze kvůli přesunu.

Použij malou projektovou evidenci `<repo>/cache/codex/external-artifacts.jsonl`.
Záznam má obsahovat úlohu, typ, absolutní vnější cestu, relativní projektovou kopii,
hash souboru, pokud existuje, a stav (`external-only`, `copied`, `removed`,
`retained`). Zapisuj jen skutečně pozorované soubory nebo worktrees patřící úloze.
Neoznačuj globální historii chatů, ostatní projekty nebo celou aplikační cache
za vlastní postradatelný artefakt. Evidenci nemaž, dokud obsahuje nevyřešené
vnější položky; po jejich vyřešení ji lze zmenšit nebo vyřadit jako jinou cache.

Při celkovém purge projdi tuto evidenci i starší doložené odkazy v projektových
metadatech. Mazání vnějšího originálu vyžaduje ověřenou zachovanou kopii nebo
důkaz nepotřebnosti, kontrolu živých vazeb a odpovídající rozsah autorizace.
Historickou cestu a hash zachovej v malé evidenci, ne jako další rasterový archiv.

Samotná aplikace uchovává také historii chatů, interní logy, nastavení a snapshoty.
Tyto sdílené provozní údaje nelze obecnou instrukcí pro jeden repozitář přesunout
do něj. Do reportu uveď zjištěná související umístění a přesnou hranici toho,
co bylo zkontrolováno; úklid projektu není automatické povolení mazat historii účtu.
