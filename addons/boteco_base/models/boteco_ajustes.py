"""Ajustes do Bar: ponto único de configuração (fachada sobre res.company, pos.config e módulos).

A tela não conhece modelos do Odoo: pede `ler()` e manda `salvar({chave: valor})`. Esta fachada sabe onde cada
ajuste mora (empresa, PDVs ativos ou um método de módulo) e grava tudo junto, com permissão e auditoria.

Extensível sem dependência circular: cada módulo boteco_* herda `boteco.ajustes` e acrescenta itens em
`_secoes()` e `_campos()` com super(). Nenhum campo do banco foi renomeado ou apagado.
"""

from odoo import _, api, models
from odoo.exceptions import UserError

ABAS = [
    {"codigo": "negocio", "nome": "Meu negócio e fiscal", "icone": "fa-building"},
    {"codigo": "salao_pdv", "nome": "Salão, mesas e PDV", "icone": "fa-cutlery"},
    {"codigo": "operacao", "nome": "Cozinha, estoque e compras", "icone": "fa-cubes"},
    {"codigo": "equipe", "nome": "Equipe e acessos (PIN)", "icone": "fa-users"},
    {"codigo": "equipamentos", "nome": "Equipamentos e rede", "icone": "fa-print"},
    {"codigo": "recursos", "nome": "Recursos do sistema", "icone": "fa-toggle-on"},
]
TIPOS = {"boolean", "integer", "float", "monetary", "char", "selection", "text"}


class BotecoAjustes(models.AbstractModel):
    _name = "boteco.ajustes"
    _description = "Ajustes do Bar"

    # ------------------------------------------------------------------ esquema (estendido pelos módulos)
    @api.model
    def _secoes(self):
        """[{aba, codigo, titulo, descricao, requer (recurso), avancado, atalhos: [{rotulo, acao}]}]"""
        return []

    @api.model
    def _campos(self):
        """[{secao, chave, alvo ('empresa'|'pdv'), campo, rotulo, ajuda, tipo?, avancado?, requer?, palavras?}]"""
        return []

    # ------------------------------------------------------------------ permissões
    @api.model
    def _pode_editar(self):
        user = self.env.user
        return self.env.is_superuser() or user.has_group("boteco_base.group_gerente")

    @api.model
    def _pdvs(self):
        return self.env["pos.config"].sudo().search([("company_id", "=", self.env.company.id), ("active", "=", True)])

    @api.model
    def _alvos(self):
        """Onde os ajustes moram: {nome: registros}. Grava em TODOS os registros do alvo (ex.: todos os PDVs).
        Módulos acrescentam alvos (ex.: o armazém da cozinha central) com super()."""
        return {"empresa": self.env.company.sudo(), "pdv": self._pdvs()}

    # ------------------------------------------------------------------ leitura
    @api.model
    def _valor(self, campo, registro):
        valor = registro[campo["campo"]]
        tipo = campo["tipo"]
        if tipo == "many2one":
            return valor.id or False
        return valor

    @api.model
    def _campo_completo(self, campo):
        """Preenche tipo, opções e rótulo a partir do campo real do Odoo (o módulo só diz onde ele mora)."""
        modelo = self._alvos().get(campo["alvo"])
        if modelo is None:
            return None
        definicao = modelo._fields.get(campo["campo"])
        if not definicao:
            return None
        info = dict(campo)
        info.setdefault("tipo", definicao.type)
        info.setdefault("rotulo", definicao.string)
        info.setdefault("ajuda", definicao.help or "")
        info.setdefault("avancado", False)
        info.setdefault("requer", False)
        info.setdefault("palavras", "")
        if info["tipo"] not in TIPOS:
            return None
        if definicao.type == "selection":
            opcoes = definicao.selection
            if callable(opcoes):
                opcoes = opcoes(modelo)
            elif isinstance(opcoes, str):
                opcoes = getattr(modelo, opcoes)()
            info["opcoes"] = [[str(k), v] for k, v in opcoes]
        return info

    @api.model
    def ler(self):
        """Tudo que a tela precisa: abas, seções, campos com valor e o estado dos recursos (para esconder o que
        depende de um recurso desligado)."""
        company = self.env.company.sudo()
        alvos = self._alvos()
        pdv = alvos["pdv"][:1]
        recursos = {r["chave"]: r["ligado"] for r in self.env["boteco.recurso"].vitrine()["recursos"]}
        campos = []
        for bruto in self._campos():
            info = self._campo_completo(bruto)
            if not info:
                continue
            registro = alvos.get(info["alvo"])[:1]
            if not registro:
                continue
            info["valor"] = self._valor(info, registro)
            campos.append(info)
        return {
            "abas": ABAS,
            "secoes": self._secoes(),
            "campos": campos,
            "recursos": recursos,
            "pode_editar": self._pode_editar(),
            "tem_pdv": bool(pdv),
            "empresa": company.name,
        }

    # ------------------------------------------------------------------ gravação atômica
    @api.model
    def salvar(self, valores):
        """{chave: valor} -> grava na empresa e em TODOS os PDVs ativos, numa transação só. Devolve ler()."""
        if not self._pode_editar():
            raise UserError(_("Só o dono ou o gerente mudam os ajustes do bar."))
        mapa = {}
        for bruto in self._campos():
            info = self._campo_completo(bruto)
            if info:
                mapa[info["chave"]] = info
        alvos = self._alvos()
        gravar, mudancas = {}, []
        for chave, valor in (valores or {}).items():
            info = mapa.get(chave)
            if not info:
                raise UserError(_("Ajuste desconhecido: %s", chave))
            registros = alvos.get(info["alvo"])
            if not registros:
                raise UserError(_("Não há onde gravar \"%s\" (ex.: nenhum PDV ativo).", info["rotulo"]))
            if info["tipo"] == "integer":
                valor = int(valor or 0)
            elif info["tipo"] in ("float", "monetary"):
                valor = float(valor or 0)
            elif info["tipo"] == "boolean":
                valor = bool(valor)
            elif info["tipo"] in ("char", "text"):
                valor = valor or False
            antigo = registros[:1][info["campo"]]
            if antigo == valor:
                continue
            gravar.setdefault(info["alvo"], {})[info["campo"]] = valor
            mudancas.append((info["rotulo"], antigo, valor))
        for alvo, vals in gravar.items():  # tudo na mesma transação: se um falhar, nada fica pela metade
            alvos[alvo].write(vals)
        for rotulo, antigo, novo in mudancas:
            self.env["boteco.auditoria"].registrar(
                "ajuste", descricao=_("Ajuste: %s", rotulo), valor_antigo=antigo, valor_novo=novo)
        return self.ler()
