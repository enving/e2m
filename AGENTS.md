# AGENTS.md — instructions for coding agents

This file is for AI coding agents (Claude Code, Codex, Cursor, OpenCode, …)
asked to **install Everything2Markdown for a user**, or to work on its code.
Developer notes and hard-won findings live in the second half of this file
(from "# Everything2Markdown" down) and in [`doc2md/CLAUDE.md`](doc2md/CLAUDE.md)
— read those before changing code.

## Installing for a user

The user is probably not a developer. They want: select a file in Finder,
press a shortcut, get a Markdown file next to it. Everything runs locally.

### 1. Check the machine

- **macOS only** for the full setup (Finder shortcuts, Apple Vision OCR).
  On Linux/Windows stop here and offer the Docker fallback
  (`docker compose up -d`, see README) — no shortcuts, worse German OCR.
- Needs ~6 GB free disk space (venv + models), more with Ollama (+2.5 GB).
- `xcode-select -p` must succeed. If not, ask the user to run
  `xcode-select --install` and confirm the dialog — you cannot click it.

### 2. Clone and run the installer

```bash
git clone https://github.com/enving/e2m.git ~/e2m
cd ~/e2m
./install.sh --with-ollama     # recommended: enables tags + pseudonymization
# ./install.sh                 # minimal: plain conversion only, no Ollama
```

- Clone **outside** `~/Documents`, `~/Desktop`, `~/Downloads` if you can
  (macOS privacy protection). It still works there — runtime files are copied
  to `~/.local/share/doc2md/` — but it avoids confusing permission prompts.
- The installer is **idempotent and non-interactive**. If it fails, fix the
  cause and simply run it again.
- The first run downloads several GB (pip + Docling models). Use a long
  timeout (≥ 20 min) or run it in the background and poll.
- The first server start loads models; the installer waits up to 5 minutes.
- **Corporate proxy:** export `HTTP_PROXY`/`HTTPS_PROXY` before running.
  `ollama pull` ignores proxies — see README → Troubleshooting.

### 3. Verify — do not skip

```bash
curl -s http://localhost:5001/health           # {"status":"ok"}
launchctl print gui/$(id -u)/com.doc2md.docling-serve | grep state   # running
doc2md --help >/dev/null && echo ok            # needs ~/.local/bin in PATH
```

Then convert a real file end to end:

```bash
printf '<meta charset="utf-8"><h1>Test</h1><p>Maßnahmen für Düsseldorf.</p>' > /tmp/e2m.html
textutil -convert docx /tmp/e2m.html -output /tmp/e2m-test.docx
doc2md /tmp/e2m-test.docx && cat /tmp/e2m-test.md    # frontmatter + text, umlauts intact
```

You **cannot** test the keyboard shortcut yourself (macOS blocks synthetic
keystrokes from agents). Ask the user to select a file in Finder and press
`Cmd+Shift+M`, then check `~/Library/Logs/doc2md.log` for a new `argv=` line.

### 4. Tell the user how to use it

| Shortcut | Finder right-click → Quick Actions | Result |
|---|---|---|
| `Cmd+Shift+M` | Convert to Markdown | `.md` next to the file |
| `Cmd+Ctrl+M` | Convert to Markdown with Tags | + topic tags (Ollama) |
| `Cmd+Ctrl+Opt+M` | Convert to Markdown pseudonymisiert | + tags + names, emails, phones, IBAN, addresses, birth dates, ID numbers replaced by tokens |

- A notification appears at start and end. Large PDFs take minutes
  (a few seconds per page); pressing again while it runs is ignored, not duplicated.
- If `~/.local/share/laya-lab/` exists (local 322M model), the frontmatter's
  `category` field is pre-filled as an overridable suggestion
  (`category: rechnung  # Laya-Vorschlag`); without it the field stays empty.
  All shortcuts get this; the first conversion of a batch pays ~30 s model load.
- Pseudonymization keys go to `~/Documents/doc2md-mappings/` — tell the user
  never to share that folder together with the `.md` files, and to skim the
  result before sharing: name detection is LLM-based and can miss a name.

### Known pitfalls (already solved — don't rediscover them)

