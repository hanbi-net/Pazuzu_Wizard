"""A trusted monitor (BUILD 592): one device that watches the others (Nagios, Uptime Kuma, a status page's prober).

Found 4 Dec 2026, the first full sweep of a monitoring server behind a Pazuzu firewall: its pings out were dropped, its
time checks and its lookups were answered by the firewall whatever server it asked, so it could not tell what the
outside world sees. A monitor needs three small things the baseline rightly refuses everyone else:

  ping   ICMP to the internet (is the outside reachable, how slow is it)
  time   NTP (UDP 123) to an outside time server (is the firewall's clock right)
  dns    lookups (port 53) to ONE outside resolver, Quad9, to compare with the answer inside the house

Each is its own visible rule on the device's port, named "Pazuzu: trusted monitor <hardware address> <what>", to the
internet only (never a home network), following the device's hardware address. The device also goes on the
PZ_resolves_itself list, so the DNS and time redirects leave it alone; lookups to any other outside server are still
dropped by the baseline's own block. Nothing else changes for it. Off removes the three rules and sends its DNS and
time to the firewall again.
"""
from __future__ import annotations

from pazuzu_core import block_allow as ba
from pazuzu_core import dns_guard
from pazuzu_core import write_engine as we

PREFIX = "Pazuzu: trusted monitor "
RESOLVER = "9.9.9.9"                   # Quad9, the resolver the setup page offers first
RESOLVER_WORD = "Quad9"
KINDS = ("ping", "time", "dns")
WORDS = {"ping": "ping the internet", "time": "ask an outside time server (NTP)",
         "dns": f"ask {RESOLVER_WORD} ({RESOLVER}) for names, and no other outside server"}


def description(mac: str, kind: str) -> str:
    return f"{PREFIX}{mac} {kind}"


def descriptions(mac: str) -> list[str]:
    return [description(mac, k) for k in KINDS]


def values(iface_id: str, mac: str) -> list[dict[str, str]]:
    """The three rules, in KINDS order. `iface_id` is the port the device sits on."""
    base = {"enabled": "1", "sequence": ba.SEQUENCE, "action": "pass", "direction": "in", "ipprotocol": "inet",
            "log": "0", "interface": iface_id, "source_net": ba.dev_alias(mac)}
    out_only = {"destination_net": "private_networks", "destination_not": "1"}
    return [
        {**base, **out_only, "protocol": "ICMP", "description": description(mac, "ping")},
        {**base, **out_only, "protocol": "UDP", "destination_port": "123", "description": description(mac, "time")},
        {**base, "protocol": "TCP/UDP", "destination_net": RESOLVER, "destination_port": "53",
         "description": description(mac, "dns")},
    ]


def monitors(rule_names) -> dict[str, list[str]]:
    """{mac: [the kinds it has]} from the names of the firewall's rules."""
    out: dict[str, list[str]] = {}
    for n in rule_names or []:
        n = str(n or "")
        if not n.startswith(PREFIX):
            continue
        mac, _, kind = n[len(PREFIX):].partition(" ")
        if ba._MAC.match(mac) and kind in KINDS:
            out.setdefault(mac, []).append(kind)
    return out


def lines(who: str, mac: str) -> list[str]:
    """What the passkey screen says."""
    return [f"Make {who} ({mac}) a trusted monitor"] + [f"It may {WORDS[k]}" for k in KINDS] + [
        "To the internet only, never to your home networks", "Its DNS and time are no longer sent to the firewall"]


def turn_on(engine, gate, mac: str, who: str, device: str) -> tuple[list, list[str]]:
    """Make the three rules (the ones not there yet) and put the device on PZ_resolves_itself, with one passkey."""
    iface = engine.interface_id(device)
    if not iface or iface == "wan":
        raise we.WriteError("Pazuzu could not find that device's port on the firewall, so nothing was changed.")
    member = ba.dev_alias(mac)
    missing = [v for v in values(iface, mac) if not engine.exists("fw_rule", v["description"])]
    row = engine._one_row(we.CAPS["resolve_alias"], dns_guard.RESOLVES_ITSELF)
    have = dns_guard.members_in(row.get("content")) if row else []
    listed = member in have
    if not missing and listed:
        return [], [f"{who} is already a trusted monitor."]
    head = lines(who, mac)
    plans = []
    if not engine.exists("dev_alias", member):
        plans.append(engine.build("dev_alias", ba.dev_alias_values(mac, who)))
    plans += [engine.build("fw_rule", v) for v in missing]
    if row is None:
        plans.append(engine.build("resolve_alias", dns_guard.alias_values([member])))
    elif not listed:
        head.append(f"Then put {member} on {dns_guard.RESOLVES_ITSELF}")
    approve = lambda dg, ln: gate(dg, head + list(ln))  # noqa: E731
    outs = list(engine.apply_many(plans, approve)) if plans else []
    if row is not None and not listed:
        # The device's own list is made first (above); the firewall takes only an existing list as a member (BUILD 589).
        content = "\n".join([m for m in have if m != dns_guard.SEED] + [member])
        out = engine.change_text("resolve_alias", dns_guard.RESOLVES_ITSELF, "content", content,
                                 (lambda dg, ln: True) if plans else approve, say=head[0])   # approved above, with the rest
        outs += [out] if out is not None else []
    return outs, [f"{who} is now a trusted monitor: it may ping the internet, ask an outside time server, and ask "
                  f"{RESOLVER_WORD} for names. Nothing else changed for it.",
                  "If its DNS was already redirected to the firewall, Finish getting to Happy gives it its exception.",
                  "Undo takes it back; later, use \"Stop monitoring\" on the Devices table."]


def turn_off(engine, gate, mac: str, who: str) -> tuple[list, list[str]]:
    """Remove the three rules and send the device's DNS and time to the firewall again, with one passkey."""
    member = ba.dev_alias(mac)
    names = [d for d in descriptions(mac) if engine.exists("fw_rule", d)]
    row = engine._one_row(we.CAPS["resolve_alias"], dns_guard.RESOLVES_ITSELF)
    have = dns_guard.members_in(row.get("content")) if row else []
    listed = member in have
    if not names and not listed:
        return [], [f"{who} was not a trusted monitor."]
    head = [f"{who} ({mac}) is no longer a trusted monitor", "Its DNS and time go to the firewall again"]
    approve = lambda dg, ln: gate(dg, head + list(ln))  # noqa: E731
    if names:
        engine.remove_named("fw_rule", names, approve)
    outs = []
    if listed:
        keep = [m for m in have if m != member] or [dns_guard.SEED]
        out = engine.change_text("resolve_alias", dns_guard.RESOLVES_ITSELF, "content", "\n".join(keep),
                                 (lambda dg, ln: True) if names else approve, say=head[0])
        outs += [out] if out is not None else []
    return outs, [f"{who} is no longer a trusted monitor. Its DNS and time go to the firewall again.",
                  "If it resolves names for itself (a second firewall), press \"Resolves itself\" for it again."]
