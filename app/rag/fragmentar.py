from dataclasses import dataclass


@dataclass(frozen=True)
class Fragmento:
    titulo: str
    texto: str


def fragmentar(markdown):
    """Un fragmento por sección `##`: cada una se escribe para entenderse sola."""
    # El "\n" inicial deja la primera sección igual que las demás; lo anterior se descarta.
    secciones = ("\n" + markdown).split("\n## ")[1:]
    return [fragmento for seccion in secciones if (fragmento := _fragmento(seccion))]


def _fragmento(seccion):
    titulo, _, cuerpo = seccion.partition("\n")
    return Fragmento(titulo.strip(), cuerpo.strip()) if cuerpo.strip() else None
