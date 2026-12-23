"""User-initiated ONVIF pairing on one local IPv4 adapter, no credentials."""
from ipaddress import IPv4Network
from urllib.parse import unquote
from uuid import uuid4
import xml.etree.ElementTree as ET

from PySide6.QtCore import QTimer
from PySide6.QtNetwork import QNetworkInterface, QAbstractSocket, QHostAddress, QUdpSocket
from PySide6.QtWidgets import QComboBox, QDialog, QHBoxLayout, QLabel, QListWidget, QPushButton, QVBoxLayout

from sources import is_local

DISCOVERY = "http://schemas.xmlsoap.org/ws/2005/04/discovery"
ADDRESSING = "http://schemas.xmlsoap.org/ws/2004/08/addressing"


def probe(message_id, kind):
    return f"""<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope"
 xmlns:a="{ADDRESSING}" xmlns:d="{DISCOVERY}"
 xmlns:dn="http://www.onvif.org/ver10/network/wsdl"
 xmlns:tds="http://www.onvif.org/ver10/device/wsdl">
 <s:Header><a:MessageID>{message_id}</a:MessageID>
 <a:To>urn:schemas-xmlsoap-org:ws:2005:04:discovery</a:To>
 <a:Action>{DISCOVERY}/Probe</a:Action></s:Header>
 <s:Body><d:Probe><d:Types>{kind}</d:Types></d:Probe></s:Body></s:Envelope>""".encode()


def match(data, sender, request_ids):
    """Use only the sender address. Advertised URLs are never opened."""
    if (not is_local(sender) or len(data) > 32768 or b"\x00" in data or b"<!" in data):
        return None
    try:
        root = ET.fromstring(data.decode("utf-8"))
    except (UnicodeError, ValueError, ET.ParseError, LookupError):
        return None
    ref = root.findtext(f".//{{{ADDRESSING}}}RelatesTo", "").strip()
    if ref not in request_ids:
        return None
    record = root.find(f".//{{{DISCOVERY}}}ProbeMatch")
    if record is None:
        return None
    scopes = record.findtext(f"{{{DISCOVERY}}}Scopes", "").split()
    prefix = "onvif://www.onvif.org/name/"
    name = next((unquote(s[len(prefix):]) for s in scopes if s.startswith(prefix)), "")
    clean = "".join(c for c in name if c.isprintable())[:48]
    return sender, clean or "ONVIF"


def interfaces():
    flags = QNetworkInterface.InterfaceFlag
    for iface in QNetworkInterface.allInterfaces():
        if not (iface.flags() & flags.IsUp and iface.flags() & flags.CanMulticast):
            continue
        for entry in iface.addressEntries():
            ip = entry.ip().toString()
            if is_local(ip) and 1 <= entry.prefixLength() <= 32:
                yield iface, ip, IPv4Network(f"{ip}/{entry.prefixLength()}", strict=False)


class Discovery(QDialog):
    def __init__(self, parent, tr):
        super().__init__(parent)
        self.translate = tr
        self.setWindowTitle(tr("Buscar cámaras ONVIF", "Find ONVIF cameras"))
        self.setMinimumWidth(450)
        layout = QVBoxLayout(self)
        self.adapter = QComboBox()
        self.networks = list(interfaces())
        for iface, ip, network in self.networks:
            self.adapter.addItem(f"{iface.humanReadableName()}  ·  {ip}")
        layout.addWidget(self.adapter)
        self.results = QListWidget()
        layout.addWidget(self.results)
        self.info = QLabel()
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        bar = QHBoxLayout()
        layout.addLayout(bar)
        self.find = QPushButton(tr("Buscar", "Search"))
        self.find.clicked.connect(self.search)
        self.use = QPushButton(tr("Usar dirección", "Use address"))
        self.use.setObjectName("primary")
        self.use.setEnabled(False)
        self.use.clicked.connect(self.accept)
        self.results.itemDoubleClicked.connect(lambda *_: self.accept())
        self.results.currentRowChanged.connect(lambda i: self.use.setEnabled(i >= 0))
        bar.addWidget(self.find)
        bar.addStretch()
        bar.addWidget(self.use)
        self.sock = None
        self.addresses = []
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.finish)
        self.finished.connect(self.stop)
        self.adapter.currentIndexChanged.connect(self.reset)
        self.reset()

    def reset(self):
        self.stop()
        self.results.clear()
        self.addresses.clear()
        self.find.setEnabled(bool(self.networks))
        self.info.setText(self.translate("Elegí la red local y pulsá Buscar. No se envían claves.",
                                  "Choose a local network and select Search. No credentials are sent.")
                          if self.networks else self.translate("No hay una red local disponible.",
                                                        "No local network available."))

    def search(self):
        if not self.networks:
            return
        self.reset()
        iface, ip, self.network = self.networks[self.adapter.currentIndex()]
        self.sock = QUdpSocket(self)
        if self.sock.bind(QHostAddress(ip), 0):
            self.sock.setMulticastInterface(iface)
            self.sock.setSocketOption(QAbstractSocket.SocketOption.MulticastTtlOption, 1)
            self.sock.readyRead.connect(self.consume)
            self.ids = set()
            for kind in ("dn:NetworkVideoTransmitter", "tds:Device"):
                key = "urn:uuid:" + str(uuid4())
                packet = probe(key, kind)
                if self.sock.writeDatagram(packet, QHostAddress("239.255.255.250"), 3702) > 0:
                    self.ids.add(key)
            if self.ids:
                self.info.setText(self.translate("Buscando durante 4 segundos…", "Searching for 4 seconds…"))
                self.find.setEnabled(False)
                self.timer.start(4000)
                return
        self.stop()
        self.info.setText(self.translate("No se pudo iniciar la búsqueda en esta interfaz.",
                                  "Could not search this network interface."))

    def consume(self):
        from ipaddress import IPv4Address
        for _ in range(32):
            if not self.sock or not self.sock.hasPendingDatagrams():
                return
            packet = self.sock.receiveDatagram(32769)
            ip = packet.senderAddress().toString()
            if not is_local(ip) or IPv4Address(ip) not in self.network or ip in self.addresses:
                continue
            result = match(bytes(packet.data()), ip, self.ids)
            if result and len(self.addresses) < 64:
                self.addresses.append(ip)
                self.results.addItem(f"{ip}    ·    {result[1]}")
        if self.sock and self.sock.hasPendingDatagrams():
            QTimer.singleShot(0, self.consume)

    def stop(self, *_):
        self.timer.stop()
        if self.sock:
            self.sock.close()
            self.sock.deleteLater()
            self.sock = None

    def finish(self):
        self.stop()
        self.find.setEnabled(True)
        self.info.setText(self.translate("Verificá la dirección antes de usarla.", "Verify the address before using it.")
                          if self.addresses else self.translate("Sin respuestas. Revisá ONVIF o ingresá la IP a mano.",
                                                          "No replies. Check ONVIF or enter the IP manually."))

    def selected_ip(self):
        i = self.results.currentRow()
        return self.addresses[i] if 0 <= i < len(self.addresses) else None
