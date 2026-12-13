# OPTIMIERUNG.md — laufende Verbesserungen, messbare Befunde, offene Punkte

Chronologisch, neueste zuerst. Jeder Eintrag: was getan, was gemessen, was offen.
Eigene Einschätzungen sind mit Modell und Datum gekennzeichnet — entscheiden tut Tristan.

---

## 2026-09-27 — Laya-Category-Vorbelegung + XLSX-Diagnose (Mistral Vibe)

### Laya-Evaluation (Vortag von Opus 5 bestätigt, auf echten Dateien verschärft)

Getestet: `convaiinnovations/laya` 0.3.7, multilingual (mmBERT-base, 322M), lokal auf MPS,
venv `~/.local/share/laya-lab/`. Benchmark `~/.local/share/laya-lab/test_frontmatter.py`
(synthetisch 12 Proben) reproduziert + 19 echte doc2md-Konvertate nachgeprüft.

| Aufgabe | Ergebnis | Urteil |
|---|---|---|
| category (6 Klassen) | synthetisch 9/12 = 0,75; **echte Dateien 17/19 ≈ 0,89**; 0,2–2,5 s/Dokument nach Ladezeit (~25–35 s) | **nutzen** — als überschreibbarer Vorschlag im Frontmatter |
| PII-Erkennung (noul) | synthetisch 6/12 = Münzwurf; echte Dateien: 14/19 falsch-positiv, darunter UI-Screenshots p=1,00 und eine bereits pseudonymisierte Datei p=0,88; Konfidenz unkalibriert (richtig bei conf 0,08, falsch bei conf 0,99) | **nie nutzen** — e2m-Pseudonymisierung bleibt bei Ollama |

Grenzen, die dokumentiert sein müssen:
- Layas Eingabe ist auf 8192 Token gedeckelt und kappt nicht selbst → Helper kappt
  bei 30.000 Zeichen (Anfang genügt fürs Kategoriesignal).
- AVV/DPA wurde als `doku` statt `vertrag` erkannt — der einzige klare Kategoriefehler.

### Gebaut

1. **`doc2md/laya_category.py`** — Helferprozess (JSON-Zeilen-Protokoll auf stdin/stdout),
   lädt das Modell einmal pro Lauf statt einmal pro Datei. Antworten: `{"category": …}`.
2. **`doc_to_markdown.py`** — `laya_category()` nach der Konvertierung;
   Frontmatter bekommt `category: <wert>  # Laya-Vorschlag — bei Bedarf überschreiben`.
   Fehlt das venv (`DOC2MD_LAYA_PY`, Default `~/.local/share/laya-lab/venv/bin/python`),
   bleibt `category` leer wie bisher — nie ein Blocker für die Konvertierung.
   Deploy kopiert den Helper via `install-quick-actions.sh` mit nach `~/.local/bin/`.
3. **Fortschrittsanzeige Namenserkennung** — `🔒 Namenserkennung via <modell>: Chunk i/n`
   pro Ollama-Aufruf. Vorher wirkten lange Läufe wie abgestürzt.
4. **Mapping-EPERM-Fix** — `os.chmod` auf den existierenden 0700-Ordner
   `~/Documents/doc2md-mappings` wirft im Hintergrundkontext der Quick Action
   `Operation not permitted` (TCC verweigert die Metadaten-Änderung; stat/mkdir/hinein-
   schreiben blieben erlaubt — im launchd-Kontext reproduziert). Jetzt: chmod nur bei
   falschen Rechten; schlägt der Ordner trotzdem fehl, fällt das Mapping mit Warnung
   auf den Ordner der .md zurück statt verloren zu gehen.

### XLSX „konvertiert nicht" (Entscheidungsmatrix.xlsx, 2026-09-27 15:51)

Diagnose: Konvertierung war nach 17 s **fertig** (240.721 Zeichen Markdown aus 58 KB XLSX,
4 Sheets). Danach: 64 Namens-Chunks à 20–30 s via qwen3:4b ≈ 20 min ohne Log-Fortschritt;
dann EPERM beim Mapping-Schreiben (siehe oben) → „0/1 successful" trotz gespeicherter .md.
Beides behoben (3. und 4.). Die .md dieses Laufs ist **nicht teilbar**: Mapping verloren
(alter Code), 61 PERSON-Tokens, fast alle von qwen3:4b fälschlich als Name erkannt.

### Offen (nächstes Mal)

- [ ] **Namenserkennung übermaskiert**: qwen3:4b liefert falsche „Namen" (`EUR`, `bis`,
      `Düsseldorf`, Cloud-Plattform-Namen); 27/27 in einer Testrechnung, 68 in der Matrix.
      Der `in text`-Filter fängt nur Halluzinationen, die gar nicht im Text stehen.
      Kandidaten: Einzelwörter nur nach Herr/Frau/Titel als Name akzeptieren; oder ein
      kleineres/besseres NER-taugliches Modell via Ollama. Vorher die
      `Entscheidungsmatrix.xlsx` mit verbessertem Lauf neu konvertieren (Mapping alt ist weg).
- [ ] **Laya in `install.sh`** aufnehmen, wenn der Kategorie-Vorschlag Bestand haben soll
      (venv + Modell ~1–2 GB; sonst haben Neuinstallationen stehend eine leere category).
- [ ] Layout-/Tabellen-Modelle plus Ollama gleichzeitig geladen: qwen3:4b-Generierung
      brach auf 0,4–1,1 Token/s ein (normal 20–40). Ursache vermutet: Speicherdruck bei
      16 GB Unified Memory. Nicht behoben — nur beobachtet.

---

## 2026-09-23 — Laya-Labor aufgebaut (Claude, Opus 5)

- `~/.local/share/laya-lab/` — venv (python3.13, torch/MPS), laya 0.3.7, Modelle gecacht,
  Start 4–6 s (Kaltstart 25–35 s). `test_frontmatter.py` mit 12 synthetischen Proben.
- Parser-Falle dokumentiert: Label liegt unter `["answers"][key]["choice"]`, nicht
  `["answer"]` — falscher Zugriff meldete 0/12 für alles.