| Symptom | Cause / fix |
|---|---|
| Shortcut does nothing, right-click works | Re-run `doc2md/install-quick-actions.sh`; it binds the key in both places macOS uses and restarts Finder. Apps opened before install need a restart. |
| "docling-serve läuft nicht" | `./install-docling-agent.sh` (re-run is safe) |
| `Operation not permitted` in docling-serve.log | venv/script inside `~/Documents` — the agent installer moves them; re-run it |
| `Bootstrap failed: 5: Input/output error` | old install script; current one waits for bootout — pull and re-run |
| Pseudonymized run aborts "Namenserkennung via Ollama … fehlgeschlagen" | intended: Ollama down → no file with names in clear. `brew services start ollama` |
| Pseudonymized run seems dead, log silent after "Converting" | table-heavy files bloat to >200k chars of Markdown → 60+ Ollama name chunks at ~20–30 s each ≈ 20+ min. Now logs `🔒 Namenserkennung: Chunk i/n` — patience, don't re-press |
| "0/1 successful" but the `.md` exists, mapping missing | `os.chmod` on the existing 0700 mappings dir throws `Operation not permitted` in the Quick Action's background context (TCC). Fixed 2026-09-27: chmod only when permissions actually differ; on failure the mapping falls back next to the `.md` with a warning. See `OPTIMIERUNG.md` |
| Garbled umlauts in *your* test file | your test file wasn't UTF-8 (e.g. `textutil` without `<meta charset>`), not the converter |

### Uninstall

```bash
./install.sh --uninstall          # removes autostart, Quick Actions, doc2md
rm -rf ~/.local/share/doc2md      # the venv, if the user wants the space back
```

## Working on the code

- Tests, no network: `cd doc2md && python3 test_pseudonymize.py && python3 test_doc_to_markdown.py`
- After editing `doc2md/doc_to_markdown.py`, redeploy with
  `doc2md/install-quick-actions.sh` — Finder runs the copy in `~/.local/bin/`.
- Fix OCR/conversion problems at the source (engine, resolution, model),
  never by regex-patching the Markdown output.


# Everything2Markdown

Lokale Dokumenten-Pipeline für Knowledge-Management/RAG. Drei Aufgaben, in dieser Reihenfolge:

1. **Konvertierung** — PDF/DOCX → Markdown mit Docling (OCR via Apple Vision).
2. **Pseudonymisierung** — personenbezogene Daten im Markdown ersetzen, reversibel
   und integritätsgeprüft (`doc2md/test_pseudonymize.py`, `doc2md/test_anon_integrity.py`).
3. **Frontmatter** — YAML-Kopf am Dokument, damit das Ergebnis ohne Nacharbeit
   in ein Wissenssystem läuft.

Umgebung: MacBook Apple Silicon, **16 GB Unified Memory** (Apple Silicon hat kein
getrenntes VRAM — CPU und GPU teilen sich diese 16 GB; alles, was hier lokal läuft,
muss in dieses Budget passen). Ggf. Firmen-Proxy (siehe `HTTP_PROXY`/`HTTPS_PROXY`
in `start_docling_native.sh`), Ollama läuft nativ auf dem Host.

## Arbeitsweise für Claude

- Aktuelles Modell dieser Sessions: **Fable 5**. Delegiere Recherche-, Such- und Routineaufgaben
  wann immer möglich an **Subagenten mit schwächeren Modellen** (z. B. `model: haiku`),
  statt sie selbst im Hauptkontext zu erledigen.
- **Kein Output-Post-Processing als "Fix"**: OCR-/Konvertierungsfehler werden an der Quelle
  behoben (Engine, Auflösung, Modellwahl), nicht durch Regex-Korrekturen am Markdown.
  Kein Overfitting auf einzelne Test-PDFs.
- Test-Dokument für Qualitätsvergleiche: ein bildbasiertes, gescanntes deutsches PDF
  (300-DPI-Scan, deutsche Umlaute — fast kein Text-Layer), z. B. ein eingescanntes Zertifikat.

## Architektur (Stand 2026-07-11)

**Docling-serve läuft NATIV auf macOS, nicht mehr in Docker.**

