# Les listes de filtres d'Invisible

[Français](#français) · [English](#english)

## Français

Invisible est le bloqueur de pubs et de traqueurs pour Safari de OnceSuite ([oncesuite.app/invisible](https://oncesuite.app/invisible/)). Ce dépôt contient les listes qu'il embarque, converties au format des bloqueurs de contenu de Safari, et le script qui les convertit.

Les listes viennent de projets libres, cités plus bas avec leurs auteurs et leurs licences. Nous ne les avons pas écrites : nous les avons converties.

### Ce qui change dans la conversion
- Le format : les règles Adblock deviennent des règles WebKit (`trigger` / `action`), regroupées par partie (sélecteurs génériques, `generichide`, blocages et sélecteurs de site, exceptions, `$important`).
- Les règles que Safari ne sait pas appliquer sont retirées : scripts injectés, sélecteurs procéduraux, certaines expressions régulières, options sans équivalent (`$csp`, `$rewrite`…). Le détail, liste par liste et motif par motif, est dans `rapport.json`.
- Chaque sélecteur CSS est vérifié par le vrai moteur de WebKit (`Outils/verifier_selecteurs.swift`) : un seul sélecteur refusé ferait disparaître tout le paquet où il se trouve.

### Le contenu
- `Pubs/` : l'extension « Pubs et gênes » (EasyList, les gênes, les boutons des réseaux sociaux et une liste par langue) ;
- `Traqueurs/` : l'extension « Traqueurs et cookies » (EasyPrivacy et les bannières cookies) ;
- `index.json` dans chaque dossier : la date des listes, le nombre de règles et les octets de chaque partie ;
- `Outils/convertir.py` : le convertisseur (Python standard, aucune bibliothèque tierce) ; `verifier_selecteurs.swift` et `compiler.swift` : les vérifications avec WebKit, sur un Mac.

```
python3 -I Outils/convertir.py --entree <listes brutes> --sortie <dossier> --date AAAA-MM-JJ --valider
```

Listes du 25 novembre 2026. Elles sont mises à jour à chaque version d'Invisible.

### Les licences
Chaque fichier converti reste sous la licence de la liste dont il vient. Pour les listes en Creative Commons BY-SA, la version convertie est sous la même licence. Pour les listes proposées à la fois sous GPLv3 et sous CC BY-SA 3.0, nous prenons CC BY-SA 3.0. Quand un fichier réunit deux listes (`pubs-ko`, `pubs-ro`), chaque règle garde la licence de sa liste. Les textes MIT et Apache 2.0 sont dans `Licences/`.

Le script de conversion et les deux outils Swift (`Outils/`) sont sous licence MIT (`Outils/LICENSE`).

## English

Invisible is OnceSuite's ad and tracker blocker for Safari ([oncesuite.app/invisible](https://oncesuite.app/invisible/)). This repository holds the filter lists it ships, converted to Safari's content blocker format, and the script that converts them.

The lists come from open-source projects, credited below with their authors and licences. We did not write them: we converted them.

### What the conversion changes
- The format: Adblock rules become WebKit rules (`trigger` / `action`), grouped in parts (generic selectors, `generichide`, site blocks and selectors, exceptions, `$important`).
- Rules Safari cannot apply are removed: injected scripts, procedural selectors, some regular expressions, options with no equivalent (`$csp`, `$rewrite`…). `rapport.json` gives the details, list by list and reason by reason.
- Every CSS selector is checked by the real WebKit engine (`Outils/verifier_selecteurs.swift`): a single rejected selector would silently drop the whole batch it belongs to.

### Contents
- `Pubs/`: the "Ads & Annoyances" extension (EasyList, annoyances, social media buttons and one list per language);
- `Traqueurs/`: the "Trackers & Cookies" extension (EasyPrivacy and cookie banners);
- `index.json` in each folder: the date of the lists, the number of rules and the byte ranges of each part;
- `Outils/convertir.py`: the converter (standard Python, no third-party library); `verifier_selecteurs.swift` and `compiler.swift`: checks with WebKit, on a Mac.

Lists of 25 November 2026, updated with each version of Invisible.

### Licences
Each converted file keeps the licence of the list it comes from. Lists under Creative Commons BY-SA stay under the same licence once converted. For lists offered under both GPLv3 and CC BY-SA 3.0, we use CC BY-SA 3.0. When a file combines two lists (`pubs-ko`, `pubs-ro`), each rule keeps the licence of its list. The MIT and Apache 2.0 texts are in `Licences/`.

The conversion script and the two Swift tools (`Outils/`) are under the MIT licence (`Outils/LICENSE`).

## Credits / Crédits

| File / Fichier | Rules / Règles | List / Liste | Authors / Auteurs | Licence |
|---|---:|---|---|---|
| `Pubs/pubs.json` | 59 906 | [EasyList](https://easylist.to/) | The EasyList authors | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3) |
| `Pubs/genes.json` | 6 082 | [Fanboy's Annoyance List](https://easylist.to/) | Fanboy, The EasyList authors | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3) |
| `Pubs/reseaux.json` | 3 750 | [Fanboy's Social Blocking List](https://easylist.to/) | Fanboy, The EasyList authors | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3) |
| `Pubs/pubs-fr.json` | 12 314 | [Liste FR](https://forums.lanik.us/viewforum.php?f=91) | Liste FR | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `Pubs/pubs-de.json` | 3 980 | [EasyList Germany](https://easylist.to/) | The EasyList authors | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3) |
| `Pubs/pubs-it.json` | 2 914 | [EasyList Italy](https://easylist.to/) | The EasyList authors | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3) |
| `Pubs/pubs-es.json` | 1 720 | [EasyList Spanish](https://easylist.to/) | The EasyList authors | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3) |
| `Pubs/pubs-pt.json` | 962 | [EasyList Portuguese](https://easylist.to/) | The EasyList authors | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3) |
| `Pubs/pubs-nl.json` | 1 112 | [EasyList Dutch](https://easylist.to/) | The EasyList authors | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3) |
| `Pubs/pubs-pl.json` | 2 440 | [EasyList Polish](https://easylist.to/) | The EasyList authors | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3) |
| `Pubs/pubs-cs.json` | 427 | [Easylist Czech and Slovak filter list](https://adblock.sk) | adblock.sk | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `Pubs/pubs-fi.json` | 611 | [Adblock List for Finland](https://github.com/finnish-easylist-addition/finnish-easylist-addition) | finnish-easylist-addition | [Unlicense](https://unlicense.org/) |
| `Pubs/pubs-el.json` | 676 | [Greek AdBlock Filter](https://github.com/kargig/greek-adblockplus-filter) | kargig | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `Pubs/pubs-hu.json` | 621 | [Hufilter Basic](https://hufilter.hu) | Hufilter Contributors | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `Pubs/pubs-hi.json` | 9 333 | [IndianList](https://easylist.to/) | The EasyList authors | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3) |
| `Pubs/pubs-id.json` | 5 067 | [ABPindo](https://github.com/ABPindo/indonesianadblockrules) | ABPindo | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3) |
| `Pubs/pubs-ko.json` | 4 239 | [KoreanList](https://forums.lanik.us/viewforum.php?f=111) + [YousList](https://github.com/yous/YousList) | The EasyList authors; yous | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3); [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `Pubs/pubs-ro.json` | 1 474 | [ROad Block Light](https://github.com/tcptomato/ROad-Block) + [ROLIST](https://zoso.ro/rolist/) | ROad Block; zoso.ro | MIT (`Licences/ROad-Block-MIT.txt`); [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| `Pubs/pubs-ru.json` | 21 367 | [RU AdList](https://forums.lanik.us/viewforum.php?f=102) | RU AdList | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| `Pubs/pubs-th.json` | 985 | [EasyList Thailand](https://easylist-thailand.github.io/) | EasyList Thailand | Apache 2.0 (`Licences/EasyList-Thailand-Apache-2.0.txt`) |
| `Pubs/pubs-zh.json` | 13 989 | [EasyList China](https://github.com/easylist/easylistchina) | The EasyList authors | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3) |
| `Pubs/pubs-vi.json` | 857 | [hostsVN](https://bigdargon.github.io/hostsVN/) | BigDargon | MIT (`Licences/hostsVN-MIT.txt`) |
| `Traqueurs/traqueurs.json` | 59 956 | [EasyPrivacy](https://easylist.to/) | The EasyList authors | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (or GPLv3) |
| `Traqueurs/cookies.json` | 10 433 | [Easylist Cookie List](https://easylist.to/) | The EasyList authors | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |

The EasyList Thailand files are modified from the original: converted to Safari's format, as described above. / Les fichiers d'EasyList Thailand sont modifiés : convertis au format de Safari, comme décrit plus haut.

Contact : contact@oncesuite.app
