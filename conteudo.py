"""SHA-256 de membros com orçamento compartilhado, sem carregar o membro inteiro."""
import hashlib
import time


class Orcamento:
    def __init__(self, max_membro=40*1024**2, max_total=128*1024**2, segundos=15):
        self.max_membro, self.max_total = max_membro, max_total
        self.lidos = 0
        self.fim = time.monotonic()+segundos

    def motivo(self, tamanho):
        if type(tamanho) is not int or tamanho < 0:
            raise ValueError("Tamanho de membro inválido")
        if tamanho > self.max_membro:
            return "tamanho"
        if self.lidos+tamanho > self.max_total:
            return "bytes"
        if time.monotonic() > self.fim:
            return "tempo"
        return None

    def calcular(self, stream, tamanho, inicio=b""):
        motivo = self.motivo(tamanho)
        if motivo:
            return None, motivo
        if len(inicio) > tamanho:
            raise ValueError("Prefixo maior que o membro")
        h = hashlib.sha256(inicio)
        self.lidos += len(inicio)
        restante = tamanho-len(inicio)
        while restante:
            if time.monotonic() > self.fim:
                return None, "tempo"
            bloco = stream.read(min(restante,1024**2))
            if not bloco:
                raise ValueError("Membro truncado")
            if len(bloco) > restante:
                raise ValueError("Leitor excedeu o membro")
            h.update(bloco)
            self.lidos += len(bloco)
            restante -= len(bloco)
        return h.hexdigest(), None


def coletar(entradas, abrir, orcamento=None, omitidos=None):
    budget = orcamento or Orcamento()
    hashes, faltantes = {}, dict(omitidos or {})
    for nome, tamanho in sorted(entradas.items()):
        if nome in faltantes:
            continue
        motivo = budget.motivo(tamanho)
        if motivo:
            faltantes[nome] = motivo
            continue
        with abrir(nome) as stream:
            valor, motivo = budget.calcular(stream,tamanho)
        if valor is None:
            faltantes[nome] = motivo
        else:
            hashes[nome] = valor
    return {"conteudo":hashes, "conteudo_omitido":faltantes}
