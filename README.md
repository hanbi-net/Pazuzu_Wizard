<p align="center">
  <img src="docs/img/pazuzu-mark.png" alt="Pazuzu" width="108">
</p>

<h1 align="center">Pazuzu</h1>

<p align="center">Sets up your OPNsense firewall, over the firewall's own API, and then keeps checking that it stayed set up.</p>

<p align="center">
  <a href="https://github.com/hanbi-net/Pazuzu_Wizard/releases"><img alt="Release" src="https://img.shields.io/github/v/release/hanbi-net/Pazuzu_Wizard?include_prereleases&label=beta%202&color=2f7d5a"></a>
  <a href="LICENSE"><img alt="Licence" src="https://img.shields.io/badge/licence-Apache--2.0-blue"></a>
  <img alt="OPNsense" src="https://img.shields.io/badge/OPNsense-26.7%2B-orange">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11%2B-3776ab">
  <a href="https://hanbi.net"><img alt="hanbi.net" src="https://img.shields.io/badge/hanbi.net-site-555"></a>
</p>

<p align="center">
  <img src="docs/img/every-screen.png" alt="Pazuzu on an iPhone, an Android phone, a watch and a TV: the same box, the same words (sample data)" width="100%">
</p>

**Beta 2 (build 584).** This repository is the open part: the setup wizard. The Pazuzu apps (iPhone, Apple TV and
Watch, Android, Wear OS and TV, Windows) and the Hanbi plugin for the firewall are separate and closed; they are free
during the beta. [hanbi.net](https://hanbi.net) has all of them. It is a beta: it changes your firewall, and it does
not make a firewall secure by itself.

## 🧭 Start here

Pick one row. The time is for that first step.

| You have | Do this first | Time |
|---|---|---|
| OPNsense and a Windows PC | The [Windows app](https://hanbi.net/download/): open it, it finds the firewall | 2 min |
| OPNsense and any device with Python | The [wizard zip](https://github.com/hanbi-net/Pazuzu_Wizard/releases): two commands, below | 5 min |
| OPNsense and a phone | [iPhone](https://hanbi.net/iphone/) (TestFlight) or Android (Google Play testing, from [hanbi.net](https://hanbi.net)): set the box up from the phone | 5 min |
| No OPNsense yet | [Getting OPNsense](docs/GETTING_OPNSENSE.md), then one of the rows above. [Choosing a box](https://hanbi.net/hardware/choosing/) if you are buying one | 30 min |
| A box that Pazuzu got wrong | [Open an issue](https://github.com/hanbi-net/Pazuzu_Wizard/issues/new/choose) with the page and what it said | 5 min |

## 📦 Get it

| | |
|---|---|
| **The wizard** (this repository) | [Releases](https://github.com/hanbi-net/Pazuzu_Wizard/releases): `pazuzu_beta2_<build>.zip` and its SHA-256. Needs Python 3.11 or newer. |
| **Windows app** | [hanbi.net/download](https://hanbi.net/download/). It isn't signed yet, so Windows will warn you before it runs. |
| **iPhone, Apple TV, Watch** | TestFlight, from [hanbi.net/iphone](https://hanbi.net/iphone/). |
| **Android, Wear OS, Android TV** | Google Play testing, from [hanbi.net](https://hanbi.net). |
| **No OPNsense yet?** | [Getting OPNsense](docs/GETTING_OPNSENSE.md): download it, install it, or try it from a live disc. [Choosing a box](https://hanbi.net/hardware/choosing/) says what to look for. |

## ▶️ Run the wizard

Two commands. You need Python 3.11 or newer (python.org) and OPNsense 26.7 or newer. The first is run once; the second
from the extracted folder, every time:

    py -m pip install requests cryptography
    py -m pazuzu_core.wizard_server

It opens the setup in your browser and reads the firewall before it shows you anything. Save a backup of the
firewall's configuration first and keep a way back in: it is a beta.

## 🔍 What a check looks like

Every setting on the board is one line, in one of three states. The line says what was found; its button says what
to do.

| The line says | It means | Do next |
|---|---|---|
| **Enforced** | The setting is as the baseline wants it, read from the firewall just now. | Nothing. |
| **Drifted** — *the reason* | The setting moved from where Pazuzu set it; the reason is the rule or value it found, by name. | **Put back** (one passkey) when the plan covers it; the line opens its own page when the fix is a hand switch. |
| **Can't check** | The firewall did not answer that read (an older OPNsense, a page it does not have, no plugin). | Read it again later; the line names what it could not read. |

The number at the top is 100 less what needs you: 5 for each drifted setting, 3 for each newcomer, device knocking or
update waiting. The same number on every screen.

## ✅ What it does

- **Sets the baseline.** DNS and time kept on the firewall, IPv6 off until you want it, the admin pages signed out
  after 15 idle minutes, the console menu behind a password, and a network each for smart devices, guests and
  public servers. Every change goes through the firewall's own API, with the firewall's own backup taken first.
- **Keeps checking.** With the Hanbi plugin, the firewall reads its own settings every hour and after every change,
  and says what drifted. One happiness number, the same on every screen: 100 less what needs you.
- **One list of what needs you.** A drifted setting, a device that turned up with no name, a device knocking on a
  blocked port, an update waiting: each with its button. Nothing writes to the firewall without your passkey.
- **Leaves your rules alone.** Pazuzu reads the rules you made and lists them; it never changes or deletes one.
  Its own carry the `PZ-` prefix.
- **Says what it did.** Every page says what it checked, what it found and what it changed, in plain words.

<p align="center">
  <img src="docs/img/box-screen.png" alt="A Hanbi box's own screen: services up, blocks, who is knocking (sample data)" width="820">
</p>

## 🖥️ Every screen you own

| iPhone | Android | Apple TV |
|:--:|:--:|:--:|
| <img src="docs/img/phone-overview.png" width="230" alt="iPhone overview"> <img src="docs/img/phone-blocks.png" width="230" alt="iPhone Blocks"> | <img src="docs/img/android-overview.png" width="230" alt="Android overview"> | <img src="docs/img/tv-blocks.png" width="520" alt="Apple TV Blocks"> |

| Watch | iPad | The manager (any browser) |
|:--:|:--:|:--:|
| <img src="docs/img/watch-blocks.png" width="200" alt="Watch Blocks"> | <img src="docs/img/tablet-report.png" width="300" alt="iPad report"> | <img src="docs/img/manager-overview.png" width="520" alt="The manager's overview"> |

Every picture here shows sample data and carries the Hanbi stamp.

## 🔒 How it works

**Reads first, writes only what you approve.** The wizard runs on a device on your network and talks to the firewall
over HTTPS with an API key you make for it. It shows the plan before it changes anything, and takes the firewall's own
backup first.

**Nothing is sent to Hanbi unless you press Send on a report.** The privacy notice on hanbi.net says the same, in full.

**A copy run from this repository has no plugin and no manager**, so a few choices do not show; the setup itself is
the same.

## 💬 Where to find us

[hanbi.net](https://hanbi.net) · [r/hanbi_net](https://www.reddit.com/r/hanbi_net/) · [@hanbi@mastodon.social](https://mastodon.social/@hanbi) · [Bluesky](https://bsky.app/profile/hanbi.net) · `#hanbi` on Libera.Chat · feedback@hanbi.net

## 🤝 Taking part

Fixes, firewalls the wizard got wrong, clearer words and plain reports are all welcome: [CONTRIBUTING.md](CONTRIBUTING.md)
says how to propose a change and what happens to it. Results from your own hardware go in
[Hanbi_Hardware](https://github.com/hanbi-net/Hanbi_Hardware). Questions: [r/hanbi_net](https://www.reddit.com/r/hanbi_net/).

## ⚖️ Licence and credits

Licence: Apache-2.0 ([LICENSE](LICENSE), [NOTICE.md](NOTICE.md)). Credits: [docs/ATTRIBUTIONS.md](docs/ATTRIBUTIONS.md).
Other people's licences: [THIRD-PARTY-LICENSES](THIRD-PARTY-LICENSES).
A security problem: [SECURITY.md](SECURITY.md) (security@hanbi.net, not a public issue).

Pazuzu is an independent tool for OPNsense. OPNsense is a trademark of Deciso B.V.; Pazuzu is not part of the
OPNsense project and is not endorsed by Deciso. Zenarmor is a product of Sunny Valley Networks, under its own terms;
Pazuzu is not affiliated with or endorsed by Sunny Valley Networks.
