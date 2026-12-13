#!/usr/bin/env python3
"""
Helferprozess fuer die Category-Vorbelegung in doc_to_markdown.py.

Laedt das lokale Laya-Modell (convaiinnovations/laya, multilingual, 322M) EINMAL
und antwortet dann auf jede Anfrage in ~0,2-2,5 s — der Elternprozess spart sich
die 25-35 s Ladezeit pro Datei, indem er diesen Prozess am Leben haelt.

Protokoll: eine JSON-Anfrage pro Zeile auf stdin, eine JSON-Antwort pro Zeile auf
stdout. Zuerst eine Bereit-Meldung, sobald das Modell geladen ist:

    {"ready": true}                       bzw.  {"ready": false, "error": "..."}
    {"text": "…"}          ->  {"category": "rechnung", "confidence": 0.83}
                               {"category": null, "error": "…"}  im Fehlerfall

Laufen tut das im Laya-venv (python3.13 + torch/MPS), nicht im System-Python des
Converters. Die Kategorie ist ein VORSCHLAG: 0,89 Trefferquote auf echten
Konvertaten gemessen (Mistral Vibe, 2026-09-27), die Konfidenz ist unkalibriert
und darf nicht als Schwelle benutzt werden. Laya kennt keine PII-Erkennung —
dafuer war es in Tests nicht besser als ein Münzwurf.
"""
import json
import sys

# Layas Eingabe ist auf 8192 Token gedeckelt und kappt laengere Texte NICHT
# selbst (transformers warnt dann vor Indexing-Fehlern). ~4-5 Zeichen/Token
# bei deutschem Text: 30000 Zeichen bleiben sicher darunter. Fuer die Kategorie
# traegt der Anfang (Briefkopf, Titel, Absender) das Signal.
MAX_CHARS = 30000

KATEGORIEN = {
    "rechnung": "Rechnung, Gutschrift oder Zahlungsaufforderung mit Betraegen und Faelligkeit",
    "vertrag": "Vertrag, Vereinbarung oder AGB mit Parteien, Laufzeit und Kuendigung",
    "zeugnis": "Zeugnis, Zertifikat, Urkunde oder Zulassung, die eine Qualifikation bescheinigt",
    "behoerde": "Schreiben einer Behoerde, eines Amtes oder Gerichts, oft mit Aktenzeichen und Frist",
    "korrespondenz": "E-Mail, Brief oder Gespraechsnotiz zwischen Personen",
    "doku": "technische Dokumentation, Anleitung, Konzept oder Bericht ohne Rechtsfolge",
}

FRAGEN = {
    "category": {
        "type": "choice",
        "instructions": "Welche Art von Dokument ist dieser Text? Waehle genau eine Kategorie.",
        "criteria": KATEGORIEN,
    },
}


def main():
    try:
        import laya
        device = "mps"
        try:
            import torch
            if not torch.backends.mps.is_available():
                device = "cpu"
        except Exception:
            device = "cpu"
        agent = laya.load("convaiinnovations/laya", subfolder="multilingual",
                          device=device)
    except Exception as e:  # Modell nicht da, Netz weg, Speicher voll:
        print(json.dumps({"ready": False, "error": str(e)[:300]}), flush=True)
        return

    print(json.dumps({"ready": True}), flush=True)

    for line in sys.stdin:
        try:
            text = json.loads(line).get("text", "")[:MAX_CHARS]
            out = agent.system_one(text, FRAGEN)
            ans = out.get("answers", {}).get("category", {})
            cat = ans.get("choice") if ans.get("type") == "choice" else None
            print(json.dumps({"category": cat, "confidence": ans.get("confidence")}),
                  flush=True)
        except Exception as e:
            print(json.dumps({"category": None, "error": str(e)[:300]}), flush=True)


if __name__ == "__main__":
    main()
