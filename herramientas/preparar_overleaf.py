"""Empaqueta el código fuente LaTeX autónomo y genera los entregables oficiales del Grupo 2."""

from pathlib import Path
from shutil import copyfile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "informe/latex"
OVERLEAF_ZIP = ROOT / "informe/avance_overleaf.zip"
FINAL_DIR = ROOT / "entrega_final"
PREFIX = "Grupo2_carpio hermoza-molocho condori-vitorino marin"
GITHUB_URL = "https://github.com/lovito99/proyectocuantica\n"


def build_latex_zip(target_zip: Path):
    files = [SOURCE / "main.tex", SOURCE / "referencias.bib"]
    files.extend(sorted((SOURCE / "resultados").glob("*")))
    if not (SOURCE / "resultados/resultados.tex").is_file():
        raise SystemExit("Primero ejecuta: python -m proyecto.experimento")
    with ZipFile(target_zip, "w", ZIP_DEFLATED) as archive:
        for path in files:
            if path.is_file():
                archive.write(path, path.relative_to(SOURCE))
        archive.writestr(
            "LEEME.txt",
            "Grupo 2 - Computacion Cuantica (IF460AIN) - UNSAAC 2026-II\n"
            "Integrantes: Carpio Hermoza Haider Alex, Molocho Condori Brayan Vladymir, Vitorino Marin Efrain\n"
            "Archivo principal: main.tex\n"
            "Compilador: pdfLaTeX + BibTeX.\n"
            "Todos los resultados, tablas y figuras estan incluidos para compilacion autonoma.\n",
        )


def main():
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    build_latex_zip(OVERLEAF_ZIP)

    final_zip = FINAL_DIR / f"{PREFIX}_latex.zip"
    build_latex_zip(final_zip)

    compiled_pdf = SOURCE / "main.pdf"
    if compiled_pdf.is_file():
        copyfile(compiled_pdf, ROOT / "informe/avance_circuitos_reversibles.pdf")
        copyfile(compiled_pdf, FINAL_DIR / f"{PREFIX}_articulo.pdf")

    github_txt = FINAL_DIR / f"{PREFIX}_github.txt"
    github_txt.write_text(GITHUB_URL, encoding="utf-8")

    # Sincronizar recursos compartidos hacia informe/monografia
    mono_dir = ROOT / "informe/monografia"
    if mono_dir.is_dir():
        copyfile(SOURCE / "referencias.bib", mono_dir / "referencias.bib")
        copyfile(SOURCE / "resultados/resultados.tex", mono_dir / "resultados.tex")
        for png in (SOURCE / "resultados").glob("*.png"):
            copyfile(png, mono_dir / "imagenes" / png.name)

    print(f"ZIP Overleaf:  {OVERLEAF_ZIP}")
    print(f"ZIP Classroom: {final_zip}")
    print(f"PDF Articulo:  {FINAL_DIR / f'{PREFIX}_articulo.pdf'}")
    print(f"TXT GitHub:    {github_txt}")


if __name__ == "__main__":
    main()
