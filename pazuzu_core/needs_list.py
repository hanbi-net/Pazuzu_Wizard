"""The one "needs you" list — needs_list.py (BUILD 581; the maintainer, 1 Dec 2026: "python is the construct that all platforms are going to
follow" — "go").

Until now three things on three pages all meant "something needs you, here is a button": the manager's bars at the top
of its Home (a newcomer to quarantine, a device knocking to allow, a thing to set up), the Box page's verdict card
(the drifted settings and the newcomers again, with no buttons), and the Blocks page's "worth a look" bars (keep
blocking, allow for 30 s). Three shapes, three sets of words, three drawers on every platform.

This file makes them one list. Each item is text, a kind, and the one or two actions it takes; every surface draws the
list the same way and calls back with an item and an action. The web manager's Home, the apps' Box page, the box's
screen and the TV (read only there) all draw it. The happiness index is 100 less what is on it, so the number and the
list can never disagree.

The list is built from what the wizard's engine already knows (pending_nags, the state's controls, the box's own
"worth a look", the firmware check); the actions map to what the manager already does (quarantine_add, block_allow,
ignore_offer, private_relay_choose, happy_finish_start, firmware_update) and to the box's own calls (/blocks/mute,
/ask). Nothing new changes the firewall; the passkey rule is the same as everywhere: an action that writes asks for
it through the same gate the manager uses.

Pure functions here; the wizard calls them with what it has. Wire shape, for every drawer:

    {"items": [{"id": "drift:client_ntp", "kind": "drift", "text": "...", "detail": "...", "tone": "coral",
                "actions": [{"id": "fix", "label": "Put back", "passkey": true}]},
               {"id": "newcomer:aa:bb:...", "kind": "newcomer", ..., "actions": [{"id": "quarantine", ...}]},
               {"id": "allow:...", "kind": "allow", ..., "actions": [{"id": "allow", ...}, {"id": "ignore", ...}]},
               {"id": "look:<key>", "kind": "look", ..., "actions": [{"id": "keep", ...}, {"id": "explain", "explain": "..."}]},
               {"id": "nag:relay", "kind": "nag", ..., "actions": [{"id": "let", ...}, {"id": "keep", ...}]},
               {"id": "todo:vpn", "kind": "todo", ..., "actions": [{"id": "open", "label": "Set it up", "view": "vpn"}]},
               {"id": "firmware", "kind": "update", ..., "actions": [{"id": "update", "label": "Update it now", "passkey": true}]}],
     "count": 7, "read_only": false}

`passkey: true` means the action writes to the firewall (or the box) and the surface should expect the approval
flow. An action with `view` opens a page of the manager or the setup; a TV or a watch shows it greyed. `explain` is
text to show, no call. Kinds, in the order they are listed: drift, newcomer, allow, look, nag, todo, update.
"""
from __future__ import annotations

import re
from typing import Any, Iterable, Mapping

KINDS = ("drift", "newcomer", "allow", "look", "nag", "todo", "update")
# BUILD 597 (the maintainer, 7 Dec 2026: "we need balance and an explainer on the happiness index"; go): ONE formula, here and on
# the box (hanbi_box/blocks_view.py carries the same numbers, and a test holds them equal). 100, less 10 for each setting
# that drifted, 3 for each thing waiting on a decision, 2 for each "worth a look", 20 for each service that is down.
# Kept on purpose costs nothing (it is not on the list). The manager showed "22 of 26 enforced" in its ring while the
# box showed 65: two different numbers that looked like one. Now both show this one, and say what it is made of.
DRIFT_COST, ITEM_COST, LOOK_COST, DOWN_COST = 10, 3, 2, 20
HAPPY, FINE = 90, 60
# BUILD 598 (the maintainer, 7 Dec 2026: "possibly a blocking bool that affects score"; "all"): while Pazuzu's blocking is paused
# or off the firewall is not doing its job, whatever else is green. That costs 50, so the band can only be "Needs you".
PAUSED_COST = 50
PAUSED_WORDS = "Blocking is paused"

_ID = re.compile(r"[^a-z0-9:_.-]")


def _slug(text: Any) -> str:
    return _ID.sub("-", str(text or "").lower())[:80]


def _action(aid: str, label: str, passkey: bool = False, **more) -> dict:
    out = {"id": aid, "label": label, "passkey": bool(passkey)}
    out.update({k: v for k, v in more.items() if v is not None})
    return out


