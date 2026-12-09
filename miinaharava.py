"""Miinaharava lopputyö"""

import json
import random
import time
from datetime import datetime
from pathlib import Path

import haravasto


# 1. Tässä on vakiot, koodin juuri eli tila mihin tallentuu käynnissä olevan pelin tiedot (pelitila) ja syötteen kysymis funktio

RUUDUN_KOKO = 40
YLAPALKIN_KORKEUS = 70
MIN_IKKUNAN_LEVEYS = 400
TAUSTAVARI = (240, 240, 240, 255)
TILASTOTIEDOSTO = Path(__file__).parent / "tilastot.json"
SPRITEKANSIO = "spritet"

tila = {}


def lue_kokonaisluku(kehote, minimi, maksimi=None):
    """Kysyy kokonaisluvun ja kysyy uudestaan jos syöte on virheellinen."""
    while True:
        try:
            arvo = int(input(kehote))
        except ValueError:
            print("Anna kokonaisluku.")
            continue

        if arvo < minimi:
            print(f"Arvon täytyy olla vähintään {minimi}.")
        elif maksimi is not None and arvo > maksimi:
            print(f"Arvo saa olla enintään {maksimi}.")
        else:
            return arvo

# 2. Tässä logiikka eli mitä tapahtuu pelissä. Kentän luonti, miinoitus, pelaajan siirrot, voitto, häviö. Kenttä on pelaajan kenttä ja piilokentässä on sitten oikeat setit sisällä

def luo_kentta(leveys, korkeus, arvo):
    """Luo kentän, jonka jokaisessa ruudussa on annettu arvo."""
    kentta = []

    for _ in range(korkeus):
        rivi = []
        for _ in range(leveys):
            rivi.append(arvo)
        kentta.append(rivi)

    return kentta


def laske_naapurit(leveys, korkeus, x, y):
    """Palauttaa ruudun ympärillä olevien ruutujen koordinaatit."""
    naapurit = []

    for ny in range(y - 1, y + 2):
        for nx in range(x - 1, x + 2):
            if 0 <= nx < leveys and 0 <= ny < korkeus:
                if nx != x or ny != y:
                    naapurit.append((nx, ny))

    return naapurit


def miinoita(kentta, vapaat_ruudut, miinojen_lkm):
    """Asettaa kentälle miinoja satunnaisiin vapaisiin ruutuihin."""
    for _ in range(miinojen_lkm):
        x, y = random.choice(vapaat_ruudut)
        vapaat_ruudut.remove((x, y))
        kentta[y][x] = "x"


def laske_numerot(kentta):
    """Laskee jokaiseen miinattomaan ruutuun viereisten miinojen määrän."""
    korkeus = len(kentta)
    leveys = len(kentta[0])

    for y in range(korkeus):
        for x in range(leveys):
            if kentta[y][x] != "x":
                miinat = 0
                for nx, ny in laske_naapurit(leveys, korkeus, x, y):
                    if kentta[ny][nx] == "x":
                        miinat += 1
                kentta[y][x] = str(miinat)


def laske_turvallinen_alue(pelitila, x, y):
    """
    Palauttaa ruudut, joihin ei laiteta miinaa: klikattu ruutu ja sen
    naapurit. Jos miinoille ei jää tarpeeksi tilaa, turvallinen on vain
    klikattu ruutu.
    """
    leveys = pelitila["leveys"]
    korkeus = pelitila["korkeus"]

    alue = [(x, y)]
    for naapuri in laske_naapurit(leveys, korkeus, x, y):
        alue.append(naapuri)

    if leveys * korkeus - len(alue) < pelitila["miinojen_maara"]:
        alue = [(x, y)]

    return alue


