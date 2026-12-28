Betreff: Ihre Anfrage {{ leistungsart }}: ein paar Angaben fehlen noch

{{ anrede }},

vielen Dank für Ihre Anfrage. Damit ich Ihnen ein passendes Angebot schicken kann, brauche ich
noch diese Angaben:

{% for angabe in fehlend %}- {{ angabe }}
{% endfor %}
Sobald ich sie habe, schicke ich Ihnen das Angebot.

Viele Grüße
{{ firma.inhaber }}
{{ firma.name }}