# BUILD 585 (lab, 1 Dec 2026: "Put back" on a certificate never set): a drifted control whose fix is not the plan's
# (Finish getting to Happy) opens its own page instead, where its own button is; the plan would do nothing for it.
OWN_PAGE = {"ssh": ("Open", "access")}
# BUILD 605 (a test box, 15 Dec 2026: "Set it up" on the certificate row opened the top of From outside): these open
# the setting's own sheet on Home, where its install and its request are.
OWN_SHEET = {"certificate": "Set it up"}
# BUILD 598 (the maintainer: "make everything actionable if ask for attention"): drifts whose fix is its own call, which the
# Shields card used to carry as loose buttons. Each is the manager's own job, behind the same passkey gate.
# What "Put back" (Finish getting to Happy) can put back. A drifted setting that is none of these, and has no fix of
# its own below, gets "Look": it opens the setting's own sheet on the manager's Home, where its own button is. Before,
# "Put back" was offered for those too, read the firewall, and changed nothing.
PLAN_FIXES = ("ntp_dhcp_option", "admin_session", "console_menu", "ids_rulesets", "lists_refresh", "dns_redirects", "dns_tls",
              "ntp_redirects", "vpn_access", "iot_cloud", "forwards")
OWN_FIX = {"ntp_service": ("time", "Start the time service"),
           "ipv6_interfaces": ("ipv6", "Turn IPv6 off"), "ipv6_system_setting": ("ipv6", "Turn IPv6 off")}

# BUILD 595 (a live firewall, 6 Dec 2026: "Put back" on "No QUIC to the internet" read the firewall for 40 s and the card never
# cleared): these four drift because of a rule the person made (on that firewall, the lab box's "out as if at the edge" rules,
# made on purpose). Finish getting to Happy never changes a person's own rules, so Put back could not fix them. They get
# "Keep it on purpose" (the list stops counting it, until a different rule causes it) and "What is this?" instead.
OWN_RULE = ("dns_bypass", "client_ntp", "quic", "ipv6")
OWN_UDP = re.compile(r"^Pazuzu: (allow [0-9a-f:]{17} any udp out|camera live video \(internet only\))$")   # BUILD 612


def accept_key(control: Mapping) -> str:
    """What "Keep it on purpose" remembers: the control and the rules that cause it. A new rule brings the card back."""
    cid = str(control.get("id") or control.get("control") or "")
    found = sorted(str(f) for f in (control.get("findings") or []) if isinstance(f, str))
    return cid + "|" + "|".join(found)


ROOT_CONTROL = "root_password"     # box_controls.ROOT


def not_met(cid: str, title: Any = None) -> str:
    """BUILD 626: a drifted setting is listed under what is wrong (box_controls.NOT_MET), not under its goal."""
    from pazuzu_core.box_controls import NOT_MET
    return NOT_MET.get(str(cid or "")) or str(title or cid or "A setting")


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", str(text).lower()) if len(w) > 2}


def _says_again(detail: str, finding: str) -> bool:
    """BUILD 604 (a test box, 15 Dec 2026: the Secure Shell row said its sentence twice): the finding already says most
    of what the verdict line says, so the row shows the finding alone."""
    d = _words(detail)
    return bool(d) and len(d & _words(finding)) >= 0.7 * len(d)


