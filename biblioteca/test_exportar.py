import csv
import io
import unittest

if __package__:
    from .exportar import exportar
else:
    from exportar import exportar


class Exportacao(unittest.TestCase):
    def test_sem_notas(self):
        self.assertEqual(exportar([]), "titulo,texto\r\n")

    def test_acentos_e_vazio(self):
        self.assertEqual(exportar([("Ação", "")]), "titulo,texto\r\nAção,\r\n")

    def test_virgula(self):
        self.assertEqual(exportar([("A,B", "C")]), 'titulo,texto\r\n"A,B",C\r\n')

    def test_aspas(self):
        self.assertEqual(exportar([("A", 'a"b')]), 'titulo,texto\r\nA,"a""b"\r\n')

    def test_quebra_e_ordem(self):
        dados = [["A", "1\n2"], ["B", "3"], ["B", "3"]]
        saida = exportar(dados)
        self.assertIn('"1\n2"', saida)
        self.assertEqual(list(csv.reader(io.StringIO(saida, newline="")))[1:], dados)


    def test_tres_mutantes_semanticos(self):
        if __package__:
            from .mutacoes import verificar
        else:
            from mutacoes import verificar
        resultados = verificar()
        self.assertEqual(len(resultados), 3)
        self.assertTrue(all(resultados.values()))
