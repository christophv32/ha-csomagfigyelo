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
    "gls_survey": ("noreply@gls-hungary.com", "GLS elégedettségi kérdőív",
        '<html><body>Kedves Címzett! <a href="https://q.example/?shippingRole=consignee&parcel_id=1234567890">Kitöltöm</a></body></html>'),
    "gls_sent": ("noreply@gls-hungary.com", "GLS csomagátvétel / parcellocker dropoff",
        "Kedves Feladó! Tájékoztatjuk, hogy a 1234567890 számú csomagot futárunk felvette."),
    "eo_processing": ("ertesites@expressone.hu", "Küldemény feldolgozása megkezdődött",
        "Tisztelt Minta Mária! Értesítjük, hogy a(z) Minta Áruház partnerünk az Ön részére kézbesítendő küldeményét "
        "várhatóan 2027-01-16 napon kézbesítjük. 158000000000000000000001"),
    "eo_today": ("ertesites@expressone.hu", "Csomag kézbesítés ma – ETA és módosítás",
        "<style>p{a:b}</style><p>Értesítjük, hogy a(z) Minta Áruház partnerünk által feladott küldemény</p>"
        "<td>158000000000000000000001</td><td>Ref. nr.: 158000000000000000000001</td><td>ETA:</td><td>13:22-15:22</td>"),
    "eo_late": ("ertesites@expressone.hu", "Késik a kézbesítés – új ETA: 5 perc",
        "Értesítjük, hogy a 158000000000000000000001 (Ref. nr.: 158000000000000000000001) küldeményszámon nyilvántartott "
        "küldemény a korábban megadott 13:22-15:22 időintervallumban nem került kézbesítésre. Várható kézbesítési időpont: "
        "20 perc múlva (2027.01.15 dátummal, 15:30 időponthoz képest)"),
    "eo_done": ("ertesites@expressone.hu", "Küldemény kézbesítve",
        "Tisztelt Minta Mária! Minta Áruház által 158000000000000000000001 (Ref. nr.: 1) számon feladott küldemény átadásra került."),
    "fox_way": ("no-reply@foxpost.hu", "Csomagod már a raktárunkban van",
        f"{NAME} Csomagod, amelyet Minta Kft. adott fel számodra, már raktárunkban van, hamarosan kiszállításra kerül ide: "
        "FOXPOST A-BOX Minta utca Amint átvehető csomagod, elküldjük a kódod. azonosítószáma: CLFOX100000000000001"),
    "fox_ready": ("no-reply@foxpost.hu", "Csomagod megérkezett",
        f"{NAME} Ezúton értesítünk, hogy Minta Kft. által feladott csomagod megérkezett. Csomagautomata megnevezése: "
        "FOXPOST A-BOX Minta utca Csomagautomata pontos címe: 1111 Budapest, Minta utca 1. Megközelítés: jobb oldalt "
        "Nyitókód: 111222333 azonosítószáma: CLFOX100000000000001 Csomagátvétel határideje: 2027-01-18 11:19"),
    "fox_done": ("no-reply@foxpost.hu", "A csomagküldés teljesült", "Ezúton igazoljuk, hogy a folyamat lezárult."),
    "fox_sent": ("no-reply@foxpost.hu", "Csomagodat a címzett átvette", "CLFOX100000000000009"),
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
    "alza_order": ("segito@alza.hu", "Már dolgozunk rajta. / 1000000001 sz. megr.", "Megrendelés 1000000001"),
    "gw_today": ("noreply.hungary@gw-world.com", "Gebrüder Weiss küldemény információ",
        "A(z) www.minta.hu partnerünk megbízásából 700000001 sz. küldemény a mai napon kerül kiszállításra."),
    "ups_tomorrow": ("pkginfo@ups.com", "UPS-frissítés: Holnapi kézbesítésre ütemezett csomag",
        "A csomagja holnap érkezik. A következőtől: MINTA GMBH Értesítések kérése 1Z0000000000000001"),
    "temu_early": ("temu@orders.temu.com", "Értesítés: Temu rendelésed kézbesítés alatt (#PO-090-00000000000000001)", "A csomagod"),
    "dhl_generic": ("noreply@dhl.com", "Your shipment is out for delivery", "Tracking Number: AB100000001DE"),
    "stranger": ("valaki@example.com", "Csomagod megérkezett", "Nyitókód: 111222333"),
    "fake": ("noreply@gls-hungary.com.example.com", "GLS 1234567890 mai kézbesítése", "Csomagszám: 1234567890"),
}
