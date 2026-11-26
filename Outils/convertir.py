#!/usr/bin/env python3
"""Convertit les listes Adblock (EasyList, EasyPrivacy, Liste FR…) au format des
Content Blockers de Safari (WebKit : tableaux de règles trigger / action).

Notre propre convertisseur : Python standard seulement, aucune bibliothèque tierce.
Les listes téléchargées sont des données : elles ne sont jamais exécutées.

Usage :
  python3 -I convertir.py --entree <listes brutes> --sortie <dossier> --date AAAA-MM-JJ [--valider] [--lot 250]

--valider : chaque sélecteur CSS est vérifié par le vrai WebKit de ce Mac
            (verifier_selecteurs.swift). Sans ça, un seul sélecteur refusé fait
            disparaître en silence tout le paquet de sélecteurs où il se trouve.

Sortie : un dossier par extension Safari (Pubs, Traqueurs), avec un JSON par liste et
index.json (les octets de chaque partie, à assembler par l'extension), et rapport.json
(lignes lues, règles produites, règles ignorées par motif). Échoue si une extension peut
dépasser le plafond de règles de Safari.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, OrderedDict

# Liste -> [(fichier, sections à exclure)]. Fanboy Annoyance contient aussi les listes
# réseaux sociaux et cookies : on les retire, elles ont leur propre liste.
# Les listes « pubs-<langue> » sont les listes régionales : l'app n'en met qu'une à la
# fois, celle de la langue de l'iPhone.
LISTES = OrderedDict([
    ("pubs", [("easylist.txt", None)]),
    ("traqueurs", [("easyprivacy.txt", None)]),
    ("cookies", [("easylist-cookie.txt", None)]),
    ("reseaux", [("fanboy-social.txt", None)]),
    ("genes", [("fanboy-annoyance.txt", r"fanboy_social_|easylist_cookie/")]),
    # Les listes régionales : seulement celles qu'une licence permet d'embarquer dans une app vendue
    # (CC BY-SA, CC BY, MIT, Apache, Unlicense). Les listes sous GPL seule (AdGuard…) ou non commerciales
    # sont exclues. L'origine, l'auteur et la licence de chacune sont dans Transparence (Credits.swift).
    ("pubs-fr", [("liste_fr.txt", None)]),
    ("pubs-de", [("de_easylistgermany.txt", None)]),
    ("pubs-it", [("it_easylistitaly.txt", None)]),
    ("pubs-es", [("es_easylistspanish.txt", None)]),
    ("pubs-pt", [("pt_easylistportuguese.txt", None)]),
    ("pubs-nl", [("nl_easylistdutch.txt", None)]),
    ("pubs-pl", [("pl_easylistpolish.txt", None)]),
    ("pubs-cs", [("cs_easylistczechslovak.txt", None)]),
    ("pubs-fi", [("fi_finland.txt", None)]),
    ("pubs-el", [("el_voidgr.txt", None)]),
    ("pubs-hu", [("hu_hufilter_generic.txt", None)]),
    ("pubs-hi", [("hi_indianlist.txt", None)]),
    ("pubs-id", [("id_abpindo.txt", None)]),
    ("pubs-ko", [("ko_youslist.txt", None), ("ko_koreanlist.txt", None)]),
    ("pubs-ro", [("ro_road_light.txt", None), ("ro_rolist_zoso.txt", None)]),
    ("pubs-ru", [("ru_advblock.txt", None)]),
    ("pubs-th", [("th_easylistthailand.txt", None)]),
    ("pubs-zh", [("zh_easylistchina.txt", None)]),
    # hostsVN (MIT) : les régies de pub du Vietnam, en domaines. ABPVN est sous GPLv3 seule : exclue.
    ("pubs-vi", [("vi_hostsvn_adservers.txt", None)]),
])

# Liste régionale -> langues de l'iPhone qui la choisissent (code de langue, sans région).
# Sans liste à elles (EasyList seule) : en, ja, tr, sv (listes sous GPL), uk (la liste russe se choisit à la main),
# da, nb, hr (listes de Dandelion Sprout : elles reprennent des règles sous GPLv3 d'AdGuard ou de licence inconnue).
LANGUES = {
    "pubs-fr": ["fr"], "pubs-de": ["de"], "pubs-it": ["it"], "pubs-es": ["es", "ca"],
    "pubs-pt": ["pt"], "pubs-nl": ["nl"], "pubs-pl": ["pl"], "pubs-cs": ["cs", "sk"],
    "pubs-fi": ["fi"], "pubs-el": ["el"], "pubs-hu": ["hu"], "pubs-hi": ["hi"],
    "pubs-id": ["id", "ms"], "pubs-ko": ["ko"], "pubs-ro": ["ro"], "pubs-ru": ["ru"],
    "pubs-th": ["th"], "pubs-zh": ["zh"], "pubs-vi": ["vi"],
}

# Extension Safari -> listes qu'elle porte. Le nom est celui du dossier de règles de
# l'extension dans le projet (Regles/Pubs, Regles/Traqueurs).
EXTENSIONS = OrderedDict([
    ("Pubs", ["pubs", "genes", "reseaux"]),        # + une liste régionale
    ("Traqueurs", ["traqueurs", "cookies"]),
])

# Safari refuse toute la liste d'une extension au-delà de 150 000 règles : on garde de la
# marge pour les règles perso et la liste blanche.
PLAFOND = 145_000

# Les parties d'une liste, dans l'ordre où l'extension les assemble (toutes les listes de
# la partie 1, puis toutes celles de la partie 2…). Une règle ignore-previous-rules
# n'annule que ce qui la précède : les exceptions d'une liste doivent venir après les
# blocages de toutes les listes, comme dans un bloqueur classique.
PARTIES = ["sélecteurs génériques", "generichide", "blocages et sélecteurs de site",
           "exceptions", "$important"]

ICI = os.path.dirname(os.path.abspath(__file__))

# Types Adblock -> types WebKit. "raw" couvre fetch, XHR, websocket, ping et le reste
# sur toutes les versions d'iOS (les types "fetch", "websocket"… sont plus récents).
TYPES = {
    "script": "script", "image": "image", "stylesheet": "style-sheet", "font": "font",
    "media": "media", "xmlhttprequest": "raw", "websocket": "raw", "ping": "raw",
    "other": "raw", "popup": "popup", "subdocument": "SUBDOC", "document": "document",
}
TYPES_SANS_EQUIVALENT = {"object", "object-subrequest", "webrtc"}
# Ce que veut dire « tous les types » pour une règle sans type (hors document principal).
SOUS_RESSOURCES = ["font", "image", "media", "raw", "script", "style-sheet", "svg-document"]
ALIAS = {
    "3p": "third-party", "1p": "~third-party", "first-party": "~third-party",
    "~first-party": "third-party", "xhr": "xmlhttprequest", "css": "stylesheet",
    "frame": "subdocument", "doc": "document", "ehide": "elemhide",
    "ghide": "generichide", "shide": "specifichide", "beacon": "ping", "from": "domain",
}
OPTIONS_NON_PRISES = {
    "redirect", "redirect-rule", "csp", "removeparam", "rewrite", "replace", "header",
    "permissions", "method", "to", "denyallow", "sitekey", "cname", "inline-script",
    "inline-font", "empty", "mp4", "urltransform", "ipaddress", "strict1p", "strict3p",
    "popunder", "genericblock", "specifichide", "badfilter", "urlskip", "uritransform",
}
# Pseudo-classes « procédurales » d'uBO / ABP / AdGuard : Safari ne sait pas les appliquer.
PROCEDURAL = re.compile(
    r":(-abp-[a-z-]+|has-text|contains|xpath|matches-css(-before|-after)?|upward|remove"
    r"|remove-attr|remove-class|style|min-text-length|watch-attr|watch-attrs|matches-path"
    r"|matches-attr|matches-prop|matches-media|others|if|if-not|nth-ancestor)\(", re.I)
SEPARATEURS_COSMETIQUES = re.compile(r"^([^#]*?)(#@?(?:\$\?|\?|\$|%)?#)(.*)$")
DOMAINES_COSMETIQUES = re.compile(r"^[\w.,~*\-¡-￿]*$")
OPTIONS = re.compile(r"^[a-z0-9~_\-]+(=[^,]*)?(,[a-z0-9~_\-]+(=[^,]*)?)*$", re.I)
DOMAINE_VALIDE = re.compile(r"^[a-z0-9_\-]+(\.[a-z0-9_\-]+)*$")
PREFIXE_DOMAINE = r"^[^:]+:(//)?([^/]+\.)?"   # ce que veut dire "||" en début de règle
SEPARATEUR = r"[^a-zA-Z0-9_.%-]"                # ce que veut dire "^" au milieu d'une règle


class Ignore(Exception):
    """Règle que Safari ne sait pas faire : comptée par motif, jamais devinée."""


def domaine(brut):
    """Un domaine Adblock -> domaine WebKit (minuscules, ASCII, punycode)."""
    d = brut.strip().lower().lstrip(".")
    if d.endswith(".*") or "*" in d or "/" in d:
        raise Ignore("domaine joker ou regex (google.*, /…/)")
    if any(ord(c) > 127 for c in d):
        try:
            d = d.encode("idna").decode("ascii")
        except UnicodeError:
            raise Ignore("domaine non convertible en punycode")
    if not DOMAINE_VALIDE.match(d):
        raise Ignore("domaine mal formé")
    return d


def domaines(liste, sep, stats):
    """'a.com|~b.com' -> (positifs, négatifs). Les entrées impossibles sont retirées."""
    pos, neg, retires = [], [], 0
    for brut in filter(None, (x.strip() for x in liste.split(sep))):
        negatif = brut.startswith("~")
        try:
            d = domaine(brut[1:] if negatif else brut)
        except Ignore:
            retires += 1
            continue
        (neg if negatif else pos).append(d)
    if retires:
        stats["domaines retirés (joker google.*, regex…)"] += retires
    return pos, neg, retires


def regex_webkit_valide(rx):
    """WebKit n'accepte qu'un sous-ensemble des regex (vérifié sur ce Mac)."""
    if any(ord(c) > 127 for c in rx):
        return False
    if "|" in rx.replace("\\|", "") or "{" in rx.replace("\\{", "") or "(?" in rx:
        return False
    if re.search(r"\\[dDwWsSbB0-9]", rx):
        return False
    if "^" in rx[1:].replace("[^", "").replace("\\^", ""):
        return False
    if "$" in rx[:-1].replace("\\$", ""):
        return False
    return True


def motif(m):
    """Motif Adblock -> url-filter WebKit. Renvoie (url-filter, ancré sur un domaine)."""
    if len(m) > 2 and m.startswith("/") and m.endswith("/"):
        rx = m[1:-1]
        if not regex_webkit_valide(rx):
            raise Ignore("regex non prise en charge (|, {n}, \\d…)")
        return rx, False
    if any(ord(c) > 127 for c in m):
        raise Ignore("non-ASCII dans le motif")
    ancre_domaine = m.startswith("||")
    debut, fin = "", ""
    if ancre_domaine:
        m, debut = m[2:], PREFIXE_DOMAINE
    elif m.startswith("|"):
        m, debut = m[1:], "^"
    if m.endswith("|"):
        m, fin = m[:-1], "$"
    sortie, dans_domaine = [], ancre_domaine
    for i, c in enumerate(m):
        if c == "*":
            sortie.append(".*")
        elif c == "^":
            if dans_domaine:
                sortie.append("[/:]")         # l'URL a toujours un "/" ou un port après l'hôte
            elif i == len(m) - 1:
                pass                           # "^" final : fin d'URL ou séparateur, on l'omet
            else:
                sortie.append(SEPARATEUR)
            dans_domaine = False
        elif c in ".+?{}()[]\\$|":
            sortie.append("\\" + c)
        else:
            if c == "/":
                dans_domaine = False
            sortie.append(c)
    corps = "".join(sortie)
    if not debut:
        while corps.startswith(".*"):
            corps = corps[2:]
    if not fin:
        while corps.endswith(".*") and not corps.endswith("\\.*"):
            corps = corps[:-2]
    filtre = debut + corps + fin
    return (filtre or ".*"), ancre_domaine


def regle_reseau(ligne, stats):
    """Une règle réseau Adblock -> (genre, [règles WebKit])."""
    exception = ligne.startswith("@@")
    corps = ligne[2:] if exception else ligne
    options = []
    if "$" in corps:
        i = corps.rindex("$")
        if OPTIONS.match(corps[i + 1:]):
            corps, options = corps[:i], corps[i + 1:].split(",")

    types, sans_types, drapeaux = set(), set(), set()
    trigger = {}
    for opt in options:
        nom, _, valeur = opt.partition("=")
        nom = nom.strip().lower()
        nom = ALIAS.get(nom, nom)
        negatif = nom.startswith("~")
        base = nom[1:] if negatif else nom
        if base in OPTIONS_NON_PRISES:
            raise Ignore(f"option ${base}")
        if base == "third-party":
            trigger["load-type"] = ["first-party" if negatif else "third-party"]
        elif base == "match-case":
            trigger["url-filter-is-case-sensitive"] = True
        elif base == "domain":
            pos, neg, retires = domaines(valeur, "|", stats)
            if retires and not pos and not neg:
                raise Ignore("domaines tous non pris en charge")
            if pos:
                if neg:
                    stats["domaines mixtes simplifiés (seuls les positifs gardés)"] += 1
                trigger["if-domain"] = sorted("*" + d for d in set(pos))
            elif neg:
                trigger["unless-domain"] = sorted("*" + d for d in set(neg))
        elif base in ("important",):
            drapeaux.add("important")
        elif base in ("generichide", "elemhide"):
            drapeaux.add("generichide")
        elif base == "all":
            drapeaux.add("all")
        elif base in TYPES or base in TYPES_SANS_EQUIVALENT:
            (sans_types if negatif else types).add(base)
        else:
            raise Ignore(f"option inconnue ${base}")

    if "generichide" in drapeaux:
        if not exception:
            raise Ignore("$generichide hors exception")
        m = re.match(r"^\|\|([a-z0-9.\-]+)\^?$", corps.lower())
        if not m:
            raise Ignore("$generichide sur un motif complexe")
        drapeaux.discard("generichide")
        if not types:
            return "generichide", [domaine(m.group(1))]

    filtre, ancre_domaine = motif(corps)
    trigger = OrderedDict([("url-filter", filtre)] + list(trigger.items()))

    # Exception $document : le site entier en liste blanche (toutes ses requêtes).
    if exception and "document" in types:
        m = re.match(r"^\|\|([a-z0-9.\-]+)[\^/]?$", corps.lower())
        site = OrderedDict([("url-filter", ".*")])
        if m:
            site["if-domain"] = ["*" + domaine(m.group(1))]
        elif not any(k in trigger for k in ("if-domain", "unless-domain")):
            site["if-top-url"] = [filtre]
        else:
            raise Ignore("exception $document trop complexe")
        return "site", [{"trigger": site, "action": {"type": "ignore-previous-rules"}}]

    # Types : sans type, une règle ancrée sur un domaine bloque tout (même la page) ;
    # une règle de chemin générique ne bloque jamais la page elle-même.
    if types:
        types -= TYPES_SANS_EQUIVALENT
        if not types:
            raise Ignore("type $object / $webrtc sans équivalent")
    elif sans_types:
        types = (set(TYPES) - {"popup", "document"}) - sans_types
    groupes = []
    if "all" in drapeaux or (not types and ancre_domaine):
        groupes.append({})
    elif not types:
        groupes.append({"resource-type": SOUS_RESSOURCES})
        groupes.append({"resource-type": ["document"], "load-context": ["child-frame"]})
    else:
        webkit = {TYPES[t] for t in types}
        if "SUBDOC" in webkit and "document" in webkit:
            webkit.discard("SUBDOC")
        if "SUBDOC" in webkit:
            webkit.discard("SUBDOC")
            groupes.append({"resource-type": ["document"], "load-context": ["child-frame"]})
        if webkit:
            groupes.append({"resource-type": sorted(webkit)})

    action = {"type": "ignore-previous-rules" if exception else "block"}
    regles = []
    for g in groupes:
        t = OrderedDict(trigger)
        t.update(g)
        regles.append({"trigger": t, "action": action})
    genre = "exception" if exception else ("important" if "important" in drapeaux else "bloc")
    return genre, regles


def lire(chemin, exclure, stats):
    """Lit une liste : renvoie les lignes de filtre retenues (sections exclues en moins)."""
    retenues, section, profondeur_if = [], "", 0
    exclusion = re.compile(exclure) if exclure else None
    with open(chemin, encoding="utf-8", errors="replace") as f:
        for ligne in f:
            ligne = ligne.strip()
            if not ligne or ligne.startswith("["):
                continue
            if ligne.startswith("!"):
                m = re.match(r"^! \*\*\* (\S+) \*\*\*", ligne)
                if m:
                    section = m.group(1)
                elif ligne.startswith("!#if"):
                    profondeur_if += 1
                elif ligne.startswith("!#endif"):
                    profondeur_if = max(0, profondeur_if - 1)
                elif ligne.startswith("!#include"):
                    stats["!#include (liste d'un autre bloqueur)"] += 1
                continue
            if exclusion and exclusion.search(section):
                continue
            stats["lignes lues"] += 1
            if profondeur_if:
                stats["bloc !#if (réservé à un autre bloqueur)"] += 1
                continue
            retenues.append(ligne)
    return retenues


def convertir_categorie(fichiers, entree, stats, lot, refuses):
    blocs, exceptions, sites, importants = [], [], [], []
    generichide = set()
    generiques = OrderedDict()          # sélecteur -> domaines où il est désactivé (#@#)
    generiques_sauf = OrderedDict()     # (domaines exclus) -> sélecteurs (~a.com##sel)
    specifiques = []                    # [sélecteur, set(domaines)]
    exceptions_css = []                 # (sélecteur, domaines ou None)

    for nom, exclure in fichiers:
        for ligne in lire(os.path.join(entree, nom), exclure, stats):
            try:
                m = SEPARATEURS_COSMETIQUES.match(ligne)
                if m and DOMAINES_COSMETIQUES.match(m.group(1)) and not ligne.startswith("@@"):
                    doms, sep, sel = m.groups()
                    sel = sel.strip()
                    if sep not in ("##", "#@#"):
                        raise Ignore(f"règle {sep} (script ou CSS injecté)")
                    if sel.startswith("+js("):
                        raise Ignore("scriptlet ##+js")
                    if sel.startswith("^"):
                        raise Ignore("filtrage HTML ##^")
                    if PROCEDURAL.search(sel):
                        raise Ignore("sélecteur procédural (:has-text, :-abp-…)")
                    if "{" in sel:
                        raise Ignore("CSS injecté (sélecteur {style})")
                    pos, neg, retires = domaines(doms, ",", stats)
                    if retires and not pos and not neg:
                        raise Ignore("domaines tous non pris en charge")
                    if sep == "#@#":
                        exceptions_css.append((sel, set(pos) if pos else None))
                        continue
                    if pos:
                        if neg:
                            stats["domaines mixtes simplifiés (seuls les positifs gardés)"] += 1
                        specifiques.append([sel, set(pos)])
                    elif neg:
                        generiques_sauf.setdefault(tuple(sorted(set(neg))), []).append(sel)
                    else:
                        generiques.setdefault(sel, set())
                    continue
                genre, regles = regle_reseau(ligne, stats)
                if genre == "generichide":
                    generichide.update(regles)
                    continue
                {"bloc": blocs, "exception": exceptions, "site": sites,
                 "important": importants}[genre].extend(regles)
            except Ignore as e:
                stats["ignorée : " + str(e)] += 1

    # Exceptions cosmétiques (#@#).
    for sel, doms in exceptions_css:
        if doms is None:
            generiques.pop(sel, None)
            for s in specifiques:
                if s[0] == sel:
                    s[1].clear()
            continue
        if sel in generiques:
            generiques[sel] |= doms
        for s in specifiques:
            if s[0] == sel:
                s[1] -= doms

    # Sélecteurs refusés par WebKit (--valider).
    def garde(sel):
        if sel in refuses:
            stats["ignorée : sélecteur refusé par WebKit"] += 1
            return False
        return True

    def paquets(sels):
        sels = list(OrderedDict.fromkeys(s for s in sels if garde(s)))
        for i in range(0, len(sels), lot):
            yield ", ".join(sels[i:i + lot])

    css = []
    seuls = [s for s, d in generiques.items() if not d]
    for p in paquets(seuls):
        css.append({"trigger": {"url-filter": ".*"},
                    "action": {"type": "css-display-none", "selector": p}})
    sauf = OrderedDict()
    for s, d in generiques.items():
        if d:
            sauf.setdefault(tuple(sorted(d)), []).append(s)
    for d, sels in generiques_sauf.items():
        sauf.setdefault(d, []).extend(sels)
    for d, sels in sauf.items():
        for p in paquets(sels):
            css.append({"trigger": OrderedDict([("url-filter", ".*"),
                                                ("unless-domain", ["*" + x for x in d])]),
                        "action": {"type": "css-display-none", "selector": p}})
    # $generichide : juste après les sélecteurs génériques (de toutes les listes), il n'annule qu'eux.
    masques = []
    if generichide:
        masques.append({"trigger": OrderedDict([("url-filter", ".*"),
                                                ("if-domain", sorted("*" + d for d in generichide))]),
                        "action": {"type": "ignore-previous-rules"}})
    de_site = []
    par_domaines = OrderedDict()
    for sel, doms in specifiques:
        if doms:
            par_domaines.setdefault(tuple(sorted(doms)), []).append(sel)
    for d, sels in par_domaines.items():
        for p in paquets(sels):
            de_site.append({"trigger": OrderedDict([("url-filter", ".*"),
                                                    ("if-domain", ["*" + x for x in d])]),
                            "action": {"type": "css-display-none", "selector": p}})

    # Les parties (voir PARTIES) : CSS génériques, $generichide, blocages et CSS de site,
    # exceptions et sites en liste blanche, puis les règles $important qui passent outre.
    parties, vues = [], set()
    for partie in (css, masques, de_site + blocs, exceptions + sites, importants):
        gardees = []
        for r in partie:
            cle = json.dumps(r, sort_keys=True)
            if cle in vues:
                stats["doublons retirés"] += 1
                continue
            vues.add(cle)
            gardees.append(r)
        parties.append(gardees)
    stats["règles produites"] = sum(len(p) for p in parties)
    stats["dont CSS (paquets de sélecteurs)"] = len(css) + len(de_site)
    return parties, list(generiques) + [s for v in generiques_sauf.values() for s in v] + [s for s, _ in specifiques]


def ecrire(parties, chemin):
    """Écrit la liste en un tableau JSON valide, et renvoie pour chaque partie
    [début, fin, règles] : les octets de ses règles, sans virgule autour. L'extension
    recopie ces morceaux sans relire le JSON."""
    sortie, infos, premiere = bytearray(b"["), [], True
    for partie in parties:
        debut = len(sortie) + (0 if premiere else 1)
        for r in partie:
            if not premiere:
                sortie += b","
            premiere = False
            sortie += json.dumps(r, ensure_ascii=True, separators=(",", ":")).encode("ascii")
        infos.append([debut, len(sortie), len(partie)] if partie else [0, 0, 0])
    sortie += b"]"
    with open(chemin, "wb") as f:
        f.write(sortie)
    return infos


def verifier_selecteurs(selecteurs):
    """Demande au vrai WebKit de ce Mac quels sélecteurs il refuse."""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(sorted(set(selecteurs)), f)
        chemin = f.name
    try:
        sortie = subprocess.run(["swift", os.path.join(ICI, "verifier_selecteurs.swift"), chemin],
                                check=True, capture_output=True, text=True).stdout
        return set(json.loads(sortie))
    finally:
        os.unlink(chemin)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--entree", required=True)
    p.add_argument("--sortie", required=True)
    p.add_argument("--date", required=True, help="jour des listes, AAAA-MM-JJ (affiché dans Transparence)")
    p.add_argument("--lot", type=int, default=250, help="sélecteurs par règle CSS")
    p.add_argument("--valider", action="store_true", help="vérifier les sélecteurs avec WebKit")
    a = p.parse_args()

    refuses = set()
    if a.valider:
        tous = []
        for fichiers in LISTES.values():
            _, sels = convertir_categorie(fichiers, a.entree, Counter(), a.lot, set())
            tous.extend(sels)
        refuses = verifier_selecteurs(tous)
        print(f"WebKit refuse {len(refuses)} sélecteurs sur {len(set(tous))}", file=sys.stderr)

    regionales = [n for n in LISTES if n.startswith("pubs-")]
    rapport, trop = OrderedDict(), False
    for extension, base in EXTENSIONS.items():
        dossier = os.path.join(a.sortie, extension)
        os.makedirs(dossier, exist_ok=True)
        noms = base + (regionales if extension == "Pubs" else [])
        index = OrderedDict([("date", a.date), ("parties", PARTIES), ("listes", OrderedDict())])
        for nom in noms:
            fichiers = LISTES[nom]
            stats = Counter()
            parties, _ = convertir_categorie(fichiers, a.entree, stats, a.lot, refuses)
            chemin = os.path.join(dossier, nom + ".json")
            infos = ecrire(parties, chemin)
            total = sum(i[2] for i in infos)
            index["listes"][nom] = OrderedDict([("regles", total), ("parties", infos)])
            if nom in LANGUES:
                index["listes"][nom]["langues"] = LANGUES[nom]
            ignorees = {k: v for k, v in stats.items() if k.startswith("ignorée") or k.startswith("bloc !#if")}
            rapport[nom] = OrderedDict([
                ("extension", extension),
                ("fichiers", [n for n, _ in fichiers]),
                ("lignes lues", stats["lignes lues"]),
                ("règles produites", total),
                ("dont CSS", stats["dont CSS (paquets de sélecteurs)"]),
                ("ignorées", sum(ignorees.values())),
                ("motifs", OrderedDict(Counter(ignorees).most_common())),
                ("autres", OrderedDict((k, v) for k, v in stats.items()
                                       if k not in ignorees and k not in ("lignes lues", "règles produites",
                                                                          "dont CSS (paquets de sélecteurs)"))),
                ("taille JSON (Ko)", os.path.getsize(chemin) // 1024),
            ])
            print(f"{extension:9} {nom:10} {stats['lignes lues']:7} lignes -> {total:7} règles, "
                  f"{sum(ignorees.values()):6} ignorées, {os.path.getsize(chemin)//1024} Ko", file=sys.stderr)
        with open(os.path.join(dossier, "index.json"), "w", encoding="utf-8") as f:
            json.dump(index, f, ensure_ascii=True, indent=1)
        # Le pire cas : toutes les listes de base et la plus grosse liste régionale.
        pire = sum(index["listes"][n]["regles"] for n in base)
        if extension == "Pubs" and regionales:
            pire += max(index["listes"][n]["regles"] for n in regionales)
        print(f"{extension:9} au plus {pire} règles (plafond {PLAFOND})", file=sys.stderr)
        if pire > PLAFOND:
            print(f"TROP DE RÈGLES dans {extension} : {pire} > {PLAFOND}", file=sys.stderr)
            trop = True
    with open(os.path.join(a.sortie, "rapport.json"), "w", encoding="utf-8") as f:
        json.dump(rapport, f, ensure_ascii=False, indent=2)
    if trop:
        sys.exit(1)


if __name__ == "__main__":
    main()