def from_controls(controls: Iterable[Mapping], accepted: Iterable[str] = ()) -> list[dict]:
    """A drifted control becomes one item with Put back. The fix is the manager's own: Finish getting to Happy
    (the plan, one passkey), which is what the manager's Home does for a drifted setting today. A control the plan
    does not cover (OWN_PAGE) gets "Set it up", which opens the page with its own button."""
    out = []
    accepted = set(accepted or ())
    for c in controls or []:
        if not isinstance(c, Mapping) or c.get("status") != "drifted":
            continue
        if accept_key(c) in accepted:
            continue                                     # BUILD 595: kept on purpose
        cid = str(c.get("id") or c.get("control") or "")
        title = not_met(cid, c.get("title"))
        detail = str(c.get("detail") or c.get("reason") or c.get("text") or "")
        if detail in ("", "Meets its target."):
            detail = ""
        found = c.get("findings")
        if isinstance(found, list) and found and isinstance(found[0], str):     # BUILD 585: the reason, not the title alone
            detail = found[0] if _says_again(detail, found[0]) else (detail.rstrip(". ") + ". " if detail else "") + found[0]
        own = OWN_PAGE.get(cid)
        rules = [str(f) for f in (c.get("findings") or []) if isinstance(f, str)]
        if cid in OWN_RULE and rules:
            said = ", ".join(f"\u201c{r}\u201d" for r in rules[:3]) + (" and more" if len(rules) > 3 else "")
            explain = (f"A rule of yours does this: {said}. Pazuzu never changes rules you made, so Put back cannot. "
                       "If it is on purpose (a test box, a device that needs it), keep it, and this stops counting "
                       "against you until a different rule does the same. If not, switch the rule off on the "
                       "firewall's own page (Firewall, Rules).")
            # BUILD 612: when Pazuzu's own UDP allows are among the causes, the first thing to offer is to narrow those
            ours = [r for r in rules if OWN_UDP.match(r)]
            if ours and len(ours) == len(rules):
                explain = ("Pazuzu's own allow does this: " + said + ". It was made before Pazuzu left DNS, time and QUIC "
                           "out of the UDP it lets through. Narrow Pazuzu's allows keeps the video and calls working and "
                           "closes those three. Undo puts it back.")
            actions = [_action("accept", "Keep it on purpose"), _action("explain", "What is this?", explain=explain)]
            if ours:
                actions.insert(0, _action("narrow", "Narrow Pazuzu's allows", True))
            out.append({"id": "drift:" + _slug(cid or title), "kind": "drift", "text": title, "detail": detail,
                        "tone": "coral", "actions": actions, "_accept": accept_key(c)})
            continue
        fix = OWN_FIX.get(cid)
        action = (_action("open", OWN_SHEET[cid], control=cid, view="overview") if cid in OWN_SHEET
                  else dict(_action("open", own[0], False), view=own[1]) if own
                  else _action(fix[0], fix[1], True) if fix
                  else _action("fix", "Put back", True) if (cid in PLAN_FIXES or cid in OWN_RULE or not cid)
                  else _action("open", "Look", control=cid, view="overview"))
        out.append({"id": "drift:" + _slug(cid or title), "kind": "drift", "text": title, "detail": detail,
                    "tone": "coral", "actions": [action]})
    return out


def from_nags(nags: Iterable[Mapping]) -> list[dict]:
    """The manager's bars (pending_nags) as items: quarantine offers, allow and promote offers, the Private Relay
    question, and the set-up-this things (each with the page it opens)."""
    out = []
    for n in nags or []:
        if not isinstance(n, Mapping):
            continue
        text = str(n.get("text") or "").strip()
        if not text:
            continue
        tone = "coral" if n.get("critical") else "amber"
        if isinstance(n.get("quarantine"), Mapping):
            q = n["quarantine"]
            out.append({"id": "newcomer:" + _slug(q.get("mac") or q.get("name")), "kind": "newcomer", "text": text,
                        "detail": "", "tone": tone,
                        # BUILD 601 (the maintainer, 15 Dec: three virtual machines of his own got Quarantine as the only button):
                        # "It's mine" takes a device that only turned up unnamed off the list, and changes nothing on
                        # the firewall. A device caught probing or reaching bad traffic is offered again.
                        "actions": [_action("quarantine", "Quarantine", True)]
                                   + ([_action("mine", "It's mine")] if int(q.get("score") or 1) <= 1 else []),
                        "_quarantine": dict(q)})
        elif isinstance(n.get("allow"), Mapping) or isinstance(n.get("promote"), Mapping):
            key = "allow" if isinstance(n.get("allow"), Mapping) else "promote"
            d = n[key]
            out.append({"id": f"{key}:" + _slug(d.get("key") or d.get("id") or (str(d.get("src") or d.get("device") or "") + "-" + str(d.get("dport") or d.get("port") or ""))),
                        "kind": "allow", "text": text, "detail": "", "tone": tone,
                        "actions": [_action(key, str(n.get("label") or ("Allow it" if key == "allow" else "Move it")), True),
                                    _action("ignore", "Ignore")],
                        "_offer": {key: dict(d)}})
        elif n.get("relay"):
            out.append({"id": "nag:relay", "kind": "nag", "text": text, "detail": "", "tone": tone,
                        "actions": [_action("let", "Let it through", True), _action("keep", "Keep it blocked")]})
        elif n.get("view") or n.get("wizard"):
            where = str(n.get("view") or n.get("wizard") or "")
            out.append({"id": "todo:" + _slug(where.lstrip("#")), "kind": "todo", "text": text, "detail": "",
                        "tone": tone, "actions": [_action("open", str(n.get("label") or "Open"), view=where)]})
        elif n.get("url"):                               # BUILD 598: nothing asks for attention without a way to act
            out.append({"id": "todo:" + _slug(text[:40]), "kind": "todo", "text": text, "detail": "", "tone": tone,
                        "actions": [_action("open", str(n.get("label") or "Open"), url=str(n["url"]))]})
        else:
            out.append({"id": "nag:" + _slug(text[:40]), "kind": "nag", "text": text, "detail": "", "tone": tone,
                        "actions": [_action("open", str(n.get("label") or "Look"), view="overview")]})
    return out


