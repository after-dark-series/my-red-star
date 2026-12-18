---
name: purge
description: "Vyčistí nepotřebná data repozitáře, cache a meziverze. Umí také úklid kánonu a obrazové knihovny postavy nebo objektu: ponechá určený kánon a používané kresby, přepojí staré pracovní reference a podle zadání odstraní nepoužívané varianty i _history. Ověřuje závislosti a zachovává používané zdroje a rozpracovanou práci."
---

# Purge

Udržuj projekt malý a jeho pracovní data dohledatelná. Výchozí rozsah je celý
zadaný repozitář, včetně ignorovaných a skrytých souborů. Výslovné zadání postavy,
složky nebo jiné skupiny rozsah zužuje. Jiné projekty a celý uživatelský profil
nejsou automaticky součástí úklidu.

## Zadání a oprávnění

„Podívej se, kde uvolnit místo“ znamená audit. „Vyčisti nepotřebná data“ pověřuje
provedením doloženého úklidu v zadaném rozsahu. Při takovém pověření nevyžaduj
znovu potvrzení každé obnovitelné cache nebo ověřené nepotřebné meziverze.
Nejasné případy ponech a uveď chybějící důkaz. Už schválenou konkrétní sadu
proveď bez dalšího schvalování; významově změněný soubor znovu posuď.

Před změnami ověř skutečný kořen projektu, aktuální instrukce a souběžnou práci.
Úklid nepřepisuje kód, nepřepíná běžící verzi a nepublikuje změny. Git historii,
`.git`, sdílená data aplikace a cizí rozpracovanou práci odstraňuj jen při
výslovném zadání příslušného rozsahu. Commit a push dělej pouze na požádání.

## Co projít

- Změř skutečné obsazení projektu a největší soubory; zahrň cache, exporty,
  zálohy, pracovní skripty, instalované závislosti a data tvořená agentem.
  `.gitignore` není důkaz nepotřebnosti ani seznam všeho vytvořeného Codexem.
- Rozliš používané zdroje, potřebné podklady a historii, obnovitelné výstupy,
  opuštěné meziverze a nejasné případy. Ověř odkazy z kódu, konfigurace, katalogů,
  živých dokumentů, buildů a skutečného běhu. Samotné stáří nebo název nestačí.
- Zkontroluj velikost Git objektů a připojené worktrees. Worktrees prověř včetně
  necommitovaných i ignorovaných souborů a commitů mimo hlavní větev. Při jejich
  odstranění použij Git nebo správu aplikace a zachovej hlavní běžící checkout.
- Vyhledej související soubory mimo kořen: nejprve projektovou evidenci a skutečné
  výstupy nástrojů, potom doložené odkazy v metadatech. Neprocházej a nemaž plošně
  všechny cizí cache nebo historii chatů jen proto, že jsou velké.

Pro umístění a evidenci pracovních dat čti
[Pracovní soubory a vnější artefakty](references/working-files.md).
Při úklidu obrazových knihoven, XML vrstev a kompozic v graphic-novel čti navíc
[Úklid kánonů, obrazových knihoven a kompozic](references/graphic-novel.md).
Obsahuje i postup „ponech aktuální kánon a používané kresby, přepoj staré odkazy
a smaž history“ a auditní skript pro My Red Star. Pro běžný úklid jiných dat tuto
obrazovou referenci načítat nemusíš.

## Rozhodnutí o odstranění

U kandidátů zaznamenej cestu, velikost, důvod, potřebné vazby a způsob náhrady
nebo obnovy. Pro mazání zdrojových rastrů, duplicit a souborů mimo repozitář přidej
hash a konkrétní zachovanou kopii, pokud je důvodem duplicita. Shodný hash sám
neopravňuje odstranit používanou cestu. Obnovitelnost výstupu dolož existujícím
zdrojem a funkčním postupem; označení `cache` nebo `exports` nestačí.

Historické předchozí kopie metadat lze bezeztrátově komprimovat s ověřením původních
bajtů a mapou původní cesty na archiv. Nezměň tím potřebný živý vstup nebo cestu,
kterou dál čte nástroj. Uložený Git baseline může nahradit redundantní pracovní
zálohu, pokud prokazatelně obsahuje příslušné bajty a necommitované změny jsou
zajištěné. Nevytvářej automaticky novou plnou zálohu celého repozitáře.

## Provedení a ověření

Znovu načti kandidáty a jejich vazby těsně před odstraněním. Zachovej novější
souběžné změny. U transakce více souborů zajisti návrat při selhání; dočasný
rollback drž omezený a v projektu, například komprimovaná metadata nebo paměť.
Respektuj požadavek autora na trvalé odstranění bez dalších rasterových archivů.

Odstraň i nepotřebné živé odkazy a osiřelé záznamy. Potřebné důkazy skutečného
původu zachovej; již schválené smazání nikdy neobracej obnovou ze starých záznamů.
Soubory chybějící už před úklidem vykazuj zvlášť. Nech běžící úlohy a jejich vstupy
dokončit nebo použij autorizované ukončení; samotný zámek není důvod k násilí.

Ověř zachované zdroje, živé odkazy a chování dotčené části projektu. Při odstranění
vypnutých obrazových variant porovnej celé pixelové buffery podle obrazové reference.
Čistě datový úklid bez vlivu na render nedoplňuj drahými nesouvisejícími testy.

Na konci uveď skutečně odstraněná data, ponechané výjimky, ověření a případná
vnější umístění, která zbývají. Rozliš logickou velikost souborů a naměřenou změnu
volného místa; sdílené bloky, snapshoty a souběžné zápisy mohou úsporu změnit.
Samotný úklid nesmí vytvářet další hromadu trvalých mezisouborů.
