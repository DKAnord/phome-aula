"""proeve.html med panelet indlejret (til browsere, der ikke henter lokale filer) → proeve_samlet.html."""
import pathlib
H = pathlib.Path(__file__).parent
js = (H.parents[1] / "custom_components/phome_aula/www/phome-aula-panel.js").read_text(encoding="utf-8")
s = (H / "proeve.html").read_text(encoding="utf-8").replace(
    '<script src="../../custom_components/phome_aula/www/phome-aula-panel.js"></script>', "<script>\n" + js + "\n</script>")
(H / "proeve_samlet.html").write_text(s, encoding="utf-8")
