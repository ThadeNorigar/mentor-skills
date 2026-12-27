Betreff: Ihr Angebot {{ angebot.nummer }} vom {{ angebot.datum }}

{{ anrede }},

vor einigen Wochen habe ich Ihnen mein Angebot für {{ leistungsart }} geschickt. Passt es so, oder
soll ich etwas daran ändern? Ich richte mich gern nach Ihrem Zeitplan.
{% if follow_up_nr == 2 %}
Danach frage ich nicht noch einmal nach. Wenn Sie das Thema später aufgreifen möchten, melden
Sie sich bitte gerne bei mir.
{% endif %}
Viele Grüße
{{ firma.inhaber }}
{{ firma.name }}