def from_looks(looks: Iterable[Mapping]) -> list[dict]:
    """The box's "worth a look" bars (its Blocks page), as items. Their actions are the box's own calls (/blocks/mute,
    /ask), carried as `box` so the act route forwards them; "What is this?" is text."""
    out = []
    for lk in looks or []:
        if not isinstance(lk, Mapping) or not lk.get("key"):
            continue
        actions = []
        for a in lk.get("actions") or []:
            if not isinstance(a, Mapping):
                continue
            label = str(a.get("label") or "")
            if a.get("explain"):
                actions.append(_action("explain", label or "What is this?", explain=str(a["explain"])))
            elif a.get("call"):
                aid = "keep" if str(a["call"]).endswith("/mute") else "allow30" if str(a["call"]).endswith("/ask") else _slug(a["call"])
                actions.append(_action(aid, label + ((", " + str(a["sub"])) if a.get("sub") else ""),
                                       passkey=aid != "keep", box={"call": str(a["call"]), "body": dict(a.get("body") or {})}))
        out.append({"id": "look:" + _slug(lk["key"]), "kind": "look", "text": str(lk.get("title") or ""),
                    "detail": " ".join(x for x in (str(lk.get("detail") or ""), str(lk.get("advice") or "")) if x),
                    "tone": str(lk.get("tone") or "amber"), "actions": actions})
    return out


def from_firmware(fw: Mapping | None) -> list[dict]:
    """An update waiting on the firewall, as the setup's step 1 shows it."""
    if not isinstance(fw, Mapping) or fw.get("offline") or fw.get("state") != "update":
        return []
    ver = str(fw.get("latest") or fw.get("available") or "").strip()
    text = "The firewall has an update waiting" + (f" ({ver})" if ver else "") + "."
    if fw.get("needs_reboot"):
        text = "The firewall's update is installed; it needs a restart to finish."
        return [{"id": "firmware", "kind": "update", "text": text, "detail": "", "tone": "amber",
                 "actions": [_action("reboot", "Restart the firewall now", True)]}]
    return [{"id": "firmware", "kind": "update", "text": text, "detail": "Updates often carry security fixes.",
             "tone": "amber", "actions": [_action("update", "Update it now", True)]}]


def build(controls=None, nags=None, looks=None, firmware=None, read_only: bool = False, accepted: Iterable[str] = ()) -> dict:
    """The list, kinds in order, each item once (by id). `read_only` marks a surface that cannot act (the TV, the box's
    own screen): the drawers grey the buttons and say "from your phone"."""
    items: list[dict] = []
    seen: set[str] = set()
    for part in (from_controls(controls, accepted), from_nags(nags), from_looks(looks), from_firmware(firmware)):
        for it in part:
            if it["id"] in seen:
                continue
            seen.add(it["id"])
            items.append(it)
    # BUILD 604 (a test box, 15 Dec 2026: root's factory password was two rows): the setting's own row says it, so the
    # setup's critical bar for the same thing is left off.
    if any(it["id"] == "drift:" + _slug(ROOT_CONTROL) for it in items):
        items = [it for it in items if not (it["id"] == "todo:admin" and it.get("tone") == "coral")]
    for it in items:
        it["cost"] = item_cost(it)                       # BUILD 598: each row says what it takes off the score
    # dearest first, so the list itself explains the score; within a price, the kinds keep their order
    items.sort(key=lambda it: (-it["cost"], KINDS.index(it["kind"]) if it["kind"] in KINDS else len(KINDS)))
    return {"items": items, "count": len(items), "read_only": bool(read_only)}


def public(needs: Mapping) -> dict:
    """The wire shape: the private carry-alongs (what an action needs to run) stripped."""
    out = []
    for it in needs.get("items") or []:
        out.append({k: v for k, v in it.items() if not str(k).startswith("_")})
    got = {"items": out, "count": len(out), "read_only": bool(needs.get("read_only"))}
    if isinstance(needs.get("happiness"), Mapping):
        got["happiness"] = dict(needs["happiness"])
    for k in ("kept", "changed", "blocking"):            # BUILD 598: kept on purpose, what changed, blocking on or paused
        if k in needs:
            got[k] = needs[k]
    return got