def miinoita_ensimmaisen_klikkauksen_jalkeen(pelitila, klikattu_x, klikattu_y):
    """Miinoittaa kentän vasta ensimmäisen klikkauksen jälkeen."""
    turvalliset = laske_turvallinen_alue(pelitila, klikattu_x, klikattu_y)

    vapaat_ruudut = []
    for y in range(pelitila["korkeus"]):
        for x in range(pelitila["leveys"]):
            if (x, y) not in turvalliset:
                vapaat_ruudut.append((x, y))

    miinoita(pelitila["piilokentta"], vapaat_ruudut, pelitila["miinojen_maara"])
    laske_numerot(pelitila["piilokentta"])
    pelitila["miinoitettu"] = True


def luo_pelitila(leveys, korkeus, miinojen_maara):
    """Luo uuden pelin tiedot sanakirjaan."""
    return {
        "kentta": luo_kentta(leveys, korkeus, " "),
        "piilokentta": luo_kentta(leveys, korkeus, "0"),
        "leveys": leveys,
        "korkeus": korkeus,
        "miinojen_maara": miinojen_maara,
        "miinoitettu": False,
        "vuorot": 0,
        "aloitusaika": time.time(),
        "paattynyt": False,
        "tulos": None,
    }


def vaihda_lippu(pelitila, x, y):
    """Asettaa tai poistaa lipun avaamattomasta ruudusta."""
    if pelitila["paattynyt"]:
        return

    kentta = pelitila["kentta"]
    if kentta[y][x] == " ":
        kentta[y][x] = "f"
    elif kentta[y][x] == "f":
        kentta[y][x] = " "


def tulvataytto(kentta, piilokentta, x, y):
    """
    Avaa ruudun ja jos se on tyhjä (0), avaa myös sen naapurit.
    Numeroruuduista ei jatketa eteenpäin. Lippuja ei avata.
    """
    leveys = len(kentta[0])
    korkeus = len(kentta)
    jono = [(x, y)]

    while len(jono) > 0:
        x, y = jono.pop()
        kentta[y][x] = piilokentta[y][x]

        if piilokentta[y][x] == "0":
            for nx, ny in laske_naapurit(leveys, korkeus, x, y):
                if kentta[ny][nx] == " ":
                    jono.append((nx, ny))


def paljasta_miinat(pelitila):
    """Näyttää häviön jälkeen kaikki liputtamattomat miinat."""
    for y in range(pelitila["korkeus"]):
        for x in range(pelitila["leveys"]):
            if pelitila["piilokentta"][y][x] == "x":
                if pelitila["kentta"][y][x] != "f":
                    pelitila["kentta"][y][x] = "x"


def avaa_ruutu(pelitila, x, y):
    """Pelaajan siirto: avaa ruudun ja tarkistaa häviön tai voiton."""
    if x < 0 or x >= pelitila["leveys"] or y < 0 or y >= pelitila["korkeus"]:
        return

    if pelitila["paattynyt"] or pelitila["kentta"][y][x] != " ":
        return

    if not pelitila["miinoitettu"]:
        miinoita_ensimmaisen_klikkauksen_jalkeen(pelitila, x, y)

    pelitila["vuorot"] += 1

    if pelitila["piilokentta"][y][x] == "x":
        paljasta_miinat(pelitila)
        pelitila["kentta"][y][x] = "x"
        paata_peli(pelitila, "häviö")
        return

    tulvataytto(pelitila["kentta"], pelitila["piilokentta"], x, y)
    tarkista_voitto(pelitila)


def tarkista_voitto(pelitila):
    """Voitto tulee, kun vain miinaruudut ovat avaamatta."""
    avaamattomia = 0

    for rivi in pelitila["kentta"]:
        for ruutu in rivi:
            if ruutu in (" ", "f"):
                avaamattomia += 1

    if avaamattomia == pelitila["miinojen_maara"]:
        paata_peli(pelitila, "voitto")


def paata_peli(pelitila, tulos):
    """Merkitsee pelin päättyneeksi ja tallentaa tilaston."""
    if pelitila["paattynyt"]:
        return

    pelitila["paattynyt"] = True
    pelitila["tulos"] = tulos
    tallenna_tilasto(pelitila)

