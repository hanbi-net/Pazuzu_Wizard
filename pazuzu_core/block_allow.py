"""Letting through something the firewall just stopped, from the Blocks list.

One row of the log becomes one pass rule: that device on the home network, that kind of traffic (TCP or UDP)
to that port, to any address. It is either permanent, or it closes itself after 30 seconds (a test: allow it,
try again, see whether that was the thing in the way). Nothing here touches a firewall: the write goes through
the write engine like every other change (passkey, read back, undo kept).

What is never offered: traffic that came in from the internet, anything that is not TCP or UDP with a port,
and a device whose address is not a private IPv4 one.

BUILD 426: "Always" follows the device, not its address, and never opens the home networks:
  - "out":  the device (its hardware address, on a list of its own, PZ_dev_<mac>) may use that port, to the internet only
  - "home": your home network may reach that device on that port (your phone to the Hue bridge), stateful, so the device
            still starts nothing toward home
  - "udp":  the device may send any UDP to the internet (a doorbell's live video, a port that changes every session)
The 30-second test stays by address: it is gone before the address could change.
"""
from __future__ import annotations

import ipaddress
import re

TEMP_SECONDS = 30
SEQUENCE = "21"                       # after the country block's rules (11 to 13), before the baseline's own
KEEP = "Pazuzu: allow "
TEMP = "Pazuzu: 30-second allow "
KINDS = ("out", "home", "udp")
_MAC = re.compile(r"^[0-9a-f]{2}(:[0-9a-f]{2}){5}$")
_HOME = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]   # not Python's is_private, which also takes documentation ranges
# BUILD 491 ("The port it came in on was not understood" on Allow it for a Tuya bulb): OPNsense names a
# VLAN port "vlan0.10" and a Wi-Fi one "iwn0_wlan1"; the dot and the underscore were turned away, so nothing on the IoT
# network could be allowed. The firewall's own port list still decides (interface_id), this only screens the text.
_DEVICE = re.compile(r"^[a-z][a-z0-9_.]{0,31}$")

# BUILD 595 (the maintainer, 5 Dec 2026: "add device advice to next build, users will want to know"): what a port is for and what
# we would do, said on the card. Only ports we can say something true about; the rest keep the plain question.
ADVICE = {
    ("tcp", "993"): "Secure mail (reading). Usually safe to allow.",
    ("tcp", "465"): "Sending mail, encrypted. Usually safe to allow.",
    ("tcp", "587"): "Sending mail. Usually safe to allow.",
    ("tcp", "5223"): "Apple's push notifications. Usually safe to allow.",
    ("tcp", "5228"): "Google's push notifications. Usually safe to allow.",
    ("tcp", "8883"): "A smart device's cloud link (MQTT, encrypted). Usually safe for that device.",
    ("tcp", "1883"): "A cloud link without encryption (MQTT). Allow only if its app needs it.",
    ("tcp", "8443"): "Web traffic on another port, usually an app's own server. Usually safe to allow.",
    ("tcp", "22"): "Remote sign-in (SSH). Allow only if you know why this device does it.",
    ("tcp", "23"): "Telnet, an old remote sign-in with no encryption. We would keep this blocked.",
    ("tcp", "25"): "Mail between mail servers. A home device asking this is often malware. We would keep this blocked.",
    ("tcp", "445"): "Windows file sharing. Never to the internet. We would keep this blocked.",
    ("tcp", "3389"): "Remote Desktop to the internet. We would keep this blocked unless you set it up.",
    ("udp", "3478"): "Video and voice calls (STUN). Usually safe to allow.",
    ("udp", "19302"): "Google Meet and Duo calls (STUN). Usually safe to allow.",
}


def advice(proto: str, dport: str) -> str:
    """One short sentence for a port we know, or ""."""
    return ADVICE.get((str(proto or "").lower(), str(dport or "")), "")


def description(src: str, proto: str, dport: str, temp: bool) -> str:
    return (TEMP if temp else KEEP) + f"{src} {proto.lower()}/{dport}"


def check(src, proto, dport, device) -> list[str]:
    """Why this block cannot be allowed from here. Empty means it can."""
    out: list[str] = []
    try:
        a = ipaddress.ip_address(str(src))
        if a.version != 4 or not any(a in n for n in _HOME) or str(src).endswith(".255"):
            out.append("Only a device on your own network can be allowed here.")
    except ValueError:
        out.append("That device's address was not understood.")
    if str(proto).lower() not in ("tcp", "udp"):
        out.append("Only TCP and UDP can be allowed here.")
    if not re.fullmatch(r"[0-9]{1,5}", str(dport or "")) or not 1 <= int(dport) <= 65535:
        out.append("That block has no port to allow.")
    if not _DEVICE.match(str(device or "")):
        out.append("The port it came in on was not understood.")
    return out


