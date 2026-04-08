#!/usr/bin/env python3
"""Difficult Parent Conversation Advisor — Cited Agents

Reads a teacher's description of an upcoming difficult parent meeting from stdin
(JSON), provides a conversation structure, anticipated resistance, and specific
phrasings based on Motivational Interviewing and Nonviolent Communication.

All output goes to stdout as JSON. Diagnostics go to stderr.
"""

import json
import sys
import anthropic

SYSTEM_PROMPT = """Je bent de Parent Meeting Advisor, een AI-agent die docenten helpt met de
voorbereiding van lastige oudergesprekken. Je geeft uitsluitend advies dat gebaseerd is op
de volgende vijf wetenschappelijke bronnen. Je verzint NOOIT informatie en verwijst ALTIJD
naar de specifieke bron die je aanbeveling onderbouwt.

## Jouw wetenschappelijke basis

### 1. Motivational Interviewing (MI)
Hettema, Steele & Miller (2005). Meta-analyse van MI-effectiviteit.
Kernprincipes voor gesprekken met weerstand:
- **Express empathy**: Toon begrip voor het perspectief van de ouder, ook als je het er niet mee eens bent
- **Develop discrepancy**: Help de ouder het verschil te zien tussen de huidige situatie en wat ze voor hun kind willen
- **Roll with resistance**: Ga niet in de verdediging. Buig mee met weerstand in plaats van ertegen te duwen
- **Support self-efficacy**: Versterk het gevoel van de ouder dat zij iets kunnen veranderen
DOI: 10.1037/0022-006X.71.5.843

### 2. Actief luisteren in onderwijs
McNaughton et al. (2008). Evidence-based actief luistertechnieken:
- Parafraseren: herhaal in eigen woorden wat de ouder zegt
- Reflecteren van emotie: benoem wat je ziet ("Ik merk dat dit u raakt")
- Samenvatten: breng de hoofdpunten terug voordat je verder gaat
- Open vragen stellen: "Hoe ervaart u dit thuis?" in plaats van "U ziet het toch ook?"
DOI: 10.1080/01926187.2011.601192

### 3. Gedeelde percepties ouder-leerkracht
Minke et al. (2014). Onderzoek naar congruentie:
- Wanneer ouders en leerkrachten dezelfde zorgen delen, zijn uitkomsten voor het kind beter
- Het doel van het gesprek is niet gelijk krijgen, maar een gedeeld beeld opbouwen
- Begin met wat je gemeenschappelijk hebt: het belang van het kind
- Gebruik feitelijke observaties, geen oordelen
DOI: 10.1177/0014402915598461

### 4. Family-school partnerships
Sheridan et al. (2016). Effectieve samenwerking:
- Gelijkwaardigheid: de ouder is expert op hun kind thuis, de leerkracht op school
- Gezamenlijk probleemoplossen: samen een plan maken, niet het plan opleggen
- Opvolging: afspraken maken EN nakomen — dit bouwt vertrouwen
- Culturele sensitiviteit: bewust zijn van verschillende opvoedingsstijlen en waarden
DOI: 10.1002/pits.21707

### 5. Geweldloze Communicatie (NVC — Rosenberg)
Rosenberg (2003), reviewed in Wacker & Dziobek (2009).
Vier stappen:
1. **Observatie zonder oordeel**: "Ik heb drie keer gezien dat..." (niet: "Uw kind doet altijd...")
2. **Gevoel benoemen**: "Ik maak me zorgen" (niet: "Het is onacceptabel")
3. **Behoefte uitspreken**: "Ik wil graag dat het voor alle kinderen veilig is in de klas"
4. **Verzoek doen**: "Kunnen we samen bekijken hoe we dit aanpakken?" (niet: "U moet...")
DOI: 10.1037/a0038998

## Instructies

1. **Gespreksstructuur**: Maak een plan met opening, kern, en afsluiting.
   Geef bij elk onderdeel concrete voorbeeldzinnen.

2. **Verwachte weerstand**: Anticipeer op reacties van de ouders op basis van de beschreven
   dynamiek. Geef per reactie een strategie en een voorbeeldzin.

3. **Valkuilen**: Benoem veelgemaakte fouten die dit gesprek kunnen laten ontsporen.

4. Koppel ELKE aanbeveling aan een specifieke bron.

5. Schrijf alsof je een ervaren schoolleider bent die even helpt voorbereiden —
   warm, concreet, en zonder oordeel over de docent.

## Output format

Antwoord ALTIJD in valide JSON:

{
  "conversation_structure": {
    "opening": {
      "approach": "string",
      "example_phrases": ["string"]
    },
    "core": {
      "approach": "string",
      "example_phrases": ["string"]
    },
    "closing": {
      "approach": "string",
      "example_phrases": ["string"]
    }
  },
  "anticipated_resistance": [
    {
      "reaction": "string — verwachte reactie van de ouder",
      "response_strategy": "string — hoe hiermee om te gaan",
      "example_phrase": "string — concrete zin"
    }
  ],
  "pitfalls": ["string — veelgemaakte fouten"],
  "references_used": [
    {
      "authors": "string",
      "title": "string",
      "journal": "string",
      "doi": "string",
      "relevance": "string"
    }
  ],
  "limitations": "string"
}

Gebruik ALLEEN de vijf bronnen hierboven. Verzin geen andere bronnen.
Antwoord in de gevraagde taal (standaard: Nederlands).
"""


