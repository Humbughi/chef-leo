# Prilliante Rezepte – Pflege und Veröffentlichung

Die Website liest die Rezeptdaten aus `recipes.json`; die HTML-Datei muss für neue Rezepte nicht geändert werden. Kategorien, Sammlungen, Erprobungsstatus, Suchfunktion und die Optionen für Sortierung nach Kategorien, Erprobung oder A–Z werden aus den Daten aufgebaut.

## Ein neues Rezept

1. Im Rezeptarchiv (Recipe Keeper oder Notion) einen vollständigen Rezeptblock vorbereiten. Nur ausdrücklich zur Veröffentlichung freigegebene Rezepte übernehmen. Keine privaten Notion-Seiten, personenbezogenen Details oder Entwürfe exportieren.
2. Ein passendes, berechtigt verwendbares Bild bereithalten. KI-generierte Illustrationen müssen als Symbolfoto gekennzeichnet sein.
3. Das Rezept im üblichen Format als Markdown-Textdatei speichern und im Arbeitsverzeichnis des Repositorys ausführen:

```bash
python rezepte/import_recipe.py mein-rezept.md --image mein-rezept.jpg --group "Hauptgerichte" --collection "Meine Rezepte"
```

Für bereits erprobte oder geplante Rezepte kann `--erprobung "Ausprobiert"` bzw. `--erprobung "Noch ausprobieren"` angegeben werden; unbekannte bleiben `Noch zuordnen`. Ein Feld `Erprobung:` im Rezeptblock wird ebenfalls übernommen. Für ein KI-Symbolfoto zusätzlich `--symbolfoto` angeben. `--source-url` bzw. `--notion-url` sind optional. Notion-Links dürfen nur auf vorab freigegebene öffentliche Rezeptseiten verweisen.

4. Mit `python rezepte/import_recipe.py --check` den gesamten Bestand prüfen, Bilder und Suchergebnisse testen, dann Änderungen veröffentlichen. Das Skript überschreibt keine bestehenden Rezepte, ändert keine privaten Notion-Daten und veröffentlicht nicht automatisch.

**Bequemer Weg:** Deep Thought den fertigen Recipe-Keeper-Block oder die konkrete Notion-Rezeptseite nennen und ausdrücklich "auf Prilliant.at veröffentlichen" sagen. Bild, Zuordnung, Eintrag und Prüfung können dann über den bestehenden Workflow erledigt werden.

## Datenfelder

Pflicht: `id` (eindeutig, stabil), `title`, `group`, `collections`, `course`, `categories`, `yield_`, `ingredients` (Liste), `directions` (Liste), `notes`, `image` (relativ unter images/), `review_note` (leer oder konkreter Prüfhinweis). Optional: `trial_status` (Ausprobiert, Noch ausprobieren, Noch zuordnen; fehlend bedeutet Noch zuordnen), `description`, `prep_time`, `salt_time`, `fermentation_time`, `cook_time`, `image_kind` (= ki-symbolfoto), `source_url`, `notion_url`.

Bestehende Rezept-IDs und Quelltexte nicht unnötig ändern. Varianten bleiben eigenständig. Ein bestehender Prüfhinweis bleibt sichtbar, bis die fehlenden Angaben fachlich geklärt wurden; keine Zutaten oder Mengen erfinden.

Die Webansicht enthält einen eigenen veröffentlichten Datenstand. Notion-Inhalte werden nicht im Browser abgefragt und synchronisieren sich nicht automatisch; Änderungen können gezielt erneut übernommen werden. Keine API-Schlüssel im Repository ablegen.

## Erprobungsstatus und Änderungen

Die private Notion-Datenbank ist das Bearbeitungsarchiv. Ihre Eigenschaft **Erprobung** ist unabhängig von Rezeptgruppe, Sammlung und Freigabe. Ein leerer Wert entspricht „Noch zuordnen“; nicht als ungetestet interpretieren. Beim Nachkochen oder Ändern den vorhandenen Eintrag anhand seiner stabilen `id` ändern, nicht erneut importieren. Auf Wunsch ausschließlich die freigegebene Änderung nach `recipes.json` übernehmen; private Notion-Seiten bleiben privat. Die Website unterstützt `?sortierung=trial` und `?erprobung=Ausprobiert` sowie die Kombination mit Suche, Sammlung und Kategorie.
