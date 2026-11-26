// Compile des listes de règles avec le vrai WebKit (WKContentRuleListStore),
// dans un magasin temporaire. Usage : swift compiler.swift liste1.json [liste2.json …]
// Sortie : une ligne par fichier (OK/ERREUR, règles, temps, tailles).
import Foundation
import WebKit

let dossier = FileManager.default.temporaryDirectory
    .appendingPathComponent("once-regles-\(UUID().uuidString)")
try? FileManager.default.createDirectory(at: dossier, withIntermediateDirectories: true)
guard let magasin = WKContentRuleListStore(url: dossier) else { print("magasin impossible"); exit(1) }

func tailleDossier(_ url: URL) -> Int {
    let e = FileManager.default.enumerator(at: url, includingPropertiesForKeys: [.fileSizeKey])
    var total = 0
    while let f = e?.nextObject() as? URL { total += (try? f.resourceValues(forKeys: [.fileSizeKey]).fileSize) ?? 0 }
    return total
}

var echecs = 0
for (i, chemin) in CommandLine.arguments.dropFirst().enumerated() {
    let url = URL(fileURLWithPath: chemin)
    guard let donnees = try? Data(contentsOf: url), let texte = String(data: donnees, encoding: .utf8) else {
        print("\(url.lastPathComponent)\tERREUR\tlecture impossible"); echecs += 1; continue
    }
    let nb = ((try? JSONSerialization.jsonObject(with: donnees)) as? [Any])?.count ?? -1
    let avant = tailleDossier(dossier)
    var fini = false
    var resultat = ""
    let debut = Date()
    magasin.compileContentRuleList(forIdentifier: "liste\(i)", encodedContentRuleList: texte) { liste, erreur in
        let ms = Int(Date().timeIntervalSince(debut) * 1000)
        if let erreur = erreur as NSError? {
            resultat = "ERREUR\t\(nb) règles\t\(ms) ms\t\(erreur.domain) \(erreur.code) : \(erreur.localizedDescription) \(erreur.userInfo)"
            echecs += 1
        } else if liste != nil {
            let compile = tailleDossier(dossier) - avant
            resultat = "OK\t\(nb) règles\t\(ms) ms\tJSON \(donnees.count / 1024) Ko\tcompilé \(compile / 1024) Ko"
        }
        fini = true
    }
    while !fini { RunLoop.current.run(mode: .default, before: Date().addingTimeInterval(0.05)) }
    print("\(url.lastPathComponent)\t\(resultat)")
}
try? FileManager.default.removeItem(at: dossier)
exit(echecs == 0 ? 0 : 2)
