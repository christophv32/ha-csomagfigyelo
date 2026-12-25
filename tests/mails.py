"""Made-up mails in the couriers' wording: (sender, subject, text). No real person or parcel."""
NAME = "Kedves Minta Mária!"
MAILS = {
    "gls_info": ("noreply@gls-hungary.com", "GLS csomag információ / GLS parcel information",
        f"{NAME} Ezúton értesítünk, hogy partnerünk csomago(ka)t készített össze számodra. Feladó: Minta Bolt "
        "Csomagszám: 1234567890 Átvételi PIN-kód: AB12C Utánvét összege: 0"),
    "gls_today": ("noreply@gls-hungary.com", "GLS 1234567890 mai kézbesítése / GLS 1234567890 delivery today",
        f"{NAME} Tervezett kézbesítés: 11:00 - 14:00 Átvételi PIN-kód: AB12C Utánvét összege: 12990 Feladó: Minta Bolt "
        "Csomagszám: [1234567890](https://gls.example/?x=1) Ügyfélszolgálat H-P: 7:00 - 20:00"),
    "gls_locker": ("noreply@gls-hungary.com", "Értesítés a 1234567890 számú csomag GLS Automatába helyezéséről",
        f"{NAME} Ezúton értesítünk, hogy 1234567890 számú csomagodat elhelyeztük. GLS Automata: GLS Automata Minta tér "
        "1111 Budapest Minta tér 1 [Automata megnyitása térképen](https://m.example) Nyitókód: 123456 "
        "Átvételi határidő: 2027.01.20 Ha nem veszed át Feladó: Minta Bolt Felhívjuk a figyelmedet"),
    "gls_posted": ("noreply@gls-hungary.com", "GLS Csomagja érkezik/GLS Parcel delivery",
        "***For english version please scroll down*** Tisztelt Címzett! Ezúton értesítjük, hogy 1234567890 csomagszámon "
        "csomagot adtak fel Önnek, melyet a futárunk felvett a GLS Automatából. "
        "Feladó neve és címe: Minta Mária, Minta utca 2. 1111 Budapest Címzett neve és címe: GLS Automata Minta Market, "
        "Minta tér 1. 1111 Budapest Utánvét összege: 0 A belföldi csomagot a következő munkanapon megkíséreljük kézbesíteni "
        "Önnek. Nemzetközi szállítás több napot vesz igénybe. A csomagot a 1234567890 csomagszámon tudja nyomon követni "
        "(https://gls.example). Dear Addressee, Please be informed that a parcel with the parcel number 1234567890 has been "
        "dispatched to you and has been picked up by our courier from the GLS ParcelLocker."),
    "gls_survey": ("noreply@gls-hungary.com", "GLS elégedettségi kérdőív",
        '<html><body>Kedves Címzett! <a href="https://q.example/?shippingRole=consignee&parcel_id=1234567890">Kitöltöm</a></body></html>'),
    "gls_order": ("doNotReply@gls-hungary.com", "Sikeres megrendelés | Order successful",
        "SIKERES MEGRENDELÉS Megrendelésed sikeres volt. Csomag 1. Csomagszám: 01000000005 Görgess le! PIN-kód: 0123456 "
        "Kézbesítési cím: GLS Automata Minta tér 1111 Budapest Címzett adatai: x"),
    "gls_dropped": ("noreply@gls-hungary.com", "GLS csomagátvétel / parcellocker dropoff",
        "***For English version please scroll down*** Kedves Feladó! Csomagját sikeresen behelyezte a GLS Automatába. "
        "Címzett neve és címe: GLS Automata Minta tér, Minta tér 1. 1111 Budapest. Utánvét összege: 0 "
        "A csomagot az alábbi csomagszámon tudja nyomon követni: 1000000005. (https://gls.example)"),
    "gls_sent": ("noreply@gls-hungary.com", "GLS csomagátvétel / parcellocker dropoff",
        "Kedves Feladó! Tájékoztatjuk, hogy a 1000000005 számú csomagot futárunk felvette a GLS Automatából. "
        "Címzett neve és címe: Minta Mária, Minta utca 2. 1111 Budapest. Utánvét összege: 5000 HUF"),
    "gls_cod": ("noreply@gls-hungary.com", "Utánvét értesítő / COD message",
        "az általad feladott csomaghoz tartozó utánvét összegét Utánvét összege: 5000 HUF Csomagszám: 1000000005"),
    "eo_processing": ("ertesites@expressone.hu", "Küldemény feldolgozása megkezdődött",
        "Tisztelt Minta Mária! Értesítjük, hogy a(z) Minta Áruház partnerünk az Ön részére kézbesítendő küldeményét "
        "várhatóan 2027-01-16 napon kézbesítjük. 158000000000000000000001"),
    "eo_announced": ("ertesites@expressone.hu", "Előzetes értesítés csomag érkezéséről",
        "Tisztelt Minta Mária! Értesítjük, hogy a(z) Minta Áruház - partnerünk az Ön részére kézbesítendő, 1 darab csomagból álló "
        "küldemény feladását jelezte felénk. A küldemény átadása futárszolgálatunk részére még nem történt meg. Amennyiben a feladó "
        "átadja a csomagot, a kézbesítés 8 munkanapon belül várható. A TÉNYLEGES SZÁLLÍTÁS REGGELÉN ÉRTESÍTŐ E-MAILT KÜLDÜNK ÖNNEK. "
        "Kézbesítési információk A kiszállítás napján reggel újabb értesítést küldünk, amely tartalmazza: a kézbesítés várható "
        "időpontját, szűkítve azt, 2 órás időablakra Küldemény adatai Küldeményszám: 158000000000000000000001 Címzett: Minta Mária "
        "Budapest Minta utca 2. 1111 Telefonszám: 36000000000 Fizetendő összeg: 0 Ft. Várható kézbesítési idő: 10:24 – 14:24, "
        "amely nem időgarantált szolgáltatás The parcel has not yet been handed over to our courier service."),
    "eo_announced_no_number": ("ertesites@expressone.hu", "Előzetes értesítés csomag érkezéséről", "Tisztelt Minta Mária! Csomagja érkezik."),
    "eo_today": ("ertesites@expressone.hu", "Csomag kézbesítés ma – ETA és módosítás",
        "<style>p{a:b}</style><p>Értesítjük, hogy a(z) Minta Áruház partnerünk által feladott küldemény</p>"
        "<td>158000000000000000000001</td><td>Ref. nr.: 158000000000000000000001</td><td>ETA:</td><td>13:22-15:22</td>"),
    "eo_late": ("ertesites@expressone.hu", "Késik a kézbesítés – új ETA: 5 perc",
        "Értesítjük, hogy a 158000000000000000000001 (Ref. nr.: 158000000000000000000001) küldeményszámon nyilvántartott "
        "küldemény a korábban megadott 13:22-15:22 időintervallumban nem került kézbesítésre. Várható kézbesítési időpont: "
        "20 perc múlva (2027.01.15 dátummal, 15:30 időponthoz képest)"),
    "eo_done": ("ertesites@expressone.hu", "Küldemény kézbesítve",
        "Tisztelt Minta Mária! Minta Áruház által 158000000000000000000001 (Ref. nr.: 1) számon feladott küldemény átadásra került."),
    "eo_box_depot": ("ertesitesek@allegromail.com", "Express One értesítő 2027.01.14.",
        "Tisztelt Minta Mária! Értesítjük, hogy a(z) Allegro International Marketplace partnerünk az Ön részére kézbesítendő, 1 darab "
        "csomagból álló küldeményének feldolgozását megkezdtük a központi raktárunkban ( fizikálisan érkeztettük ). A kapott információ "
        "alapján, várhatóan 2027-01-15 napon kézbesítjük azt/azokat Önnek. A küldeményt a következő küldeményszámon tartjuk nyilván: "
        "158000000000000000000002 Ref. nr.: A000B1CDE2 Kézbesítési adatok: Név: ExoBox - Budapest, Minta tér 1. - Mintabolt Cím: Budapest Minta tér 1. 1111 Megközelíthetőség "
        "A küldemény átvételekor fizetendő összeg: 0 Ft. Honlap: www.expressone.hu"),
    "eo_box_failed": ("ertesitesek@allegromail.com", "Sikertelen kézbesítés – új kísérlet holnap",
        "Tisztelt Minta Mária! Rendszerünk nyilvántartása szerint a(z) Allegro International Marketplace partnerünk által, az Ön részére "
        "feladott 1 csomagból álló küldemény a mai napon nem került kézbesítésre. Az átvételi pont adatai: Név: ExoBox - Budapest, Minta tér 1. - Mintabolt Cím: Budapest Minta tér 1. 1111 Megközelíthetőség "
        "A küldeményt a következő küldeményszámon tartjuk nyilván: 158000000000000000000002 Ref. nr.: A000B1CDE2 A kézbesítés "
        "sikertelenségének oka: Feldolgozás folyamatban A küldemény kézbesítését a 2027-01-16 munkanapon kíséreljük meg. "
        "A http://tracking.expressone.hu/ linkre kattintva"),
    "eo_box_today": ("ertesitesek@allegromail.com", "Csomag úton az automatába – ma érkezik",
        "Tisztelt Minta Mária! Értesítjük, hogy a(z) Allegro International Marketplace partnerünk által az Ön részére feladott 1 darab "
        "csomagból álló küldeményt futárunk a mai napon kézbesítésre átvette: 158000000000000000000002 Ref. nr.: A000B1CDE2 "
        "A küldeményt futárunk a mai napon előreláthatóan 15:23-17:23 óra között az alábbi csomagautomatába szállítja ki: "
        "Az átvételi pont adatai: Név: ExoBox - Budapest, Minta tér 1. - Mintabolt Cím: Budapest Minta tér 1. 1111 Megközelíthetőség E-mail: ugyfelszolgalat@expressone.hu"),
    "eo_box_ready": ("ertesitesek@allegromail.com", "Csomagja átvehető az automatában",
        "Tisztelt Minta Mária! Az Ön 158000000000000000000002 (Ref. nr.: A000B1CDE2) számú Allegro International Marketplace csomagja "
        "átvételre készen áll az alábbi átvevőhelyen: ExoBox - Budapest, Minta tér 1. - Mintabolt Az átvételhez szükséges nyitókód: 123456 "
        "Csomagját legkésőbb az alábbi időpontig veheti át: 2027-01-18 14:31:43 Az átvételi pont adatai: Cím: Nyitvatartás: "
        "ExoBox - Budapest, Minta tér 1. - Mintabolt Budapest Minta tér 1. 1111 Hétfő: 00:00-23:59 Kedd: 00:00-23:59 "
        "http://tracking.expressone.hu/"),
    "eo_box_done": ("ertesitesek@allegromail.com", "Küldemény kézbesítve",
        "Tisztelt Minta Mária! Allegro International Marketplace által 158000000000000000000002 (Ref. nr.: A000B1CDE2) számon feladott "
        "küldemény 2027-01-15 20:07:00 időpontban átadásra került. Bővebb kézbesítési információ a következő linken érhető el: "
        "http://tracking.expressone.hu/ Kérjük, töltse ki a mellékelt minőségbiztosítási kérdőívünket."),
    "eo_home_depot": ("ertesites@expressone.hu", "Express One értesítő 2027.01.14.",
        "Értesítjük, hogy a(z) Minta Áruház partnerünk küldeményének feldolgozását megkezdtük, várhatóan 2027-01-15 napon kézbesítjük. "
        "158000000000000000000001 Kézbesítési adatok: Név: Minta Mária Cím: Budapest Minta utca 2. 1111"),
    "eo_point": ("ertesites@expressone.hu", "Csomag érkezik átvételi pontra – utánvét",
        "Tisztelt Minta Mária! Értesítjük, hogy a(z) Minta Áruház - partnerünk az Ön részére kézbesítendő, 1 darab csomagból álló küldeménye "
        "annak érdekében, hogy mielőbb átadásra kerüljön az alábbi kézbesítési helyre kerül kiszállításra: Végleges átvételi hely címadatok: "
        "Név: ExoBox - Budapest, Minta tér 1. - Mintabolt Cím: Budapest Minta tér 1. 1111 A kapott információ alapján, várhatóan 2027-01-16 "
        "napon kézbesítjük azt a fentebb megadott átvételi helyre. A küldemény átvételekor fizetendő összeg: 0 Ft. A küldeményt a következő "
        "számon (fuvarlevélszám) tartjuk nyilván: 158000000000000000000001 Ref. nr.: AP00000000000001"),
    "eo_soon": ("ertesites@expressone.hu", "Futár 15 percen belül érkezik",
        "Tisztelt Minta Mária! A(z) 158000000000000000000001 küldeményszámon nyilvántartott, Minta Áruház partnerünk által az Ön részére "
        "feladott 1 darab csomagból álló küldeményt futárunk 10 percen belül az alábbi címre szállítja ki: Név: Minta Mária Minta utca 2. "
        "Cím: Budapest 1111 Üdvözlettel: Express One Futár (+36000000000)"),
    "fox_redirect": ("no-reply@foxpost.hu", "Csomagod átirányítjuk",
        f"{NAME} Ezúton értesítünk, hogy a FOXPOST rendszerében egy csomag feladásához szükséges csomagszámot hoztak létre. A csomagot még nem "
        "adták át a FOXPOST részére. A csomag adatai: Feladó: Minta Kft. Csomagszám: CLFOX100000000000001 Célátvételi pont: A(z) FOXPOST A-BOX "
        "Minta utca csomagautomatánk telítettsége miatt, annak érdekében, hogy csomagodat mielőbb átvehesd, átirányítjuk azt a következő "
        "átvételi pontra: FOXPOST A-BOX Minta tér. Kézbesítés típusa: Csomagautomata Az átvételi pont pontos címe: 1111 Budapest, Minta tér 1."),
    "fox_redirected": ("no-reply@foxpost.hu", "FOXPOST csomag átirányítása",
        f"{NAME} A(z) FOXPOST A-BOX Minta utca csomagautomatánk telítettsége vagy műszaki hibája miatt, annak érdekében, hogy Minta Kft. által "
        "küldött CLFOX100000000000001 számú csomagodat mielőbb átvehesd, átirányítottuk azt a következő automatába: FOXPOST A-BOX Minta tér. "
        "Automatánk pontos címe: 1111 Budapest, Minta tér 1."),
    "fox_collected": ("no-reply@foxpost.hu", "Csomagodat begyűjtöttük partnerünktől",
        f"{NAME} CLFOX100000000000001 számú csomagodat Minta Kft. partnerünk átadta részünkre, már úton van a raktárunkba."),
    "fox_collected_locker": ("no-reply@foxpost.hu", "Csomagodat begyűjtöttük a feladási automatából",
        f"{NAME} CLFOX100000000000001 számú csomagodat futárunk begyűjtötte a feladási automatából, így már a küldemény úton van raktárunkba, "
        "hogy feldolgozzuk és kiszállítsuk részedre."),
    "fox_started": ("no-reply@foxpost.hu", "Küldeményed elindult feléd",
        f"{NAME} Örömmel értesítünk, hogy Minta Anna csomagot adott fel számodra FOXPOST-on keresztül. Amint megérkezik a küldeményed a(z) "
        "FOXPOST A-BOX Minta utca átvételi pontra, SMS-ben vagy Viber üzenetben és e-mailben is elküldjük az átvételhez szükséges nyitókódot. "
        "Csomagod azonosítószáma: CLFOX100000000000001"),
    "fox_full": ("no-reply@foxpost.hu", "Csomagod felszabaduló helyre várakozik",
        f"{NAME} CLFOX100000000000001 számú csomagodat a célautomata túltelítettsége miatt egyelőre nem tudjuk kézbesíteni. Amint szabadul fel "
        "hely, csomagodat behelyezzük, majd e-mail értesítésben is elküldjük az átvételhez szükséges nyitókódot."),
    "fox_person": ("no-reply@foxpost.hu", "Csomagodat személyesen átveheted",
        "Kedves Ügyfelünk! Az általad választott Minta Park automata telítettsége miatt, hogy mihamarabb kézhez vehesd CLFOX100000000000001 "
        "számú csomagod, kollégánk 2027-01-16 (szombat) 15:00 - 19:00 között a(z) Minta Park | az automatánk feletti területen található FOXPOST "
        "ideiglenes csomagátadó pontjában személyesen vár, hogy átadhassa küldeményed. Csomagod kódja: 331 Ha csomagod utánvétes, a helyszínen "
        "bankkártyával tudod kifizetni."),
    "fox_code": ("no-reply@foxpost.hu", "Minta Anna részére küldendő csomagod feladási kódja megérkezett",
        "Kedves Minta Mária, Csomagfeladási kódod a következő: 123456789 A fenti kódot kell megadnod az automata Csomagküldés menüjén belül, "
        "amikor feladod a csomagot. Csomag azonosítója: CLFOX100000000000002"),
    "mpl_old": ("kozponti.ertesites@posta.hu", "Csomagküldemény",
        "Tisztelt Minta Mária! Csomagküldemény Értesítjük, hogy csomagküldeményt adtak fel Önnek. Küldemény adatai Feladó: Minta Bolt "
        "Küldeményazonosító: PBE8T10000001 Feladás dátuma: 2027.01.14. Árufizetési összeg: 35190 Ft"),
    "mpl_office": ("kozponti.ertesites@posta.hu", "Csomagod a postán átvehető",
        f"{NAME} Csomagod 2027.01.25-ig átvehető az alábbi postán: Átvétel helye: Budapest 1 posta Átvétel címe: 1111 Budapest, Minta tér 1 "
        "Nyitvatartás: H:08:00-18:00 Átvehető: 2027.01.15 - 2027.01.25. Feladó: Minta Bolt Csomagazonosító: PN10000000001 Kérjük"),
    "mpl_foreign": ("kozponti.ertesites@posta.hu", "Nemzetközi küldeménye érkezett",
        "Tisztelt Minta Mária! Nemzetközi küldeménye érkezett Értesítjük, hogy küldeménye átvehető az alábbi helyszínen 2027.01.31-ig. "
        "Átvétel helye: Budapest 1 posta Átvétel címe: 1111 Budapest, Minta tér 1 A térkép megnyitásához kattintson ide "
        "Nemzetközi küldeményazonosító: LT100000001GB Átvehető: H:08:00-18:00"),
    "mpl_customs": ("kozponti.ertesites@posta.hu", "Online fizetés",
        "Tisztelt Ügyfelünk! Vámkezelt nemzetközi küldemény online fizetése Értesítjük, hogy nemzetközi postai küldeménye érkezett a Magyar "
        "Posta kezelésébe, melynek vámkezelését elvégeztük. Küldemény azonosító: LT100000001GB Hozzáférési kód: 100000 "
        "Online fizetési határidő: 2027.01.17. 09:38"),
    "mpl_opinion": ("kozponti.ertesites@posta.hu", "Véleménye fontos számunkra!",
        "Tisztelt MINTA MÁRIA! A PKVF100000001 küldemény kézbesítése sikeresen megtörtént. Ezúton is köszönjük"),
    "mpl_posted": ("kozponti.ertesites@posta.hu", "Csomagautomata szolgáltatás igénybevétele",
        "Tisztelt Minta Mária! Csomagautomata szolgáltatás igénybevétele Értesítjük, hogy az Ön által kezdeményezett Csomagautomata tranzakciót "
        "regisztráltuk. Tájékoztatjuk, hogy a jelen értesítés nem minősül a postai küldemény felvételéről szóló igazolásnak. A feladásról szóló "
        "visszaigazolást, a csomag felvételét követően újabb üzenetben juttatjuk el Önhöz. Küldeményazonosító: PIE8T10000002"),
    "dpd_locker": ("noreply@dpd.hu", "Értesítés 16380000000001 DPD POLSKA SP. Z.O.O./Minta küldemény átvételi lehetőségéről",
        "Tisztelt Címzett! Értesítjük, hogy a(z) DPD POLSKA SP. Z.O.O./Minta partnerünk által az Ön részére feladott 16380000000001 csomago(ka)t "
        "futárunk a mai napon elhelyezte az Ön által kiválasztott csomagautomatába. Feladó és csomagszám Csomagautomata címe DPD POLSKA SP. "
        "Z.O.O./Minta DPD AlzaBox (Minta) '''' 16380000000001 1111 BUDAPEST, MINTA U. 1. Információk: Utánvét: 0.0 Ft A küldemény átvételéhez "
        "szükséges pinkód: 123456 Tájékoztatjuk, hogy az Ön által kiválasztott csomagautomatából a behelyezést követő másnap éjfélig van lehetősége"),
    "dpd_redirected": ("noreply@dpdgroup.com", "Your parcel 16380000000001 was redirected successfully",
        "Dear Minta Mária, According to your instructions your parcel from Minta SE c/o DPD HU will be delivered on 2027-01-18 at the agreed "
        "location. Parcel number: 16380000000001 Where: Minta Mária 1111 Budapest"),
    "packeta_posted": ("noreply@packeta.hu", "Információ a csomagról",
        "Tisztelt Ügyfelünk! megerősítjük, hogy a Z 100 0000 002 számú csomagot átvettük szállításra, és azt a kiválasztott címzettnek "
        "kézbesítjük."),
    "temu_packeta": ("notice@orders.temu.com", "Temu csomagja megérkezett az átvevőpontra.",
        "Adataid védelme érdekében a Temu soha nem adja ki az e-mail-címedet harmadik félnek. Tisztelt Ügyfelünk! az Ön Z 100 0000 001 számú "
        "csomagja feladótól Minta Fulfilment átvételre készen áll az alábbi átvevőhelyen: Budapest, Minta tér 1. Az átvételhez szükséges jelszó "
        "ABCDE . Csomagját átveheti legkésőbb az alábbi napon 2027.01.22. Csomag nyomkövetés Z 100 0000 001."),
    "temu_shipped": ("temu@orders.temu.com",
        "Rendelés úton, és elérhető a(z) Packeta nyomonkövetési száma (Rendelésazonosító: #PO-090-10000000000000001)",
        f"{NAME} Megrendelésedet elküldték, és a nyomonkövetési szám elkészült. A(z) Packeta nyomonkövetési szám: Z1000000001."),
    "temu_moving": ("temu@orders.temu.com",
        "Temu rendelésed szállítási állapota frissült ekkor: 2027. január 15. 05:51 (#PO-090-10000000000000001)",
        f"{NAME} Íme a csomagod legutóbbi nyomonkövetési frissítései: Vámellenőrzés befejeződött"),
    "bhs_today": ("swh_noreply@bhstrans.hu", "BHS Express - csomag értesítő",
        "Tisztelt MINTA MÁRIA! Ezúton értesítjük, hogy a partnerünk által feladott csomago(ka)t a mai napon kézbesítjük ön részére a következők "
        "szerint. Tervezett kézbesítés: 8:00-17:00 Kézbesítési cím: 1111 Budapest, Minta utca 2. Feladó: MINTA KFT. "
        "Csomagszám: [ BHS202701150000000001-1](https://bhs.example) Utánvét összege: 0 HUF"),
    "hdt_tomorrow": ("noreply@homedt.hu", "HDT küldemény érkezési értesítés",
        "Tisztelt Minta Mária!<br /><br />Önnek holnap küldeménye érkezik! <br /><br />Feladó: Minta Telekom<br>Kövesse nyomon küldeményét a "
        "HDT App-ban <br />Küldemény azonosító: 1000001 <br />Megrendelő neve: Minta Mária"),
    "kumi_announced": ("ertesites@kumifutar.hu", "#1000001# Kumi Futár - Előzetes szállítási információ",
        "Tisztelt Minta Mária! A mai napon Partnerünk (Minta Kft.) szállítási megbízást rögzített a rendszerünkben. A megbízást rendszerünk "
        "befogadta, de a küldeményt Partnerünk még nem adta át részünkre. Utánvét összege: 80.770 Ft Fizetési opció: készpénz "
        "A küldemény azonosítója: 00 001 000 001 (KI - MINTA) (biztonsági kód: aBcDe1)"),
    "eo_no_number": ("ertesites@expressone.hu", "Újdonság: csomagod átvehető lesz automatában is", "Próbáld ki az ExoBoxot!"),
    "fox_way": ("no-reply@foxpost.hu", "Csomagod már a raktárunkban van",
        f"{NAME} Csomagod, amelyet Minta Kft. adott fel számodra, már raktárunkban van, hamarosan kiszállításra kerül ide: "
        "FOXPOST A-BOX Minta utca Amint átvehető csomagod, elküldjük a kódod. azonosítószáma: CLFOX100000000000001"),
    "fox_ready": ("no-reply@foxpost.hu", "Csomagod megérkezett",
        f"{NAME} Ezúton értesítünk, hogy Minta Kft. által feladott csomagod megérkezett. Csomagautomata megnevezése: "
        "FOXPOST A-BOX Minta utca Csomagautomata pontos címe: 1111 Budapest, Minta utca 1. Megközelítés: jobb oldalt "
        "Nyitókód: 111222333 azonosítószáma: CLFOX100000000000001 Csomagátvétel határideje: 2027-01-18 11:19"),
    "fox_done": ("no-reply@foxpost.hu", "A csomagküldés teljesült", "Ezúton igazoljuk, hogy a folyamat lezárult."),
    "fox_dropped": ("no-reply@foxpost.hu", "Igazolás FOXPOST csomagfeladásról: CLFOX100000000000009",
        f"{NAME} Alább található csomagfeladási igazolásod: Csomagszám: CLFOX100000000000009 Címzett neve: Példa Péter "
        "Címzett telefonszáma: +36000000000 Célautomata: FOXPOST A-BOX Példa tér Feladás időpontja: 2027-01-15 07:14"),
    "fox_partner": ("no-reply@foxpost.hu", "Csomagodat előkészítettük átadásra üzleti partnerünk részére",
        f"{NAME} Tájékoztatunk, hogy a CLFOX100000000000009 számú külföldre küldött csomagodat átadtuk"),
    "fox_sent": ("no-reply@foxpost.hu", "Csomagodat a címzett átvette",
        f"{NAME} Ezúton értesítünk, hogy feladott csomagodat Példa Péter sikeresen átvette a FOXPOST automatából. CLFOX100000000000009"),
    "packeta_sent": ("noreply@packeta.hu", "A címzett átvette a csomagot", "Csomag Z 100 2000 400 Tisztelt Feladó!"),
    "vinted_code": ("no-reply@vinted.hu", "Kék sapka szállítási kódja – FELHASZNÁLHATÓ: 2027. 01. 20. 16:34",
        "Kedves minta, Szállítási információk Termék: Kék sapka Nyomkövetési kód: CLFOX100000000000009 "
        "Szállítási határidő: 2027. 01. 20. 16:34 Szállítási kód 1234567 A tranzakciót"),
    "vinted_code_z": ("no-reply@vinted.hu", "Zöld sál szállítási kódja – FELHASZNÁLHATÓ: 2027. 01. 20. 16:34",
        "Nyomkövetési kód: Z1002000400 Szállítási határidő: 2027. 01. 20. 16:34"),
    "vinted_way": ("no-reply@vinted.hu", "Friss hírek a(z) Kék sapka termékhez kapcsolódó megrendelésről",
        "Szia! A csomag úton van a vevőhöz! A termék várható kiszállítása: 18. jan. - 22. jan. (Kék sapka)."),
    "vinted_wait": ("no-reply@vinted.hu", "Friss hírek a(z) Kék sapka termékhez kapcsolódó megrendelésről",
        "Szia! Arra várunk, hogy minta123 átvegye a megrendelését."),
    "vinted_done": ("no-reply@vinted.hu", "Friss hírek a(z) Kék sapka termékhez kapcsolódó megrendelésről",
        "Szia! minta123 megkapta a megrendelését."),
    "vinted_bought": ("no-reply@vinted.hu", "Friss hírek a(z) Piros cipő termékhez kapcsolódó megrendelésről",
        "Szia! A csomag úton van! A termék várható kiszállítása: 18. jan. - 22. jan. (Piros cipő)."),
    "mpl_new": ("kozponti.ertesites@posta.hu", "Csomagot adtak fel neked",
        f"{NAME} Csomag adatai Feladó: Minta Bolt Csomagazonosító: PN11K00000001 Feladás dátuma: 2027.01.14."),
    "mpl_today": ("kozponti.ertesites@posta.hu", "Csomagja a kézbesítőnél van",
        "Feladó: Minta Bolt Küldeményazonosító: PN11K00000001 Várható érkezés: 12:00 - 15:00 között"),
    "dpd_new": ("noreply@dpd.hu", "Értesítés 10000000000001 Mintashop küldemény feladásáról .", "Tisztelt Címzett!"),
    "dpd_today": ("noreply@dpd.hu", "Értesítés 10000000000001 Mintashop küldemény mai kézbesítéséről .",
        "A csomago(ka)t futárunk a mai napon várhatóan 14:32 – 15:32 között szállítja ki. Utánvét: 0.0 Ft"),
    "dpd_done": ("noreply@dpd.hu", "Értesítés 10000000000001 sikeres kézbesítéséről", "Tisztelt Címzett!"),
    "packeta_ready": ("noreply@packeta.hu", "A csomag készen áll átvételre",
        "Csomag Z 100 2000 300 Tisztelt Ügyfelünk! A MINTA feladótól kapott csomagja készen áll. Kód a rekesz kinyitásához "
        "0 1 2 3 4 5 A csomagpont, ahova küldeményét kézbesítik: Z-BOX Minta út 5. Mutasd térképen Átvehető legkésőbb 2027.1.17 23:59 -ig."),
    "alza_ready": ("segito@alza.hu", "Vedd át 1000000001 sz. megrendelésed",
        "1000000001 sz. megrendelésed megérkezett a(z) Budapest - Minta u. (Bolt) AlzaBoxba, melynek címe: Minta u. 20, Budapest. "
        "(térkép) Az átvétel határideje 001 234 2790,00 Ft Vasárnap 01.17. 23:59"),
    "alza_late": ("segito@alza.hu", "1000000001 sz. megrendelésed késve érkezik",
        "A számú megrendelésedet átadtuk a szállítónak. Megrendelés 1000000001 Elnézésedet kérjük a késésért Kedves Vásárlónk! A rendelésed már "
        "úton van. Nagyon sajnáljuk, de a rendelésed nem lesz időben előkészítve az átvételre. A kézbesítés várható időpontja legkésőbb: "
        "2027.01.16. 12:00"),
    "alza_last_day": ("segito@alza.hu", "A mai az utolsó nap, amikor 1000000001 sz. megrendelésed átveheted.",
        "Megrendelés 1000000001 Ne feledd el átvenni a megrendelésed 1000000001 sz. megrendelésed már rád vár itt: AlzaBox - Budapest - "
        "Minta u. (Bolt), a cím: Minta u. 20, Budapest (térkép/navigáció), ám csak a következő időpontig: vasárnap 01.17. 23:59. Kód az "
        "átvételhez A fizetendő összeg Az átvétel határideje 001 234 2790,00 Ft Vasárnap 01.17. 23:59"),
    "alza_extended": ("segito@alza.hu", "A(z) 1000000001 sz. megrendelés átvételének meghosszabbítása",
        "Megrendelés 1000000001 Az átvételi időt meghosszabbítottuk Kedves Vásárlónk! Ezúton megerősítjük, hogy 1000000001 sz. megrendelésed "
        "átvételi határidejét meghosszabbítottuk. A megrendelés itt vár rád: AlzaBox - Budapest - Minta u. (Bolt), cím: Minta u. 20, Budapest "
        "(térkép/navigáció). Kód az átvételhez A fizetendő összeg Az átvétel határideje 001 234 2790,00 Ft Kedd 01.19. 23:59"),
    "alza_shop": ("segito@alza.hu", "Vedd át 1000000002 sz. megrendelésed",
        "Megrendelés 1000000002 A megrendelésed átvételre kész 1000000002 megrendelésed készen áll az átvételre Alza.hu Budapest - bemutatóterem "
        "üzletünkben, melynek címe: Minta krt. 5, Budapest. (térkép/navigáció) Nyitvatartási idő: Hé-Va 8-21|12.24-26. zárva Az átvételhez "
        "szükséges kód Fizetendő összeg Az átvétel határideje 123456 114990 Ft szombat 2027.01.16. 20:15"),
    "alza_sent": ("segito@alza.hu", "1000000003 sz. megrendelésed épp most küldtük el.",
        "A 1000000003 számú megrendelésedet átadtuk a szállítónak, amely a következő időpontban fogja kézbesíteni azt: 2027.01.16."),
    "bhs_announced": ("swh_noreply@bhstrans.hu", "BHS Express - csomag értesítő",
        "Tisztelt MINTA MÁRIA! Értesítjük, hogy partnerünk csomago(ka)t rögzített és készített össze az ön részére. A csomag(ok) kézbesítési "
        "idejéről értesítést küldünk. Feladó: MINTA KFT. Csomagszám: [ BHS202701150000000001-1 ](https://bhs.example) Utánvét összege: 0 HUF "
        "Fizetési opció: Tervezett kézbesítés: 2027.01.16. (Amennyiben partnerünk a mai napon átadja részünkre a csomago(ka)t.)"),
    "hdt_announced": ("noreply@homedt.hu", "HDT küldeményküldés - értesítés",
        "Tisztelt Ügyfelünk!<br><br> Kövesse nyomon küldeményét a HDT App-ban vagy az alábbi internetes oldalon: HDT nyomonkövetés<br><br>"
        "Feladó: Minta Telekom<br>Megrendelés adatai: <br> Küldemény azonosító: 1000001 <br>Feladó neve: Minta Mária"),
    "sprint_pickup": ("info@cs-sprint.hu", "CS-SPRINT Árufelvétel (CSK00000001)",
        "Tisztelt Ügyfelünk! Az árufelvétel megrendelve. *A küldemény adatai:* | Fuvarlevélszám: | *CSK00000001* | Fizetendő utánvét összege: | "
        "*12 990 Ft* | Árufelvétel helye: | *Minta E.V.* | Megbízó cégnév: | *Minta E.V. [00001]* | Árufelvétel várható ideje: | 2027-01-16"),
    "alza_order": ("segito@alza.hu", "Már dolgozunk rajta. / 1000000001 sz. megr.", "Megrendelés 1000000001"),
    "gw_today": ("noreply.hungary@gw-world.com", "Gebrüder Weiss küldemény információ",
        "A(z) www.minta.hu partnerünk megbízásából 700000001 sz. küldemény a mai napon kerül kiszállításra."),
    "ups_tomorrow": ("pkginfo@ups.com", "UPS-frissítés: Holnapi kézbesítésre ütemezett csomag",
        "A csomagja holnap érkezik. A következőtől: MINTA GMBH Értesítések kérése 1Z0000000000000001"),
    "temu_early": ("temu@orders.temu.com", "Értesítés: Temu rendelésed kézbesítés alatt (#PO-090-00000000000000001)", "A csomagod"),
    "dhl_generic": ("noreply@dhl.com", "Your shipment is out for delivery", "Tracking Number: AB100000001DE"),
    "dpd_prepared": ("noreply@dpd.hu", "Értesítés 10000000000001 küldemény előkészítéséről",
        "Tisztelt Címzett! Értesítjük, hogy a(z) Mintashop partnerünk az Ön részére kézbesítendő csomago(ka)t készített össze."),
    "kifli_order": ("info@kifli.hu", "Megrendelés a Kifli.hu-ról #1000000007",
        "A megrendelés megerősítése #1000000007 Minta Mária +36301234567 Szo 2027. jan. 16. 8:00 - 9:00 Minta utca 1, 1111 Budapest "
        "Emelet: 1 15 133,00 Ft Online fizetve - már fizetve Megjegyzés kapucsengő: 1 Hétfőtől - Vasárnap 06:00 - 23:00"),
    "kifli_express": ("info@kifli.hu", "Megrendelés a Kifli.hu-ról #1000000008",
        "A megrendelés megerősítése #1000000008 Minta Mária Pé 2027. jan. 15. 9:45-ig Minta utca 1, 1111 Budapest"),
    "kifli_done": ("info@kifli.hu", "Milyen volt a vásárlásod?", "A megrendelés értékelése #1000000007 Milyen volt a vásárlásod?"),
    "kifli_credit": ("info@kifli.hu", "Köszönjük a visszaküldési csomagolást", "Üdvözlünk, a fiókodban 200 kredit jóváírást kaptál."),
    "kifli_news": ("info@kifli.hu", "Új, heti Xtra ajánlataid! 🛒", "Rendelj 2027. jan. 16. 8:00 - 9:00 között!"),
    "allegro_way": ("ertesitesek@allegro.com", "A csomagod már úton van! Tartalma: Kék sapka 2 db",
        "Szia, Mária, A csomagodat most adták fel. Kövesd nyomon a következő lapon: Szállítás részletei . Várható kiszállítás ide: H 18 jan. "
        "hozzád Szállítói és küldeményazonosító DPD 10000000000001 Vásárlásod Kék sapka 2 db (10000000009) 1 egység"),
    "allegro_today": ("ertesitesek@allegro.hu", "A futár ma érkezik. A következő termékeket tartalmazó csomagot szállítja ki: Kék sapka 2 db",
        "Szia Mária, A futár ma kézbesíti a csomagod. Várható kiszállítás Ma nálad Szállító és küldemény azonosítója DPD 10000000000001 "
        "SZÁLLÍTÁS NYOMON KÖVETÉSE Vásárlásod Kék sapka 2 db (10000000009) 1 egység"),
    "allegro_late": ("ertesitesek@allegro.hu", "Késedelmes küldemény, tartalma: Kék sapka 2 db",
        "Szia, Mária, A küldeményed csak szerda, 20 jan.. után érkezik meg az átvételi pontra. Várható kiszállítás szerda, 20 jan.. az átvételi "
        "pontra Átvételi pont FoxPost Box Minta utca 1. 1111 Budapest Szállító és küldemény azonosítója Allegro Wysyłka z Polski do Węgier - "
        "Automaty Paczkowe Packeta, Poczta Polska Z1002000300 Vásárlásod Kék sapka 2 db (10000000009) 1 egység"),
    "allegro_dhl": ("ertesitesek@allegro.com", "Csomagod már úton van a következő termékkel: Kék sapka!",
        "Szia Mária, Éppen most adták fel a csomagod. Várható kézbesítés Sze 20 jan. az átvételi ponton Szállítói és küldeményazonosító "
        "DHL JJD000000000000000000000001 Vásárlásod Kék sapka (10000000009) 1 egység"),
    "allegro_mpl": ("ertesitesek@allegro.hu", "A futár ma érkezik. A következő termékeket tartalmazó csomagot szállítja ki: Kék sapka",
        "Várható kiszállítás Ma nálad Szállító és küldemény azonosítója MPL PN11K00000001 Vásárlásod Kék sapka (10000000009) 1 egység"),
    "allegro_bought": ("ertesitesek@allegro.com", "Megvásároltad és kifizetted:  Kék sapka", "Kék sapka (10000000009) 1 egység DPD 1 390,00 Ft"),
    "allegro_seller": ("abc123@allegromail.com", "Az Ön rendelése",
        "A rendelésed kézbesítve lett. Csomag száma: 10000000000001, csomagkövetés: https://www.dpdgroup.com/"),
    "allegro_news": ("info@ertesitesek.allegro.hu", "A futár ma érkezik?", "Küldemény azonosítója DPD 10000000000001"),
    "allegro_dpd_new": ("ertesitesek@allegromail.com", "Értesítés 10000000000001 nemzetközi küldemény feladásáról",
        "Tisztelt Címzett! Értesítjük, hogy az Ön részére kézbesítendő nemzetközi csomago(ka)t a következő adatokkal tartjuk nyilván. "
        "Utánvét: 0.0 Ft DPD Hungary Kft. dpd@dpd.hu"),
    "allegro_dpd_sent": ("ertesitesek@allegromail.com", "Your shipment has been sent - 10000000000001",
        "Dear Recipient, Through DPD, Polska was posted today, ie: 14.01.2027 17:40 to you shipment with the number 10000000000001 from "
        "Minta Sklep . Sender: Minta Sklep Recipient: Minta utca 1 1111, Budapest, HU www.dpd.com.pl"),
    "allegro_dpd_today": ("ertesitesek@allegromail.com", "Értesítés 10000000000001 Minta Sklep küldemény mai kézbesítéséről",
        "Értesítjük, hogy a(z) Minta Sklep partnerünk által az Ön részére feladott csomago(ka)t futárunk a mai napon kézbesítésre átvette. "
        "A csomago(ka)t futárunk a mai napon várhatóan 09:58 – 10:58 között szállítja ki. Utánvét: 0.0 Ft https://www.dpd.com/hu/hu/adatvedelem"),
    "allegro_mpl_arrived": ("ertesitesek@allegromail.com", "Küldeménye megérkezett az országba",
        "Értesítjük, hogy nemzetközi csomagja megérkezett Magyarországra. Feladó: Minta Sklep Küldeményazonosító: JJD000000000000000000000001 "
        "Beérkezés dátuma: 2027.01.13. E-mail: europestandard@posta.hu"),
    "allegro_mpl_ready": ("ertesitesek@allegromail.com", "Csomagja érkezett",
        "Csomagod érkezett Értesítünk, hogy csomagod 2027.01.15. 11:35 -tól 2027.01.17. 11:35 -ig vehető át MPL Csomagautomatából. Ha a kép nem "
        "jelenne meg, írd be a következő nyitókódot: 123456 Átvétel helye: 100 sz. automata - Minta tér Átvétel címe: 1111 Budapest, Minta tér 2 "
        "A térkép megnyitásához kattints ide Feladó: Minta Sklep Küldeményazonosító: JJD000000000000000000000001 A Magyar Posta Zrt. "
        "futárszolgálatként jár el"),
    "allegro_mpl_done": ("ertesitesek@allegromail.com", "Igazolás árufizetési/utánvételi összeg átvételéről és a küldemény sikeres kézbesítéséről",
        "IGAZOLÁS Árufizetés összege: 0 Ft Küldemény azonosítója: JJD000000000000000000000001 Magyar Posta Zrt."),
    "allegro_fox_new": ("ertesitesek@allegromail.com", "Előértesítés",
        "A csomagot még nem adták át a FOXPOST részére. A csomag adatai: Feladó: Allegro.pl Csomagszám: CLFOX100000000000001 "
        "Célautomata: FOXPOST A-BOX Minta utca foxpost.hu/altalanos-szerzodesi-feltetelek"),
    "allegro_packeta": ("ertesitesek@allegromail.com", "A szállítmányt elfogadták a szállításra",
        "Webáruház Allegro.pl átadta nekünk az Ön alábbi megrendelését Z 100 2000 300, melyet szerződéses szállítópartnerünk fog kézbesíteni. "
        "tracking.packeta.com"),
    "allegro_fox_ready": ("ertesitesek@allegromail.com", "Csomagod megérkezett",
        "Ezúton értesítünk, hogy Allegro.pl által feladott csomagod megérkezett, amely átvehető az alábbiak szerint: Csomagautomata megnevezése: "
        "FOXPOST A-BOX Minta utca Csomagautomata pontos címe: 1111 Budapest, Minta utca 1. Megközelítés: x Nyitókód: 111222333 "
        "Csomagod Packeta azonosítószáma: Z1002000300 Csomagod FOXPOST azonosítószáma: CLFOX100000000000001 "
        "Csomagátvétel határideje: 2027-01-18 11:19 foxpost.hu/altalanos-szerzodesi-feltetelek"),
    "stranger": ("valaki@example.com", "Csomagod megérkezett", "Nyitókód: 111222333"),
    "fake": ("noreply@gls-hungary.com.example.com", "GLS 1234567890 mai kézbesítése", "Csomagszám: 1234567890"),
}
