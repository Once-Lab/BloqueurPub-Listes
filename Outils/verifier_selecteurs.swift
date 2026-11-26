// Trouve les sélecteurs CSS que WebKit refuse dans une règle css-display-none.
// WebKit jette en silence toute règle dont un seul sélecteur est invalide : on teste
// donc des paquets, et on coupe en deux ceux qui échouent jusqu'au sélecteur fautif.
// Usage : swift verifier_selecteurs.swift selecteurs.json  -> JSON des refusés sur stdout
import Foundation
import WebKit

let dossier = FileManager.default.temporaryDirectory
    .appendingPathComponent("once-selecteurs-\(UUID().uuidString)")
try? FileManager.default.createDirectory(at: dossier, withIntermediateDirectories: true)
guard CommandLine.arguments.count == 2,
      let magasin = WKContentRuleListStore(url: dossier),
      let donnees = try? Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])),
      let selecteurs = try? JSONDecoder().decode([String].self, from: donnees) else {
    FileHandle.standardError.write("usage : swift verifier_selecteurs.swift selecteurs.json\n".data(using: .utf8)!)
    exit(1)
}

func accepte(_ paquet: ArraySlice<String>) -> Bool {
    let regle: [[String: Any]] = [[
        "trigger": ["url-filter": ".*"],
        "action": ["type": "css-display-none", "selector": paquet.joined(separator: ", ")],
    ]]
    let json = String(data: try! JSONSerialization.data(withJSONObject: regle), encoding: .utf8)!
    var fini = false, ok = false
    magasin.compileContentRuleList(forIdentifier: "essai", encodedContentRuleList: json) { liste, erreur in
        ok = liste != nil && erreur == nil
        fini = true
    }
    while !fini { RunLoop.current.run(mode: .default, before: Date().addingTimeInterval(0.01)) }
    return ok
}

var refuses: [String] = []
func chercher(_ paquet: ArraySlice<String>) {
    if paquet.isEmpty || accepte(paquet) { return }
    if paquet.count == 1 { refuses.append(paquet.first!); return }
    let milieu = paquet.startIndex + paquet.count / 2
    chercher(paquet[paquet.startIndex..<milieu])
    chercher(paquet[milieu..<paquet.endIndex])
}

let taille = 500
var i = 0
while i < selecteurs.count {
    chercher(selecteurs[i..<min(i + taille, selecteurs.count)])
    i += taille
}
try? FileManager.default.removeItem(at: dossier)
print(String(data: try! JSONSerialization.data(withJSONObject: refuses), encoding: .utf8)!)
