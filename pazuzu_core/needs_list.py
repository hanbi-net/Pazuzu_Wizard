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
DRIFT_COST, ITEM_COST = 5, 3          # the happiness index: a drifted setting costs 5, anything else on the list 3

_ID = re.compile(r"[^a-z0-9:_.-]")


def _slug(text: Any) -> str:
    return _ID.sub("-", str(text or "").lower())[:80]


def _action(aid: str, label: str, passkey: bool = False, **more) -> dict:
    out = {"id": aid, "label": label, "passkey": bool(passkey)}
    out.update({k: v for k, v in more.items() if v is not None})
    return out


def from_controls(controls: Iterable[Mapping]) -> list[dict]:
    """A drifted control becomes one item with Put back. The fix is the manager's own: Finish getting to Happy
    (the plan, one passkey), which is what the manager's Home does for a drifted setting today."""
    out = []
    for c in controls or []:
        if not isinstance(c, Mapping) or c.get("status") != "drifted":
            continue
        cid = str(c.get("id") or c.get("control") or "")
        title = str(c.get("title") or cid or "A setting")
        detail = str(c.get("detail") or c.get("reason") or "")
        out.append({"id": "drift:" + _slug(cid or title), "kind": "drift", "text": title, "detail": detail,
                    "tone": "coral", "actions": [_action("fix", "Put back", True)]})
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
                        "detail": "", "tone": tone, "actions": [_action("quarantine", "Quarantine", True)],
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
        else:
            out.append({"id": "nag:" + _slug(text[:40]), "kind": "nag", "text": text, "detail": "", "tone": tone,
                        "actions": []})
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


def build(controls=None, nags=None, looks=None, firmware=None, read_only: bool = False) -> dict:
    """The list, kinds in order, each item once (by id). `read_only` marks a surface that cannot act (the TV, the box's
    own screen): the drawers grey the buttons and say "from your phone"."""
    items: list[dict] = []
    seen: set[str] = set()
    for part in (from_controls(controls), from_nags(nags), from_looks(looks), from_firmware(firmware)):
        for it in part:
            if it["id"] in seen:
                continue
            seen.add(it["id"])
            items.append(it)
    items.sort(key=lambda it: KINDS.index(it["kind"]) if it["kind"] in KINDS else len(KINDS))
    return {"items": items, "count": len(items), "read_only": bool(read_only)}


def public(needs: Mapping) -> dict:
    """The wire shape: the private carry-alongs (what an action needs to run) stripped."""
    out = []
    for it in needs.get("items") or []:
        out.append({k: v for k, v in it.items() if not str(k).startswith("_")})
    return {"items": out, "count": len(out), "read_only": bool(needs.get("read_only"))}


def cost(needs: Mapping, skip: Iterable[str] = ()) -> int:
    """What the list takes off a happiness of 100: 5 per drifted setting, 3 per anything else that needs you.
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
        elif k in ("newcomer", "allow", "look", "nag", "update"):
            total += ITEM_COST
    return min(100, total)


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
