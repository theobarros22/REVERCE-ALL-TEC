"""Demonstração sintética: três defeitos que a especificação CSV precisa detectar."""
import csv
import io

if __package__:
    from .exportar import exportar
else:
    from exportar import exportar

CASOS = [
    ([], "titulo,texto\r\n"),
    ([("A", "B")], "titulo,texto\r\nA,B\r\n"),
    ([("A,B", "C")], 'titulo,texto\r\n"A,B",C\r\n'),
]


def sem_cabecalho(notas):
    return exportar(notas).partition("\r\n")[2]


def delimitador_errado(notas):
    destino = io.StringIO(newline="")
    gravador = csv.writer(destino, delimiter=";", lineterminator="\r\n")
    gravador.writerow(("titulo", "texto"))
    gravador.writerows(notas)
    return destino.getvalue()


def sem_escape(notas):
    return "\r\n".join(["titulo,texto", *(",".join(row) for row in notas)])+"\r\n"


MUTANTES = (sem_cabecalho, delimitador_errado, sem_escape)


def falhas(candidato):
    # Exceções inesperadas propagam: falha do ambiente não conta como mutante detectado.
    return [i for i, (entrada, esperado) in enumerate(CASOS) if candidato(entrada) != esperado]


def verificar():
    if falhas(exportar):
        raise AssertionError("A referência sintética falhou")
    resultados = {fn.__name__: falhas(fn) for fn in MUTANTES}
    if not all(resultados.values()):
        raise AssertionError("Sobreviveu uma versão com defeito")
    return resultados


if __name__ == "__main__":
    import json
    print(json.dumps({"referencia": "aprovada", "mutantes_detectados": verificar()}, indent=2))
