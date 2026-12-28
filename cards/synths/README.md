# Synth-Karten

`au/` enthält je installiertem Audio-Unit-Instrument eine Karte `kb-synthcard/1` mit den
Parametern, die das Plug-in selbst an den Host meldet (`scripts/au_parameters.py cards cards/synths/au`,
ohne Logic, ohne Noten). Das ist **kein** Nachweis, dass Logic sie lesen oder setzen kann:
`evidence.read_in_logic` und `write_in_logic` stehen auf `not_tested`, bis ein Test sie belegt.

`named_parameter_count` zählt Parameter mit aussagekräftigem Namen. Omnisphere, Trilian, Keyscape,
Stylus RMX, BFD Player, Superior Drummer und Kontakt melden fast nur Platzhalter; ihre Zuordnung
entsteht erst im Plug-in (Host Automation) und ist je Patch zu prüfen.