def clean_mac(mac) -> str:
    m = re.sub(r"[^0-9a-fA-F]", "", str(mac or "")).lower()
    m = ":".join(m[i:i + 2] for i in range(0, 12, 2)) if len(m) == 12 else ""
    if not _MAC.match(m):
        raise ValueError("That device's hardware address was not understood.")
    return m


def dev_alias(mac: str) -> str:
    return "PZ_dev_" + mac.replace(":", "")


def dev_alias_values(mac: str, name: str) -> dict[str, str]:
    return {"enabled": "1", "name": dev_alias(mac), "type": "mac", "content": mac,
            "description": "Pazuzu: " + (name or mac)}


# BUILD 612 (a running firewall, 16 Dec 2026: Pazuzu's own "any udp out" allows read as DNS, time and QUIC drifted): a UDP allow to the
# internet is every UDP port but 53 (DNS), 123 (time) and 443 (QUIC), so it never lets a device skip the firewall's
# resolver, its clock or the QUIC block. One port list, shared with the cameras' rule (iot_cloud).
UDP_OPEN = "PZ_udp_open"
UDP_OPEN_RANGES = ("1:52", "54:122", "124:442", "444:65535")


def udp_open_alias_values() -> dict:
    return {"enabled": "1", "name": UDP_OPEN, "type": "port", "content": "\n".join(UDP_OPEN_RANGES),
            "description": "Pazuzu: UDP to the internet, all but DNS (53), time (123) and QUIC (443)"}


def keep_description(kind: str, mac: str, proto: str, dport: str) -> str:
    if kind == "udp":
        return KEEP + f"{mac} any udp out"
    if kind == "home":
        return KEEP + f"home to {mac} {proto.lower()}/{dport}"
    return KEEP + f"{mac} {proto.lower()}/{dport} out"


def keep_values(kind: str, iface_id: str, mac: str, proto: str, dport: str, home_net: str = "") -> dict[str, str]:
    """The three kinds of Always. `iface_id` is the port the rule sits on: the device's for out and udp, the home
    network's for home (with `home_net` its network)."""
    base = {"enabled": "1", "sequence": SEQUENCE, "action": "pass", "direction": "in", "ipprotocol": "inet", "log": "0",
            "interface": iface_id, "description": keep_description(kind, mac, proto, dport)}
    if kind == "udp":
        return {**base, "protocol": "UDP", "source_net": dev_alias(mac), "destination_net": "private_networks",
                "destination_not": "1", "destination_port": UDP_OPEN}
    if kind == "home":
        return {**base, "protocol": str(proto).upper(), "source_net": home_net, "destination_net": dev_alias(mac),
                "destination_port": str(dport)}
    return {**base, "protocol": str(proto).upper(), "source_net": dev_alias(mac), "destination_net": "private_networks",
            "destination_not": "1", "destination_port": str(dport)}


def rule_values(iface_id: str, src: str, proto: str, dport: str, temp: bool) -> dict[str, str]:
    """By address: the 30-second test (to anywhere, it is gone in 30 seconds), or an Always on a firewall with no plugin
    to name the device, which is internet only (BUILD 426)."""
    return {"enabled": "1", "sequence": SEQUENCE, "action": "pass", "interface": iface_id, "direction": "in",
            "ipprotocol": "inet", "protocol": str(proto).upper(), "source_net": str(src),
            "destination_net": "any" if temp else "private_networks", **({} if temp else {"destination_not": "1"}),
            "destination_port": str(dport), "log": "0", "description": description(src, proto, dport, temp)}


def note_for(dst: str) -> str:
    """A plain warning for the kinds of block where allowing rarely helps; empty for the rest."""
    try:
        a = ipaddress.ip_address(str(dst))
    except ValueError:
        return ""
    if a.version == 4 and (a.is_multicast or str(dst) == "255.255.255.255" or str(dst).endswith(".255")):
        return "This is a broadcast or multicast. Allowing it rarely helps, because it does not cross to other networks."
    if any(a in n for n in _HOME):
        return "This is aimed at another network inside your home. Allow it only if you meant that device to reach it."
    return ""