Grund: Docker auf dem Mac hat kein GPU-Passthrough (kein Metal im Linux-Container) und
`ocrmac` (Apple Vision Framework — mit Abstand beste OCR für Deutsch) funktioniert nur nativ.
Der Wechsel von Container-Tesseract auf natives ocrmac hat die deutschen OCR-Fehler
(„MaBnahmen", „nat den", „Dusseldorf") vollständig beseitigt.

| Komponente | Wo | Details |
|---|---|---|
| docling-serve 1.32 | nativ, Port 5001 | venv: `~/.local/share/doc2md/docling-native/`, Start: `./start_docling_native.sh`, Autostart: `./install-docling-agent.sh` |
| OCR | ocrmac (Apple Vision) | `de-DE`+`en-US`, recognition=accurate; via Custom-Preset auf `"auto"` gemappt |
| GPU | MPS (Metal) | torch.backends.mps aktiv für Layout-/Tabellen-Modelle |
| Ollama | nativ, Port 11434 | `ibm/granite-docling:258m`, `granite3.3-vision:2b`, `gemma4` |
| Docker-Variante | gestoppt, `compose.yaml` | Fallback; Container-OCR ist für Deutsch deutlich schlechter |

### Start / Stop

```bash
./install-docling-agent.sh         # einmalig: LaunchAgent, startet bei jedem Login
./install-docling-agent.sh --uninstall

./start_docling_native.sh          # manuell; stoppt den Docker-Container (Port-Konflikt)
# Log des Dienstes: ~/Library/Logs/docling-serve.log
```

Ohne den LaunchAgent lebt der Server nur so lange wie das Terminal, in dem er
gestartet wurde — und die doc2md-Shortcuts scheitern dann mit „docling-serve
läuft nicht". `doc_to_markdown.py` fährt den Dienst inzwischen selbst hoch
(`ensure_docling_service()`), aber der Agent ist der eigentliche Fix.

### venv liegt NICHT im Repo

`~/.local/share/doc2md/docling-native/` statt `./docling-native/`. Grund ist
macOS TCC: liegt das Repo unter `~/Documents` (oder `~/Desktop`, `~/Downloads`),
darf ein LaunchAgent dort **nichts ausführen** — `Operation not permitted`, noch
bevor das Start-Skript anläuft. `~/.local/share` ist nicht TCC-geschützt.
`start_docling_native.sh` sucht in dieser Reihenfolge: `$DOC2MD_VENV` >
`./docling-native/` (für lokale Entwicklung) > Service-Ort.

### Wichtige Erkenntnisse (nicht erneut ausprobieren)

- `ocr_preset="auto"` wird von Clients default gesendet → Server-seitiger Override via
  `DOCLING_SERVE_CUSTOM_OCR_PRESETS='{"auto":{...}}'` greift ohne Client-Änderung.
- Server-seitige `DOCLING_SERVE_CUSTOM_PICTURE_DESCRIPTION_PRESETS` mit `api_ollama`-Engine
  werden von docling-jobkit nicht sauber deserialisiert (dict statt Options-Objekt) —
  Ollama-VLMs für Bildbeschreibung nur per Request-`picture_description_custom_config`
  oder als JSON-`options`-Datei mitschicken.
- Verschachtelte JSON-Configs (`vlm_pipeline_custom_config`) **nie als Form-Feld** senden
  (Shell-Escaping zerstört sie) — immer `-F "options=@file.json;type=application/json"`.
- `vlm_pipeline_preset=granite_docling` ist nicht erlaubt; der interne Default heißt im
  Request `default`. Erlaubte Namen: `default`, `smoldocling`, `granite_vision`, `pixtral`, …
- granite-docling (258M) skaliert Bilder intern auf feste Encoder-Auflösung —
  `scale` > 2.0 bringt dort nichts.
- Docling rendert für Tesseract-OCR hartkodiert mit scale=3 (216 DPI).
- Ollama liest keine Proxy-Env-Variablen; `ollama pull` scheitert am Firmenproxy.
  Workaround: GGUF von HuggingFace per `curl -x <proxy>` laden, `ollama create` mit Modelfile.
- HuggingFace-Downloads im Repo unter `/tmp/granite-vision/` (GGUF + mmproj) — bei Bedarf
  wiederverwendbar.

### Dateien

| Datei | Zweck |
|---|---|
| `install.sh` | Komplett-Installation in einem Schritt (idempotent, auch für Coding-Agenten) |
| `AGENTS.md` | Installations- und Prüfanleitung für Coding-Agenten |
| `OPTIMIERUNG.md` | Chronologie der Verbesserungen: Laya-Evaluation, gefixte Fehler, offene Punkte — vor neuen Experimenten lesen |
| `start_docling_native.sh` | Startet nativen docling-serve (ocrmac + MPS) |
| `docling_convert.sh` | CLI-Wrapper für Konvertierungen (`--vlm`, `--force-ocr`, `--async`, `--pages`) |
| `DOCLING_API.md` | Vollständige API-Referenz inkl. nicht-offensichtlicher Parameter |
| `DOCLING_ERKENNTNISSE.md` | Test-Erkenntnisse + Specs/Empfehlungen für zukünftiges zentrales Hosting (Ubuntu/GPU) |
| `compose.yaml` | Docker-Fallback (gestoppt); enthält Tesseract-Setup mit `./tessdata/` |
| `openwebui-docling-params.json` | Docling-Optionen für die OpenWebUI-Integration |
| `install-docling-agent.sh` | LaunchAgent für den Autostart; verschiebt das venv bei Bedarf an den TCC-sicheren Ort |
| `~/.local/share/doc2md/` | Laufzeit: venv + Kopie des Start-Skripts (nicht im Repo) |

### Standard-API-Call

```bash
curl -X POST http://localhost:5001/v1/convert/file \
  -F "files=@dokument.pdf" \
  -F "to_format=md" \
  -F "do_picture_description=true" \
  -F "include_images=true" \
  -F "picture_description_area_threshold=0.005"
# force_ocr=true nur für bildbasierte PDFs; bei nativen Text-PDFs weglassen
# (sonst OCR-Fehler wie "D8.07.2026" statt Text-Layer-korrektem "08.07.2026")
```