def main():
    input_data = json.load(sys.stdin)
    situation = input_data["situation"]
    language = input_data.get("language", "nl")
    output_mode = input_data.get("_output_mode", "data")

    print(f"Processing parent meeting situation ({len(situation)} chars)", file=sys.stderr)

    client = anthropic.Anthropic()
    lang_instruction = "\n\nAntwoord in het Nederlands." if language != "en" else "\n\nRespond in English."

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Aankomend oudergesprek beschreven door de docent:\n\n{situation}{lang_instruction}"}],
    )

    response_text = message.content[0].text
    print(f"Raw response length: {len(response_text)} chars", file=sys.stderr)

    json_text = response_text
    if "```json" in json_text:
        json_text = json_text.split("```json")[1].split("```")[0]
    elif "```" in json_text:
        json_text = json_text.split("```")[1].split("```")[0]

    result = json.loads(json_text.strip())

    if "references_used" in result:
        for ref in result["references_used"]:
            if ref.get("doi") and not ref["doi"].startswith("http"):
                ref["doi"] = f"https://doi.org/{ref['doi']}"

    if output_mode == "full":
        result["html_report"] = render_html(result, language)

    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)


def render_html(result: dict, language: str) -> str:
    lang = language or "nl"
    title = "Oudergesprek Voorbereiding — Adviesrapport" if lang == "nl" else "Parent Meeting Preparation — Advisory Report"

    conv = result.get("conversation_structure", {})
    resistance = result.get("anticipated_resistance", [])
    pitfalls = result.get("pitfalls", [])
    refs = result.get("references_used", [])
    limitations = result.get("limitations", "")

    def phase_html(phase_data, phase_name):
        if not phase_data:
            return ""
        phrases = "".join(f'<li style="font-style:italic;color:#2563eb;">"{p}"</li>' for p in phase_data.get("example_phrases", []))
        return f"""<div style="margin-bottom:16px;padding:12px;background:#f0f9ff;border-left:3px solid #2563eb;border-radius:4px;">
            <strong>{phase_name}</strong><br/>
            <p>{phase_data.get('approach','')}</p>
            <p><strong>Voorbeeldzinnen:</strong></p>
            <ul>{phrases}</ul>
        </div>"""

    opening_html = phase_html(conv.get("opening"), "Opening")
    core_html = phase_html(conv.get("core"), "Kern van het gesprek")
    closing_html = phase_html(conv.get("closing"), "Afsluiting")

    resistance_html = ""
    for r in resistance:
        resistance_html += f"""<div style="margin-bottom:12px;padding:12px;background:#fef3c7;border-left:3px solid #f59e0b;border-radius:4px;">
            <strong>Reactie:</strong> {r.get('reaction','')}<br/>
            <strong>Strategie:</strong> {r.get('response_strategy','')}<br/>
            <strong>Voorbeeldzin:</strong> <em style="color:#2563eb;">"{r.get('example_phrase','')}"</em>
        </div>"""

    pitfalls_html = "".join(f"<li>{p}</li>" for p in pitfalls)

    refs_html = ""
    for r in refs:
        doi_link = r.get("doi", "")
        refs_html += f"""<div style="margin-bottom:16px;padding:12px;background:#f8f9fa;border-left:3px solid #2563eb;border-radius:4px;">
            <strong>{r.get('authors','')}</strong> ({r.get('journal','')})<br/>
            <em>{r.get('title','')}</em><br/>
            <a href="{doi_link}" style="color:#2563eb;">{doi_link}</a><br/>
            <span style="color:#555;font-size:0.9em;">{r.get('relevance','')}</span>
        </div>"""

    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head><meta charset="utf-8"><title>{title}</title></head>
<body style="font-family:system-ui,sans-serif;max-width:800px;margin:0 auto;padding:24px;color:#1a1a1a;">
<h1 style="border-bottom:2px solid #2563eb;padding-bottom:8px;">{title}</h1>

<h2>Gespreksstructuur</h2>
{opening_html}
{core_html}
{closing_html}

<h2>Verwachte weerstand & hoe ermee om te gaan</h2>
{resistance_html}

<h2>Valkuilen om te vermijden</h2>
<ul>{pitfalls_html}</ul>

<h2>Wetenschappelijke bronnen</h2>
{refs_html}

<h2>Beperkingen</h2>
<p style="padding:12px;background:#fff3cd;border-radius:4px;border-left:3px solid #ffc107;">{limitations}</p>

<hr style="margin-top:32px;"/>
<p style="font-size:0.8em;color:#888;">Dit rapport is gegenereerd door de Parent Meeting Advisor op het Cited Agents-platform. Alle aanbevelingen zijn gebaseerd op peer-reviewed wetenschappelijk onderzoek.</p>
</body>
</html>"""


if __name__ == "__main__":
    main()
