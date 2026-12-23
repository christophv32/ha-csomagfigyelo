# Magyar csomagfigyelő – Home Assistant integráció

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Validate](https://github.com/christophv32/ha-csomagfigyelo/actions/workflows/validate.yml/badge.svg)](https://github.com/christophv32/ha-csomagfigyelo/actions/workflows/validate.yml)

Kiolvassa a futárok leveleiből, **mikor jön ma a futár, hol vár rád csomag, és meddig veheted át**. Nem kell hozzá regisztráció, API-kulcs vagy futáronkénti belépés: a Home Assistant beépített **IMAP** integrációjára épül. A kártya vele együtt települ.

<img src="images/kartya.png" alt="A csomagfigyelő kártya két ma érkező és egy átvehető csomaggal" width="420">

*(A képeken minden bolt, csomagszám és kód kitalált.)*

## Mit tud?

- **Mai kézbesítések idősávval**, egy idővonalon a pontos idővel. Azt is jelzi, ha a futár késik.
- **Csomagautomaták**: hol van a csomag, mi a határidő, és ha kéred, a nyitókód is.
- **Minden csomag egy helyen**, a bejelentéstől a kézbesítésig, nyomkövető linkkel és az utánvét összegével.
- **Értesítés** bármelyik változásról, saját automatizmussal.
- Az általad **feladott** csomagok leveleit kihagyja.

## Futárok

| Futár | Mit ismer fel |
| --- | --- |
| GLS | bejelentés, mai idősáv, automata + kód + határidő, kézbesítés |
| Express One | feldolgozás, mai idősáv, késés, kézbesítés |
| Foxpost | előértesítés, raktár, automata + kód + határidő, átvétel |
| MPL (Magyar Posta) | feladás, mai idősáv |
| DPD | feladás, mai idősáv, kézbesítés |
| Packeta | úton, átvehető + kód + határidő |
| AlzaBox | átvehető + kód + határidő, átvétel |
| Gebrüder Weiss, UPS, Temu, Eurodis | úton, illetve a várható nap |
| Sameday, DHL, FedEx | ⚠️ csak általános kulcsszavak alapján, valódi levélen még nem ellenőrizve |

A futárok bármikor átírhatják a leveleiket. Ha valamit nem ismer fel, [nyiss egy hibajegyet](https://github.com/christophv32/ha-csomagfigyelo/issues) a levél szövegével, de **előtte töröld belőle a nevedet, a címedet, a csomagszámot és a kódokat**.

## Összekötés lépésről lépésre

Négy lépés, nagyjából 10 perc. Gmaillel mutatom, más szolgáltatónál is ugyanez a menete.

### 1. Alkalmazásjelszó a postafiókhoz

A Home Assistant nem a rendes jelszavaddal lép be, hanem egy külön, bármikor visszavonható jelszóval.

1. Kapcsold be a **kétlépcsős azonosítást** a Google-fiókodban: [myaccount.google.com/security](https://myaccount.google.com/security).
2. Nyisd meg az [alkalmazásjelszavak oldalát](https://myaccount.google.com/apppasswords), írd be névnek, hogy `Home Assistant`, és nyomd meg a **Létrehozás** gombot.
3. A kapott 16 betűs jelszóra a 3. lépésben lesz szükséged. Szóközök nélkül írd be.

### 2. Külön címke a futárok leveleinek (ajánlott)

Így a Home Assistant csak a futárok leveleit látja, a többit nem, és azt a levelet is feldolgozza, amelyet közben elolvastál.

1. A Gmail keresőjében nyomd meg a jobb oldali szűrő ikont, és a **Feladó** mezőbe másold be ezt:

   ```text
   gls-hungary.com OR expressone.hu OR foxpost.hu OR posta.hu OR dpd.hu OR packeta.hu OR alza.hu OR gw-world.com OR ups.com OR orders.temu.com OR eurodis.com OR sameday.hu OR dhl.com OR fedex.com
   ```

2. **Szűrő létrehozása** → jelöld be a **Címke alkalmazása** sort → **Új címke**, neve legyen `Csomag` → **Szűrő létrehozása**.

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

Több postafiókod van? Add hozzá mindegyiket külön.

### 4. A Csomagfigyelő telepítése és hozzáadása

1. HACS → jobb felső ⋮ → **Egyéni tárolók** (Custom repositories) → `https://github.com/christophv32/ha-csomagfigyelo`, típus: **Integration**.
2. Keresd meg a **Magyar csomagfigyelő**-t, telepítsd, és indítsd újra a Home Assistantet.
3. **Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása → Magyar csomagfigyelő**

<img src="images/beallitas.png" alt="A csomagfigyelő beállításai" width="420">

- **Figyelt postafiókok**: jelöld be, amelyikre a futárok írnak.
- **Az IMAP beállítása helyettem**: hagyd bekapcsolva. Az IMAP integráció alapból csak a levelek első 2048 karakterét adja át, a futárok levelei pedig ennél jóval hosszabbak. Ez a kapcsoló megadja neki azt a sablont, amellyel a lényeg átjön.
- **Nyitókódok megjelenítése**: alapból ki van kapcsolva. Falra szerelt tabletnél gondold meg, ki látja.

HACS nélkül: másold a `custom_components/csomagfigyelo` mappát a `config/custom_components/` mappába, majd indítsd újra.

### Működik?

**Fejlesztői eszközök → Műveletek → Csomagfigyelő: Teszt csomag** → felvesz egy kitalált, ma érkező csomagot. A kártyán a pipával leveheted.

A már meglévő leveleid közül csak a legutolsót dolgozza fel, a lista az új levelekkel telik meg.

## Kártya

Irányítópult → szerkesztés → **Kártya hozzáadása → Magyar csomagfigyelő**. Magától megtalálja az adatokat, a beállításai kattintással módosíthatók:

<img src="images/szerkeszto.png" alt="A kártya szerkesztője" width="640">

```yaml
type: custom:csomagfigyelo-card
title: Csomagjaim      # cím
design: szines         # szines | tema (a felületed színei)
timeline: true         # idővonal a mai csomagokról
hide_empty: false      # elrejtés, ha nincs csomag
max: 10
```

A térkép ikon a futár nyomkövető oldalát nyitja meg, a pipa leveszi a csomagot a listáról.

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

## Entitások és műveletek

| Entitás | Tartalom |
| --- | --- |
| `sensor.csomagfigyelo_csomagok` | az összes élő csomag száma, a `csomagok` attribútumban a lista |
| `sensor.csomagfigyelo_ma_erkezo_csomagok` | a ma érkezők, az `osszefoglalo` attribútumban egy sorban |
| `sensor.csomagfigyelo_atveheto_csomagok` | automatában vagy átvevőponton várók |
| `binary_sensor.csomagfigyelo_ma_jon_csomag` | be, ha ma futárt vársz |

Műveletek: `csomagfigyelo.atvettem` (`id`: csomagszám), `csomagfigyelo.teszt`.

## Adatvédelem

- A leveleid feldolgozása **teljes egészében a saját Home Assistantedben** történik. Az integráció semmit nem küld ki, és nem kérdezi le a futárok oldalait.
- A levelek szövegét nem tárolja. A csomagokból a feladót, a csomagszámot, az időpontot, az automata helyét és a nyitókódot jegyzi meg helyben, a csomag lezárásáig. A nevedet, a lakcímedet és a telefonszámodat nem.
- A csomaglista nem kerül be az előzmények adatbázisába.

## Tudnivalók

- Ha egy futár nem ír levelet a kézbesítésről, a mai csomag **éjfélkor** lekerül a listáról. Másnapi új próbálkozásnál visszakerül.
- Az IMAP integráció mindig a legfrissebb levelet adja tovább. Ha két futárlevél ugyanabban a másodpercben érkezik, az egyik kimaradhat.
- A cégnevek a tulajdonosaik védjegyei. A projekt egyik futárcéghez sem kötődik.

## Hibakeresés

| Jelenség | Megoldás |
| --- | --- |
| „Előbb add hozzá a postafiókodat” üzenet | még nincs IMAP integrációd, lásd a 3. lépést |
| Az IMAP hibás jelszót jelez | az alkalmazásjelszót írd be, ne a rendes jelszavadat, szóköz nélkül |
| Jön levél, de nincs csomag | nézd meg, rákerült-e a `Csomag` címke, és be van-e kapcsolva „Az IMAP beállítása helyettem” |
| Nem látszik a kártya | frissítsd az oldalt Ctrl+F5-tel, telefonon zárd be és nyisd meg az alkalmazást |

Részletes napló:

```yaml
logger:
  logs:
    custom_components.csomagfigyelo: debug
```

## Licenc

[MIT](LICENSE)
