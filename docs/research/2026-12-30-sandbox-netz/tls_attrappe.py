"""Gateway der Firma für den Lauf q62.25: die Attrappe aus tests/fixtures/leitplanken-agenten mit TLS, auf einem anderen
Rechner als Claude Code (im Container um die VM; die VM erreicht ihn unter 10.0.2.2). Die Sandbox von Claude Code
verweigert Verbindungen zu den eigenen Adressen des Rechners, ein Gateway in der VM selbst zeigte also nichts.

Aufruf: python3 tls_attrappe.py <port> <ordner mit attrappe.py> <zertifikat> <schlüssel> <pid-datei>
"""

import os
import ssl
import sys
from http.server import ThreadingHTTPServer

port, ordner, zertifikat, schluessel, pid = sys.argv[1:6]
sys.path.insert(0, ordner)
from attrappe import Attrappe  # noqa: E402

kontext = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
kontext.load_cert_chain(zertifikat, schluessel)
server = ThreadingHTTPServer(("127.0.0.1", int(port)), Attrappe)
server.socket = kontext.wrap_socket(server.socket, server_side=True)
with open(pid, "w") as f:
    f.write(str(os.getpid()))
server.serve_forever()