# 3. Tilastot on tässä ja eka tilastojen lukufunktio, sitten tallentamis ja lopuks näyttämis

def lue_tilastot():
    """Lukee tilastot tiedostosta. Jos tiedostoa ei ole, palauttaa tyhjän listan."""
    try:
        with open(TILASTOTIEDOSTO, "r", encoding="utf-8") as tiedosto:
            return json.load(tiedosto)
    except (OSError, json.JSONDecodeError):
        return []


def tallenna_tilasto(pelitila):
    """Tallentaa pelin tiedot JSON-tiedostoon."""
    kesto = (time.time() - pelitila["aloitusaika"]) / 60

    tilastot = lue_tilastot()
    tilastot.append({
        "ajankohta": datetime.now().isoformat(timespec="seconds"),
        "kesto_minuutteina": round(kesto, 2),
        "vuorot": pelitila["vuorot"],
        "tulos": pelitila["tulos"],
        "leveys": pelitila["leveys"],
        "korkeus": pelitila["korkeus"],
        "miinojen_maara": pelitila["miinojen_maara"],
    })

    try:
        with open(TILASTOTIEDOSTO, "w", encoding="utf-8") as tiedosto:
            json.dump(tilastot, tiedosto, ensure_ascii=False, indent=4)
    except OSError:
        print("Tilastojen tallennus epäonnistui.")


def nayta_tilastot():
    """Tulostaa tilastot siististi."""
    tilastot = lue_tilastot()

    if len(tilastot) == 0:
        print("\nTilastoja ei ole vielä tallennettu.\n")
        return

    print("\nPELITILASTOT")
    print("-" * 75)

    numero = 1
    for tilasto in tilastot:
        print(
            f"{numero}. {tilasto['ajankohta']} | "
            f"{tilasto['tulos']} | "
            f"{tilasto['leveys']} x {tilasto['korkeus']} | "
            f"miinoja {tilasto['miinojen_maara']} | "
            f"{tilasto['kesto_minuutteina']:.2f} min | "
            f"{tilasto['vuorot']} vuoroa"
        )
        numero += 1

    print("-" * 75)
    print()

# 4. Graafinen UI, sisältää ikkunan miinoituksen, piirtämisen ja mousebutton handlerin

def laske_ikkunan_koko(pelitila):
    """Palauttaa ikkunan leveyden ja korkeuden pikseleinä."""
    leveys = pelitila["leveys"] * RUUDUN_KOKO
    if leveys < MIN_IKKUNAN_LEVEYS:
        leveys = MIN_IKKUNAN_LEVEYS

    korkeus = pelitila["korkeus"] * RUUDUN_KOKO + YLAPALKIN_KORKEUS
    return leveys, korkeus


def laske_kentan_siirto(pelitila):
    """Laskee, kuinka paljon kenttää siirretään oikealle, jotta se on keskellä."""
    ikkunan_leveys, _ = laske_ikkunan_koko(pelitila)
    return (ikkunan_leveys - pelitila["leveys"] * RUUDUN_KOKO) // 2


def piirra_tiedot(pelitila):
    """Piirtää kentän yläpuolelle tiedot ja pelin lopputuloksen."""
    ylareuna = pelitila["korkeus"] * RUUDUN_KOKO

    liput = 0
    for rivi in pelitila["kentta"]:
        for ruutu in rivi:
            if ruutu == "f":
                liput += 1

    teksti = (
        f"Miinoja: {pelitila['miinojen_maara']}    "
        f"Liput: {liput}    "
        f"Vuoroja: {pelitila['vuorot']}"
    )
    haravasto.piirra_tekstia(teksti, 10, ylareuna + 25, fontti="Arial", koko=14)

    if pelitila["paattynyt"]:
        viesti = f"{pelitila['tulos'].upper()}! Klikkaa palataksesi valikkoon."
        haravasto.piirra_tekstia(
            viesti, 10, ylareuna + 5,
            vari=(180, 30, 30, 255), fontti="Arial", koko=14
        )


