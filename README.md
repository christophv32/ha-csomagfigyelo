# Magyar csomagfigyelő – Home Assistant integráció

[![Marketplace](https://img.shields.io/badge/Marketplace-Custom-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![Validate](https://github.com/christophv32/ha-csomagfigyelo/actions/workflows/validate.yml/badge.svg)](https://github.com/christophv32/ha-csomagfigyelo/actions/workflows/validate.yml)

Kiolvassa a futárok leveleiből, **mikor jön ma a futár, hol vár rád csomag, és meddig veheted át**. Nem kell hozzá futáronkénti belépés: a leveleket a Home Assistant beépített **IMAP** integrációján át vagy közvetlenül a **Microsoft 365**-ből olvassa. A kártya vele együtt települ.

<img src="images/kartya.png" alt="A csomagfigyelő kártya: ma érkező, átvehető és feladott csomagok" width="420">

*(A képeken minden bolt, csomagszám és kód kitalált.)*

## Mit tud?

- **Mai kézbesítések idősávval**, egy idővonalon a pontos idővel. Azt is jelzi, ha a futár késik.
- **Csomagautomaták**: hol van a csomag, mi a határidő, és ha kéred, a nyitókód is.
- **Minden csomag egy helyen**, a bejelentéstől a kézbesítésig, nyomkövető linkkel és az utánvét összegével.
- **Értesítés** bármelyik változásról, saját automatizmussal.
- **Feladott csomagjaim**: külön részben vagy külön kártyán, hol tart, amit te küldtél el másnak. A Vinted-eladásaidat is ismeri.

## Futárok

| Futár | Mit ismer fel |
| --- | --- |
| GLS | bejelentés, neked adták fel automatában, mai idősáv, automata + kód + határidő, kézbesítés |
| Express One | előzetes értesítés, feldolgozás, úton az átvételi pontra, mai idősáv, a futár perceken belül ott van, késés, sikertelen kézbesítés az új nappal, automata + kód + határidő, kézbesítés |
| Foxpost | előértesítés, úton, átirányítás másik automatába, várakozás szabad helyre, raktár, automata + kód + határidő, átvétel |
| MPL (Magyar Posta) | feladás, vámfizetés, mai idősáv, automata + kód + határidő, posta vagy PostaPont + határidő, kézbesítés |
| DPD | előkészítés, feladás, mai idősáv, automata + kód + határidő, átirányítás az új nappal, kézbesítés |
| Packeta | úton, átvehető + kód + határidő |
| Alza (AlzaBox, bemutatóterem) | késés az új nappal, átvehető + kód + határidő, az utolsó nap, meghosszabbított határidő, átvétel |
| Kifli.hu | rendelés a nappal és az idősávval, kiszállítás |
| Allegro | úton + a várható nap, késés, ma érkezik – és a DPD, a Foxpost, a Packeta, az MPL és az Express One levelei, amelyeket az Allegro küld tovább |
| Gebrüder Weiss, UPS, Temu, Eurodis | úton, illetve a várható nap |
| BHS Express, Home Delivery Team | bejelentés, mai idősáv, illetve a várható nap |
| Kumi Futár, CS-SPRINT | bejelentés |
| Sameday, DHL, FedEx | ⚠️ csak általános kulcsszavak alapján, valódi levélen még nem ellenőrizve |

### Amit te adsz fel másnak

| Honnan jön a levél | Mit ismer fel |
| --- | --- |
| Foxpost | feladva, átadva a külföldi partnernek, a címzett átvette |
| GLS | megrendelve + feladókód, automatában, a futár felvette, átvették (utánvétes csomagnál) |
| Vinted (eladóként) | feladókód + határidő + a termék neve, úton, átvételre vár, átvették – Foxposttal, GLS-sel és Packetával is |
| Packeta | ⚠️ a saját, feladónak szóló levelei csak kulcsszavak alapján, valódi levélen még nem ellenőrizve |
| MPL, DPD, Sameday, Express One, a többi | ⚠️ csak kulcsszavak alapján, valódi levélen még nem ellenőrizve |

Ha Vinteden **veszel**, azt a futár levele alapján az érkezők között látod.

Az Allegróról jövő automatás csomagnak két száma is lehet, egy packetás és egy foxpostos. Amíg a csomag nem ér az automatába, két sorban látszik, utána egyben.

A futárok bármikor átírhatják a leveleiket. Ha valamit nem ismer fel, [nyiss egy hibajegyet](https://github.com/christophv32/ha-csomagfigyelo/issues) a levél szövegével, de **előtte töröld belőle a nevedet, a címedet, a csomagszámot és a kódokat**.

## Összekötés lépésről lépésre

Négy lépés, nagyjából 10 perc. Gmaillel mutatom, más szolgáltatónál is ugyanez a menete.

**Microsoftos a leveleződ?** Akkor más az út:

- **Céges fiók, saját domain (Microsoft 365)**: nem kell IMAP. Telepítsd a csomagfigyelőt a [4. lépés](#4-a-csomagfigyelő-telepítése-és-hozzáadása) szerint, és folytasd a [Microsoft 365](#microsoft-365-céges-fiók-saját-domain) résszel.
- **Személyes fiók (@outlook.com, @hotmail.com, @live.com)**: lásd az [Outlook.com](#outlookcom-hotmail-live-személyes-fiók) részt.

### 1. Alkalmazásjelszó a postafiókhoz

A Home Assistant nem a rendes jelszavaddal lép be, hanem egy külön, bármikor visszavonható jelszóval.

1. Kapcsold be a **kétlépcsős azonosítást** a Google-fiókodban: [myaccount.google.com/security](https://myaccount.google.com/security).
2. Nyisd meg az [alkalmazásjelszavak oldalát](https://myaccount.google.com/apppasswords), írd be névnek, hogy `Home Assistant`, és nyomd meg a **Létrehozás** gombot.
3. A kapott 16 betűs jelszóra a 3. lépésben lesz szükséged. Szóközök nélkül írd be.

### 2. Külön címke a futárok leveleinek (ajánlott)

Így a Home Assistant csak a futárok leveleit látja, a többit nem, és azt a levelet is feldolgozza, amelyet közben elolvastál.

1. A Gmail keresőjében nyomd meg a jobb oldali szűrő ikont, és a **Feladó** mezőbe másold be ezt:

   ```text
   gls-hungary.com OR gls-group.eu OR gls-group.com OR expressone.hu OR foxpost.hu OR posta.hu OR dpd.hu OR dpd.com OR dpdgroup.com OR packeta.hu OR packeta.com OR alza.hu OR gw-world.com OR ups.com OR orders.temu.com OR eurodis.com OR sameday.hu OR dhl.com OR dhl.hu OR fedex.com OR bhstrans.hu OR homedt.hu OR kumifutar.hu OR cs-sprint.hu OR vinted.hu OR vinted.com OR kifli.hu OR ertesitesek@allegro.com OR ertesitesek@allegro.hu OR ertesitesek@allegromail.com
   ```

2. **Szűrő létrehozása** → jelöld be a **Címke alkalmazása** sort → **Új címke**, neve legyen `Csomag` → **Szűrő létrehozása**. A Gmail csak az ezután érkező levelekre teszi rá a címkét. Ha a régieken is látni szeretnéd, jelöld be a szűrőnél a **Szűrő alkalmazása az egyező beszélgetésekre is** sort. Ha már korábban létrehoztad a szűrőt, írd át a **Feladó** mezőjét a fenti listára, különben az újabb futárok és az Allegro levelei kimaradnak.

A levelek a beérkezettek között is megmaradnak, csak kapnak egy címkét.

### 3. Az IMAP integráció hozzáadása

**Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása → IMAP**

<img src="images/imap.png" alt="Az IMAP integráció kitöltött űrlapja" width="420">

| Mező | Mit írj be |
| --- | --- |
| Felhasználónév | a teljes e-mail-címed |
| Jelszó | az 1. lépés 16 betűs jelszava |
| Szerver | `imap.gmail.com` |
| Port, Karakterkészlet | maradjon `993` és `utf-8` |
| Mappa | `Csomag` (ha kihagytad a 2. lépést: `INBOX`) |
| IMAP keresés | `UNDELETED` (ha `INBOX`-ot használsz, maradjon `UnSeen UnDeleted`) |

A két jelölőnégyzet maradhat üresen.

| Más szolgáltató | Szerver | Jelszó |
| --- | --- | --- |
| Yahoo | `imap.mail.yahoo.com` | a fiók biztonsági beállításainál kért alkalmazásjelszó |
| iCloud | `imap.mail.me.com` | alkalmazásspecifikus jelszó |
| Freemail, Citromail, saját domain | a szolgáltató súgójában | ahogy ott írják |

#### Több postafiók

Add hozzá mindegyiket külön az IMAP integrációval, majd a 4. lépésben jelöld be mindet. A csomagok egy közös listába kerülnek.

### 4. A Csomagfigyelő telepítése és hozzáadása

Home Assistant 2025.1 vagy újabb kell hozzá.

<!-- ha-marketplace:exclude-start -->
[![Megnyitás a Marketplace-ben](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=christophv32&repository=ha-csomagfigyelo&category=integration)

A gomb a saját Home Assistantedben nyitja meg a csomagfigyelőt. Ha inkább kézzel keresnéd meg:

- **Home Assistant 2026.11-től**: **Beállítások → Marketplace → Hozzáadás linkből** (jobb felül) → `christophv32/ha-csomagfigyelo`. Ehhez egyszer össze kell kötnöd a Marketplace-t a GitHub-fiókoddal.
- **Régebbi verzión**: [HACS](https://hacs.xyz) → jobb felső ⋮ → **Egyéni tárolók** (Custom repositories) → `https://github.com/christophv32/ha-csomagfigyelo`, típus: **Integration**.
- **Egyik sem kell**: másold a `custom_components/csomagfigyelo` mappát a `config/custom_components/` mappába.
<!-- ha-marketplace:exclude-end -->

1. Telepítsd a **Magyar csomagfigyelő**-t.
2. Ha a Home Assistant kéri, vagy kézzel másoltad be, indítsd újra. Régebbi verzión mindig indítsd újra.
3. **Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása → Magyar csomagfigyelő → IMAP-postafiók**

<img src="images/beallitas.png" alt="A csomagfigyelő beállításai" width="420">

- **Figyelt postafiókok**: jelöld be, amelyikre a futárok írnak.
- **Az IMAP beállítása helyettem**: hagyd bekapcsolva. Az IMAP integráció alapból csak a levelek első 2048 karakterét adja át, a futárok levelei pedig ennél jóval hosszabbak. Ez a kapcsoló megadja neki azt a sablont, amellyel a lényeg átjön.
- **Nyitókódok megjelenítése**: a nyitó- és feladókódok is látszanak. Alapból ki van kapcsolva. Falra szerelt tabletnél gondold meg, ki látja.

### Microsoft 365 (céges fiók, saját domain)

A Microsoft megszüntette a jelszavas belépést, ezért ezeket a fiókokat az IMAP integráció nem éri el. A csomagfigyelő a Microsoft hivatalos felületén, a **Microsoft Graphon** át olvassa őket, a te saját alkalmazásregisztrációddal. Ezt egyszer kell létrehozni:

1. Nyisd meg a [Microsoft Entra felügyeleti központot](https://entra.microsoft.com/) → **Alkalmazásregisztrációk** (App registrations) → **Új regisztráció**.
   - **Név**: például `Home Assistant csomagfigyelő`.
   - **Támogatott fióktípusok**: **Csak a saját szervezet** (egybérlős, Single tenant).
   - **Átirányítási URI**: típusa **Web**, címe `https://my.home-assistant.io/redirect/oauth`
2. Az áttekintő oldalról jegyezd fel az **Alkalmazás (ügyfél) azonosítóját** és a **Címtár (bérlő) azonosítóját**.
3. **API-engedélyek** → **Engedély hozzáadása** → **Microsoft Graph** → **Delegált engedélyek** → `Mail.Read` → hozzáadás. Utána nyomd meg a **Rendszergazdai jóváhagyás megadása** gombot; ha nem te vagy a rendszergazda, őt kell megkérned rá.
4. **Tanúsítványok és titkos kódok** → **Új titkos ügyfélkód**. Azonnal másold ki az **Értékét**, később már nem látszik. Legfeljebb 24 hónapig érvényes, írd fel, mikor jár le.
5. Home Assistant → **Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása → Magyar csomagfigyelő → Microsoft 365 (céges fiók, saját domain)**.
   - **Bérlőazonosító vagy domain**: a 2. pont bérlőazonosítója, vagy a saját domained.
   - Első alkalommal a Home Assistant bekéri az alkalmazás adatait: **OAuth kliens azonosító** = az ügyfél-azonosító, **OAuth kliens titok** = a titkos kód értéke. Mentés után a varázsló bezárulhat: ilyenkor add hozzá újra az integrációt, és válaszd a **Folytatás a bejelentkezéssel** pontot.
   - **Weboldal megnyitása** → bejelentkezel a Microsoft oldalán, és engedélyezed az olvasást.

Jó tudni:

- **Csak olvasni tud.** Nem küld, nem töröl és nem jelöl olvasottnak semmit.
- Két percenként nézi meg az új leveleket, bármelyik mappában, az olvasottakat is. A **Levélszemét** és az elküldött levelek kimaradnak.
- Minden új levélnek csak a feladóját, a tárgyát és az idejét kéri le. A **szövegét csak akkor**, ha futártól jött, vagy te magad továbbítottad.
- Az első alkalommal az elmúlt 14 nap leveleit is feldolgozza. Ha olyan csomag is megjelenik, amelyet már átvettél, a pipával vagy az X-szel leveheted.
- Már IMAP-pal használod? A csomagfigyelő hárompontos menüjében az **Újrakonfigurálás** hozzáadja a Microsoft 365-öt is, a kettő együtt is működik.

### Outlook.com, Hotmail, Live (személyes fiók)

Személyes fióknál két lehetőséged van.

#### Egyszerűbb: továbbítás IMAP-fiókba

A futárok leveleit átirányítod egy olyan IMAP-fiókba, amelyet a Home Assistant figyel (például egy ingyenes Gmailbe). Nem kell hozzá alkalmazásregisztráció. Céges Microsoft 365-fióknál is működhet, de ott a külső átirányítás gyakran tiltva van.

1. Outlook a böngészőben → **Beállítások → Levelezés → Szabályok → Új szabály hozzáadása**.
2. Feltétel: a feladó címe tartalmazza, például `foxpost.hu`, `gls-hungary.com` és a többi futár a fenti listából.
3. Művelet: **Átirányítás** a figyelt címre. A **Továbbítás** is működik, a csomagfigyelő megtalálja benne az eredeti feladót. Ehhez a csomagfigyelő beállításaiban vedd fel a saját Outlook-címedet a **Címek, ahonnan továbbítasz** közé: ismeretlen címről nem fogad el továbbított levelet, mert abba bárki beleírhatná egy futár nevét.
4. Ha a figyelt Gmailben a 2. lépés szűrőjét használod: az átirányított leveleket magától felismeri. Továbbításnál vegyél fel még egy szűrőt, amelyben a **Feladó** a saját Outlook-címed, és ugyanazt a `Csomag` címkét adja.

Kézzel is továbbíthatsz egy-egy futárlevelet, de még aznap tedd, mert a „ma érkezik” a továbbítás napját jelenti.

#### Közvetlenül: saját alkalmazásregisztrációval

Ehhez is a [Microsoft Entra felügyeleti központban](https://entra.microsoft.com/) kell alkalmazást regisztrálni, de **azt csak Entra-címtárban lehet létrehozni, és a személyes fiókhoz ilyen magától nem tartozik**. Kétféleképpen juthatsz hozzá:

- nyitsz egy [ingyenes Azure-fiókot](https://azure.microsoft.com/free/), ahhoz jár egy címtár, vagy
- létrehozza neked valaki, akinek saját Microsoft 365-je van. A te leveleidhez ettől nem fér hozzá, mert az alkalmazás csak azzal a fiókkal működik, amelyik bejelentkezik benne.

Az alkalmazás ugyanúgy készül, mint a Microsoft 365-nél, három különbséggel:

- **Támogatott fióktípusok**: **csak személyes Microsoft-fiókok** (Personal accounts only).
- Rendszergazdai jóváhagyás nem kell, bejelentkezéskor te magad engedélyezed az olvasást.
- Home Assistantben az **Outlook.com, Hotmail, Live (személyes fiók)** pontot válaszd. Bérlőt itt nem kér.

### Működik?

**Fejlesztői eszközök → Műveletek → Csomagfigyelő: Teszt csomag** → felvesz egy kitalált, ma érkező csomagot. A kártyán a pipával leveheted, és bármikor kérhetsz újat.

### Már megjött levelek

Telepítéskor csak a legutolsó levelet látja. A többit egy művelettel olvastathatod be:

**Fejlesztői eszközök → Műveletek → Csomagfigyelő: Régi levelek beolvasása**

Átnézi az elmúlt 14 nap futárleveleit (1 és 30 nap között állítható), és felteszi a listára a még úton lévő csomagokat. A figyelt mappán kívül a beérkezett levelek között is keres, így a címke nélküli régieket is megtalálja. Csak a futárcégek és a továbbított levelek között keres, semmit nem módosít, az olvasatlan levelek olvasatlanok maradnak. Értesítést ilyenkor nem küld.

Microsoft 365-nél az első beállításkor az elmúlt 14 nap magától beolvasódik, de a művelet ott is használható.

## Kártya

> **Nem látod a kártyát?** Előbb az integrációt kell hozzáadni a **Beállítások → Eszközök és szolgáltatások** alatt, a HACS csak letölti. Utána frissítsd az oldalt, telefonon zárd be és nyisd meg az alkalmazást. A kártya magától bekerül a **Beállítások → Irányítópultok → ⋮ → Erőforrások** közé. Ha az erőforrásaidat YAML-ban vezeted, neked kell felvenned: `/csomagfigyelo/csomagfigyelo-card.js`, típusa `module`.

Irányítópult → szerkesztés → **Kártya hozzáadása → Magyar csomagfigyelő**. Magától megtalálja az adatokat, a beállításai kattintással módosíthatók:

<img src="images/szerkeszto.png" alt="A kártya szerkesztője" width="640">

```yaml
type: custom:csomagfigyelo-card
title: Csomagjaim      # cím
sent: true             # a feladott csomagok is látszanak alul
design: szines         # szines | tema (a felületed színei)
timeline: true         # idővonal a mai csomagokról
hide_empty: false      # elrejtés, ha nincs csomag
max: 10
# mailboxes:           # csak ezek a postafiókok (elhagyva mind)
#   - en@pelda.hu
```

A csomagszámra koppintva kimásolod a számot, így be tudod illeszteni, ha a futár oldala kéri (például az Express One-é). A térkép ikon a futár nyomkövető oldalát nyitja meg, a pipa vagy az X leveszi a csomagot a listáról. Ha egy még úton lévő csomagot vettél le, és később fontosabb levél jön róla (ma érkezik vagy átvehető), visszakerül.

### Egy kártya vagy kettő?

- **Egy kártyán**: hagyd bekapcsolva „Az általam feladott csomagok is” kapcsolót. A rész csak akkor jelenik meg, ha van feladott csomagod.
- **Két külön kártyán**: kapcsold ki, és add hozzá a **Magyar csomagfigyelő – feladott csomagok** kártyát is.
- **Csak az érkezők**: kapcsold ki, és kész.

<img src="images/feladott.png" alt="A feladott csomagok külön kártyája" width="420">

```yaml
type: custom:csomagfigyelo-feladott-card
title: Feladott csomagjaim
design: szines
hide_empty: true
max: 10
```

### Mindenkinek a saját csomagjai

Ha több postafiókot figyelsz (például a tiédet és a párodét), mindenkinek lehet saját kártyája, így a meglepetés is meglepetés marad:

<img src="images/postafiokok.png" alt="Két kártya, mindegyiken csak az egyik postafiók csomagjai" width="640">

1. Vegyél fel két kártyát. Mindkettőnek a szerkesztőjében jelöld be a **Csak ezek a postafiókok** alatt, kinek a leveleit mutassa. Ez a sor csak akkor látszik, ha legalább két postafiókot figyelsz.
2. A kártya szerkesztőjének **Láthatóság** fülén add hozzá a **Felhasználó** feltételt, és válaszd ki, ki lássa.

Ha már használtad a csomagfigyelőt, futtasd le egyszer a **Régi levelek beolvasása** műveletet: a korábbi csomagokról így derül ki, melyik postafiókhoz tartoznak. Addig a szűrt kártyákon nem látszanak.

⚠️ Ez a kíváncsi tekintet ellen véd, nem titkosítás. Az érzékelők minden csomagot tartalmaznak, ezért aki az entitások között keresgél, megtalálhatja őket. A közös kártyáról és az összes csomagra szóló értesítésekről is gondoskodj.

Értesítés csak a saját csomagjaidról: tedd be ezt is a lenti automatizmus feltételei közé.

```yaml
  - "{{ 'en@pelda.hu' in trigger.event.data.postafiokok }}"
```

## Értesítések

Minden változáskor `csomagfigyelo_esemeny` esemény jön. Az `allapot` értéke `bejelentve`, `uton`, `ma_erkezik`, `atveheto` vagy `kezbesitve`.

```yaml
alias: Csomag értesítés
triggers:
  - trigger: event
    event_type: csomagfigyelo_esemeny
conditions:
  - "{{ trigger.event.data.allapot in ['ma_erkezik', 'atveheto'] }}"
actions:
  - action: notify.mobile_app_telefonod
    data:
      title: >-
        {% set c = trigger.event.data %}
        {{ '📦 Átvehető a csomagod' if c.allapot == 'atveheto' else ('⏰ Késik a futár' if c.kesik else '🚚 Ma jön a futár') }}
      message: >-
        {% set c = trigger.event.data %}
        {{ c.felado or c.futar }} ({{ c.futar }})
        {{ c.hely if c.allapot == 'atveheto' else c.idoablak }}
mode: queued
```

A **feladott** csomagokról külön esemény jön, `csomagfigyelo_feladott`, így az érkezőkre írt automatizmusaidat nem zavarja. Az `allapot` itt `feladando`, `feladva`, `uton`, `atvetelre_var` vagy `atvette`.

```yaml
alias: Átvették, amit küldtem
triggers:
  - trigger: event
    event_type: csomagfigyelo_feladott
conditions:
  - "{{ trigger.event.data.allapot == 'atvette' }}"
actions:
  - action: notify.mobile_app_telefonod
    data:
      title: ✅ Átvették a csomagodat
      message: >-
        {% set c = trigger.event.data %}
        {{ c.targy or c.cimzett or c.id }} ({{ c.futar }})
mode: queued
```

Reggeli összefoglaló:

```yaml
alias: Reggeli csomagok
triggers:
  - trigger: time
    at: "08:30:00"
conditions:
  - condition: state
    entity_id: binary_sensor.csomagfigyelo_ma_jon_csomag
    state: "on"
actions:
  - action: notify.mobile_app_telefonod
    data:
      title: Ma érkezik
      message: "{{ state_attr('sensor.csomagfigyelo_ma_erkezo_csomagok', 'osszefoglalo') }}"
```

## Viber-üzenetek és SMS-ek

Ha egy futár Viberen is ír, az üzenetét a `csomagfigyelo.uzenet` művelet dolgozza fel. Ismeri a GLS, a Foxpost, az Express One, a DPD és a Sameday szokásos üzeneteit. A csomagszám nélküli üzenetet a már ismert csomaghoz köti (nyitókód, idősáv, futár alapján). Ha nem egyértelmű, melyikhez tartozik, új csomagként veszi fel.

Az üzenetet a telefonodnak kell átküldenie.

### Androidon

A Companion alkalmazásban kapcsold be a **Last notification** szenzort, és az engedélyezési listájára csak a Vibert vedd fel. A szenzor a Viber következő értesítésekor jelenik meg.

```yaml
alias: Viber a csomagfigyelőnek
triggers:
  - trigger: state
    entity_id: sensor.telefonod_last_notification
conditions:
  - "{{ trigger.to_state.attributes.get('package') == 'com.viber.voip' }}"
  - "{{ trigger.to_state.attributes.get('android.text') | default('', true) | length > 0 }}"
actions:
  - action: csomagfigyelo.uzenet
    data:
      futar: "{{ trigger.to_state.attributes.get('android.title') or '' }}"
      szoveg: "{{ trigger.to_state.attributes.get('android.text') }}"
mode: queued
```

Az engedélyezett alkalmazás **minden** értesítése eljut a Home Assistantedbe, a magánüzeneteid is, és a szenzor előzményeiben is megmaradnak. Ha ezt nem szeretnéd, zárd ki a szenzort a `recorder:` beállításnál.

### iPhone-on

A **Parancsok** alkalmazás küldi át az értesítést egy webhookra. iOS 27-en van kipróbálva. A Home Assistantednek a telefonodról elérhetőnek kell lennie, otthonon kívül is `https` címen.

**1. Home Assistant:** vedd fel ezt az automatizmust. A `webhook_id` helyére találj ki egy hosszú, véletlen azonosítót.

```yaml
alias: Viber a csomagfigyelőnek (iPhone)
triggers:
  - trigger: webhook
    webhook_id: HOSSZU_VELETLEN_AZONOSITO
    allowed_methods: [POST]
    local_only: false
conditions:
  - "{{ trigger.json.szoveg | default('', true) | trim | length > 0 }}"
actions:
  - action: csomagfigyelo.uzenet
    data:
      futar: "{{ trigger.json.felado | default('', true) }}"
      szoveg: "{{ trigger.json.szoveg }}"
mode: queued
```

**2. iPhone:** Parancsok → Automatizálás → új automatizálás, futáronként egy.

- **Indító:** értesítés a Viber apptól, ahol az **Üzenet tartalmazza** a futár szavát: `FOXPOST`, `GLS`, `DPD`, `eone.hu` (Express One) vagy `s-day.hu` (Sameday).
- **Művelet:** URL tartalmának lekérése
  - URL: `https://SAJAT_CIM/api/webhook/HOSSZU_VELETLEN_AZONOSITO`
  - Metódus: POST, a kérelem szövegtörzse: JSON
  - `szoveg` = az értesítés szövegtörzse, `felado` = az értesítés címe
  - A Fejlécek maradjon teljesen üres. Egy üres sor is hibát okoz („The network connection was lost”).

**Amire figyelj:**

- A Viber ne legyen lenémítva, és az üzenetek előnézete legyen bekapcsolva az iPhone-on és a Viberben is.
- Ha épp nyitva van a csevegés, nem mindig jön értesítés, és az az üzenet kimarad.
- Ha a futárt más néven mentetted el a névjegyeid közé, nem ismeri fel.
- A webhook címe olyan, mint egy jelszó: aki ismeri, hamis csomagot tehet a listádra. Ne tedd ki sehova.

Automatizálás nélkül is megy: másold ki az üzenetet, és a Fejlesztői eszközök → Műveletek alatt illeszd be a `csomagfigyelo.uzenet` művelet Szöveg mezőjébe.

## Entitások és műveletek

| Entitás | Tartalom |
| --- | --- |
| `sensor.csomagfigyelo_csomagok` | az összes érkező csomag száma, a `csomagok` attribútumban a lista, csomagonként a `postafiokok` mezővel |
| `sensor.csomagfigyelo_ma_erkezo_csomagok` | a ma érkezők, az `osszefoglalo` attribútumban egy sorban |
| `sensor.csomagfigyelo_atveheto_csomagok` | automatában vagy átvevőponton várók |
| `sensor.csomagfigyelo_feladott_csomagok` | amit te adtál fel, és még nem vették át |
| `binary_sensor.csomagfigyelo_ma_jon_csomag` | be, ha ma futárt vársz |

Műveletek: `csomagfigyelo.atvettem` (`id`: csomagszám), `csomagfigyelo.teszt`, `csomagfigyelo.regi_levelek` (`napok`: 1–30), `csomagfigyelo.uzenet` (`szoveg`, `futar`, `postafiok`).

## Adatvédelem

- A leveleid feldolgozása **teljes egészében a saját Home Assistantedben** történik. Az integráció semmit nem küld ki, és nem kérdezi le a futárok oldalait. Microsoft 365-nél közvetlenül a Microsofttól kéri le a leveleidet, köztes szolgáltatás nélkül.
- A levelek szövegét az integráció nem tárolja. A csomagokból a feladót, a csomagszámot, az időpontot, az automata helyét és a nyitókódot jegyzi meg helyben, a csomag lezárásáig. A kipipált csomagnak csak a számát és a futárját őrzi meg további 21 napig, hogy egy újraolvasott levél ne hozza vissza. A nevedet, a lakcímedet és a telefonszámodat nem. Feladott csomagnál a termék nevét, a feladókódot, a célautomatát és Foxpostnál a címzett nevét is megjegyzi, hogy meg tudd különböztetni őket. A címzett lakcímét és telefonszámát nem. A már feldolgozott levelekről nagyjából fél napig egy ujjlenyomatot és az idejüket jegyzi meg, hogy egyiket se dolgozza fel kétszer. A Viber-üzenetek szövegét sem tárolja, csak az ujjlenyomatukat, legalább 14 napig. A futároktól jött, de fel nem ismert levelekből 30 napig a futárt, az időpontot és a tárgy vázlatát őrzi meg: abból csak a szokásos szavak (például „csomag”, „úton”) maradnak meg, a többi helyén … vagy # áll. Ha egy csomagról csak a kézbesítés után értesül, annak a számát és a futárját is 21 napig jegyzi meg.
- A csomaglista nem kerül be az előzmények adatbázisába, az események viszont igen: a Home Assistant alapból 10 napig megőrzi őket. Az IMAP integráció `imap_content` eseményében a levél szövege is benne van, a csomagfigyelő eseményeiben a címzett neve és bekapcsolt kódoknál a nyitókód. Ha ezt nem szeretnéd, vedd fel a `configuration.yaml` fájlba (ha már van `recorder:` szakaszod, abba), és indítsd újra a Home Assistantet. Az automatizmusaid ettől ugyanúgy működnek.

  ```yaml
  recorder:
    exclude:
      event_types:
        - imap_content
        - csomagfigyelo_esemeny
        - csomagfigyelo_feladott
  ```

  A már eltárolt eseményeket a `recorder.purge` művelet törli, `apply_filter: true` beállítással.

## Tudnivalók

- A Kifli.hu csak a rendeléskor és a kiszállítás után ír. A későbbi napra kért rendelés a kért napon magától „ma érkezik” lesz, de erről nem jön `csomagfigyelo_esemeny`. Értesítésnek a [reggeli összefoglalót](#értesítések) használd.
- A feladott csomag útját csak addig látja, ameddig arról levelet kapsz. Pontosabb helyzetért nyisd meg a nyomkövető linket.
- GLS-nél az átvételről csak utánvétes csomagnál (vagy Vinted-eladásnál) jön levél. A többit az X-szel vedd le, különben 3 hét után tűnik el.
- A Vintedes leveleket a termék neve köti össze a feladókódos levéllel, ezért azokat az eladásokat követi, amelyek feladókódja már a telepítés után jött.
- Ha egy futár nem ír levelet a kézbesítésről, a mai csomag **éjfélkor** lekerül a listáról. Másnapi új próbálkozásnál visszakerül.
- Az IMAP integráció ellenőrzésenként csak a legfrissebb levelet adja tovább. Ha egyszerre több futárlevél érkezik, vagy a Home Assistant éppen nem fut, a kimaradt leveleket a csomagfigyelő magától beolvassa a figyelt mappából: induláskor és minden új levél után, általában fél percen, legfeljebb néhány percen belül, és biztonságból óránként is. A levelek olvasatlanok maradnak. Microsoft 365-nél nincs szükség erre.
- A cégnevek a tulajdonosaik védjegyei. A projekt egyik futárcéghez sem kötődik.

## Eltávolítás

1. **Beállítások → Eszközök és szolgáltatások → Magyar csomagfigyelő → ⋮ → Törlés**. Ezzel a tárolt csomagok és nyitókódok is törlődnek.
2. Az irányítópultokról vedd le a kártyákat.
3. Az IMAP integráció beállításaiban ürítsd ki az egyéni eseménysablont, ha a csomagfigyelő töltötte ki. Ha mentés után visszaáll (régebbi Home Assistantben előfordul), töröld és vedd fel újra az IMAP-fiókot.
4. Microsoft 365-nél töröld az alkalmazás hitelesítő adatait a Home Assistantben, és az alkalmazásregisztrációt az Entrában.

## Hibakeresés

| Jelenség | Megoldás |
| --- | --- |
| „Előbb add hozzá a postafiókodat” üzenet | még nincs IMAP integrációd, lásd a 3. lépést |
| Az IMAP hibás jelszót jelez | az alkalmazásjelszót írd be, ne a rendes jelszavadat, szóköz nélkül |
| Jön levél, de nincs csomag | nézd meg, rákerült-e a `Csomag` címke, és be van-e kapcsolva „Az IMAP beállítása helyettem” |
| „Továbbított futárlevél ismeretlen címről” javítási értesítés | ha te továbbítottad, vedd fel a címedet a beállításokban a **Címek, ahonnan továbbítasz** közé; ha nem, hagyd figyelmen kívül |
| „Hiányzik egy figyelt postafiók” javítási értesítés | törölted az IMAP-fiókot; ha újra felvetted, jelöld be a csomagfigyelő beállításaiban |
| Microsoft: `AADSTS50194` | egybérlős az alkalmazásod: a **Microsoft 365** pontot válaszd, a saját bérlőazonosítóddal vagy domaineddel |
| Microsoft: `AADSTS50011` | az átirányítási URI nem egyezik: típusa **Web**, címe `https://my.home-assistant.io/redirect/oauth` legyen |
| Microsoft: `AADSTS7000215` | a titkos kód **értékét** add meg, ne az azonosítóját |
| Microsoft: rendszergazdai jóváhagyás kell | add meg a jóváhagyást az Entrában az API-engedélyeknél |
| „Újra be kell jelentkezni” | jelentkezz be újra; ha a titkos kód járt le, hozz létre újat, és vedd fel az alkalmazás hitelesítő adatai közé |
| Nem látszik a kártya | lásd a [Kártya](#kártya) résznél |
| A korábban megjött csomagok hiányoznak | futtasd a **Régi levelek beolvasása** műveletet |
| Egy futár levele megjött, a csomag mégsem látszik | töltsd le a diagnosztikát: ha a levél az `unrecognised_mails` alatt van, a futár új formában ír, kérlek [jelezd](https://github.com/christophv32/ha-csomagfigyelo/issues/new/choose) |
| „Egy napja nem olvasható a postafiók” javítási értesítés | nézd meg, működik-e az IMAP vagy a Microsoft 365, és nem kér-e új bejelentkezést; ha helyreállt, az értesítés magától eltűnik |

Hibajegyhez csatold a diagnosztikát is: **Beállítások → Eszközök és szolgáltatások → Magyar csomagfigyelő → ⋮ → Diagnosztikai adatok letöltése**. Nevet, címet, csomagszámot és kódot nem tartalmaz, azt viszont igen, hogy melyik futártól jött olyan levél, amelyet nem ismert fel.

Részletes napló:

```yaml
logger:
  logs:
    custom_components.csomagfigyelo: debug
```

## Köszönet

nkaroly redditezőnek az öt Express One-levélért: ezek alapján ismeri fel az automatába érkező csomagokat, a raktártól a kézbesítésig.

Leventének az iPhone-os Viber-átküldésért és a Viber-üzenetek felismerésének javításaiért.

## Licenc

[MIT](LICENSE)