def item_cost(item: Mapping) -> int:
    k = item.get("kind")
    return DRIFT_COST if k == "drift" else LOOK_COST if k == "look" else ITEM_COST if k in ("newcomer", "allow", "nag", "update") else 0


def cost(needs: Mapping, skip: Iterable[str] = ()) -> int:
    """What the list takes off a happiness of 100: DRIFT_COST per drifted setting, LOOK_COST per thing worth a look,
    ITEM_COST per anything else that needs you.
    Things to set up (todo) cost nothing: a fresh box is not unhappy for having no VPN yet. `skip` leaves kinds
    out: the verdict sent to the box (BUILD 582) skips "look", which the box counts itself."""
    total = 0
    skip = set(skip)
    for it in needs.get("items") or []:
        k = it.get("kind")
        if k in skip:
            continue
        if k == "drift":
            total += DRIFT_COST
        elif k == "look":
            total += LOOK_COST
        elif k in ("newcomer", "allow", "nag", "update"):
            total += ITEM_COST
    return min(100, total)


def happiness(needs: Mapping, down: int = 0, paused: bool = False) -> dict:
    """The index and what it is made of: {"score", "band", "tone", "costs": [{"what", "cost"}]}. `down` is how many of
    the firewall's critical services are down (the box reads them; 0 when unknown). `paused`: Pazuzu's blocking is
    paused or off right now (BUILD 598)."""
    items = needs.get("items") or []
    n = {k: sum(1 for it in items if it.get("kind") == k) for k in KINDS}
    decide = n["newcomer"] + n["allow"] + n["nag"] + n["update"]
    costs = []
    if paused:
        costs.append({"what": PAUSED_WORDS, "cost": PAUSED_COST})
    if down:
        costs.append({"what": "%d service%s down" % (down, "" if down == 1 else "s"), "cost": DOWN_COST * down})
    if n["drift"]:
        costs.append({"what": "%d setting%s drifted" % (n["drift"], "" if n["drift"] == 1 else "s"),
                      "cost": DRIFT_COST * n["drift"]})
    if decide:
        costs.append({"what": "%d thing%s waiting on a decision" % (decide, "" if decide == 1 else "s"),
                      "cost": ITEM_COST * decide})
    if n["look"]:
        costs.append({"what": "%d thing%s worth a look" % (n["look"], "" if n["look"] == 1 else "s"),
                      "cost": LOOK_COST * n["look"]})
    score = max(0, 100 - sum(c["cost"] for c in costs))
    band, tone = ("Happy", "teal") if score >= HAPPY else ("Fine", "amber") if score >= FINE else ("Needs you", "coral")
    return {"score": score, "band": band, "tone": tone, "costs": costs,
            "how": "Starts at 100. Each setting that drifted costs %d, each thing waiting on a decision %d, each thing "
                   "worth a look %d, each service down %d. Blocking paused costs %d. Things to set up and things "
                   "you kept on purpose cost nothing." % (DRIFT_COST, ITEM_COST, LOOK_COST, DOWN_COST, PAUSED_COST)}


def verdict_costs(hp: Mapping) -> list[dict]:
    """What the box is told (BUILD 598): the same lines the manager shows, less the two the box counts itself (services
    down, worth a look), so both screens list the same things at the same prices."""
    return [dict(c) for c in (hp.get("costs") or [])
            if "service" not in str(c.get("what")) and "worth a look" not in str(c.get("what"))]


def trend_note(history: Mapping, day: str, score: int, keep: int = 30) -> dict:
    """The day's last score, kept for the trend (BUILD 598). {day: score}, the newest `keep` days."""
    out = {str(k): int(v) for k, v in (history or {}).items() if isinstance(v, int) or str(v).isdigit()}
    out[day] = int(score)
    return {k: out[k] for k in sorted(out)[-keep:]}


def trend(history: Mapping, days: int = 7) -> list[dict]:
    return [{"day": k, "score": int(history[k])} for k in sorted(history or {})[-days:]]


def find(needs: Mapping, item_id: str) -> dict | None:
    for it in needs.get("items") or []:
        if it.get("id") == item_id:
            return it
    return None


def action_of(item: Mapping, action_id: str) -> dict | None:
    for a in item.get("actions") or []:
        if a.get("id") == action_id:
            return a
    return None