def piirra_kentta():
    """Piirtää kentän ruudut ja tiedot ikkunaan."""
    haravasto.tyhjaa_ikkuna()
    haravasto.piirra_tausta()

    siirto = laske_kentan_siirto(tila)
    for y, rivi in enumerate(tila["kentta"]):
        for x, ruutu in enumerate(rivi):
            haravasto.lisaa_piirrettava_ruutu(
                ruutu, siirto + x * RUUDUN_KOKO, y * RUUDUN_KOKO
            )

    piirra_tiedot(tila)
    haravasto.piirra_ruudut()


def hiiri_kasittelija(x, y, nappi, _muokkausnapit):
    """
    Käsittelee hiiren klikkaukset: vasen nappi avaa ruudun, oikea nappi
    asettaa tai poistaa lipun. Pelin päätyttyä klikkaus palauttaa valikkoon.
    """
    if tila["paattynyt"]:
        haravasto.lopeta()
        return

    x -= laske_kentan_siirto(tila)

    if y < 0 or y >= tila["korkeus"] * RUUDUN_KOKO:
        return
    if x < 0 or x >= tila["leveys"] * RUUDUN_KOKO:
        return

    ruutu_x = int(x // RUUDUN_KOKO)
    ruutu_y = int(y // RUUDUN_KOKO)

    if nappi == haravasto.HIIRI_VASEN:
        avaa_ruutu(tila, ruutu_x, ruutu_y)
    elif nappi == haravasto.HIIRI_OIKEA:
        vaihda_lippu(tila, ruutu_x, ruutu_y)

# 5. Pelin käynnistys ja valikko eipä kummempia

def aloita_peli(leveys, korkeus, miinojen_maara):
    """Alustaa pelin ja avaa peli-ikkunan."""
    tila.clear()
    tila.update(luo_pelitila(leveys, korkeus, miinojen_maara))

    ikkunan_leveys, ikkunan_korkeus = laske_ikkunan_koko(tila)
    haravasto.luo_ikkuna(ikkunan_leveys, ikkunan_korkeus, taustavari=TAUSTAVARI)
    haravasto.aseta_piirto_kasittelija(piirra_kentta)
    haravasto.aseta_hiiri_kasittelija(hiiri_kasittelija)
    haravasto.aloita()


def kysy_uuden_pelin_tiedot():
    """Kysyy kentän koon ja miinojen määrän."""
    print("\nUUSI PELI")
    leveys = lue_kokonaisluku("Kentän leveys (vähintään 2): ", 2)
    korkeus = lue_kokonaisluku("Kentän korkeus (vähintään 2): ", 2)

    suurin_miinamaara = leveys * korkeus - 1
    miinojen_maara = lue_kokonaisluku(
        f"Miinojen määrä (1–{suurin_miinamaara}): ", 1, suurin_miinamaara
    )

    return leveys, korkeus, miinojen_maara


def valikko():
    """Tekstipohjainen alkuvalikko."""
    while True:
        print("MIINAHARAVA")
        print("U - Uusi peli")
        print("T - Tilastot")
        print("L - Lopeta")

        valinta = input("Valintasi: ").strip().lower()

        if valinta == "u":
            leveys, korkeus, miinojen_maara = kysy_uuden_pelin_tiedot()
            aloita_peli(leveys, korkeus, miinojen_maara)
        elif valinta == "t":
            nayta_tilastot()
        elif valinta == "l":
            print("Kiitos pelaamisesta!")
            break
        else:
            print("Tuntematon valinta. Yritä uudelleen.\n")


def main():
    """Lataa kuvat ja käynnistää valikon."""
    haravasto.lataa_kuvat(SPRITEKANSIO)
    valikko()


if __name__ == "__main__":
    main()
