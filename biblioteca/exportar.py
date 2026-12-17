"""Exemplo local com dados sintéticos. Sem arquivos externos ou rede."""
import csv
import io


def exportar(notas):
    destino = io.StringIO(newline="")
    gravador = csv.writer(destino, lineterminator="\r\n")
    gravador.writerow(("titulo", "texto"))
    gravador.writerows(notas)
    return destino.getvalue()
