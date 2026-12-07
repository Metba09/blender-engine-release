# blender-engine-release

Workflow GitHub Actions qui empaquette le moteur de
[remi-kailli/blender-procedural-animation-skill](https://github.com/remi-kailli/blender-procedural-animation-skill)
et le publie en release.

Lancer : Actions → *Package engine and release* → Run workflow (ou `gh workflow run package-engine.yml`).

Étapes : checkout source → `validate_suite.py` → tests unittest (+ Blender en option) → `scripts/package_engine.py` → vérification des SHA256 → artefact → release (idempotente : tag existant = assets remplacés).

Assets : bundle complet (.zip/.tar.gz), un zip par skill (9, importables), code de l'exemple Octet (option), MANIFEST.json, SHA256SUMS.txt.

`media/` est exclu volontairement : personnage Octet, marque Kailli, films et voix ne sont pas sous licence MIT.
