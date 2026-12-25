Betreff: Ihr Angebot {{ angebot.nummer }} vom {{ angebot.datum }}

{{ anrede }},

vor einigen Wochen habe ich Ihnen mein Angebot für {{ leistungsart }} geschickt. Passt es so, oder
soll ich etwas daran ändern? Ich richte mich gern nach Ihrem Zeitplan.
{% if follow_up_nr == 2 %}
Ich frage danach nicht mehr von selbst nach. Wenn das Thema später wieder aktuell wird, melden Sie
sich einfach.
{% endif %}
Viele Grüße
{{ firma.inhaber }}
{{ firma.name }}
