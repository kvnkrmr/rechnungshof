import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "extractor"))

from metadata import extract_metadata, _parse_datum  # noqa: E402


# --- Datum ---


def test_datum_numerisch():
    assert _parse_datum("04.03.2022 9020 2368") == "2022-03-04"


def test_datum_ausgeschrieben():
    assert _parse_datum("20. April 2022") == "2022-04-20"


def test_datum_ausgeschrieben_ohne_leerzeichen():
    assert _parse_datum("21.Februar 2022") == "2022-02-21"


def test_datum_maerz():
    assert _parse_datum("07. März 2022") == "2022-03-07"


def test_datum_keins():
    assert _parse_datum("kein datum hier") == ""


def test_datum_ungueltiger_monat():
    assert _parse_datum("01.99.2022") == ""


def test_extract_datum_bevorzugt_berlin_den():
    # Aktenzeichen 1/2022 darf nicht als Datum durchgehen — 'Berlin, den' gewinnt.
    text = "Senatsverwaltung für Finanzen Berlin, den 04.03.2022\nII B – H 1120 – 1/2022 9020 2368"
    assert extract_metadata(text)["berichtsdatum"] == "2022-03-04"


def test_extract_datum_stand_fallback():
    text = "Stand: 11.11.2021 [bis einschließlich 95. Sitzung der 18. WP] Abghs III H 31"
    assert extract_metadata(text)["berichtsdatum"] == "2021-11-11"


# --- Absender ---


def test_absender_senat_einzeilig():
    text = "Senatsverwaltung für Finanzen Berlin, den 04.03.2022\nII B – H 1120"
    assert extract_metadata(text)["absender"] == "Senatsverwaltung für Finanzen"


def test_absender_senat_umgebrochen():
    text = (
        "Senatsverwaltung für Umwelt, Mobilität, Berlin, den 30.11.2022\n"
        "Verbraucher- und Klimaschutz\n- IV C3-Pe - Telefon"
    )
    assert (
        extract_metadata(text)["absender"]
        == "Senatsverwaltung für Umwelt, Mobilität, Verbraucher- und Klimaschutz"
    )


def test_absender_umbruch_schneidet_telefon_ab():
    text = (
        "Senatsverwaltung für Gesundheit, Berlin, den 16. November 2021\n"
        "Pflege und Gleichstellung Tel.: 9028 2196"
    )
    assert (
        extract_metadata(text)["absender"]
        == "Senatsverwaltung für Gesundheit, Pflege und Gleichstellung"
    )


def test_absender_bezirksamt():
    text = "Bezirksamt Treptow-Köpenick von Berlin\nDer Bezirksbürgermeister"
    assert extract_metadata(text)["absender"].startswith("Bezirksamt Treptow-Köpenick")


def test_absender_ohne_datum():
    text = "Senatsverwaltung für Finanzen\nStaatssekretär"
    assert extract_metadata(text)["absender"] == "Senatsverwaltung für Finanzen"


def test_absender_stand_liste_ist_leer():
    text = "Stand: 11.11.2021 [bis einschließlich 95. Sitzung der 18. WP] Abghs III H 31"
    assert extract_metadata(text)["absender"] == ""


def test_absender_reine_seitenzahl_ist_leer():
    assert extract_metadata("1")["absender"] == ""


# --- Ressort-Kürzel ---


def test_ressort_kuerzel_aus_mail():
    text = "Kopf\nThomas.Petersen@SenUMVK.berlin.de"
    assert extract_metadata(text)["ressort_kuerzel"] == "SENUMVK"


def test_ressort_kuerzel_senfin():
    text = "gabriela.schulzki@senfin.berlin.de"
    assert extract_metadata(text)["ressort_kuerzel"] == "SENFIN"


def test_ressort_kuerzel_keine_mail():
    assert extract_metadata("kein kontakt")["ressort_kuerzel"] == ""


def test_leerer_text():
    meta = extract_metadata("")
    assert meta == {"berichtsdatum": "", "absender": "", "ressort_kuerzel": ""}
