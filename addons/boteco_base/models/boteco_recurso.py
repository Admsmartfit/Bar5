"""Vitrine de Recursos: catálogo dos recursos do Boteco e o liga/desliga.

O catálogo NÃO é código do Odoo: cada módulo boteco_* traz um `recursos.json` (nome, categoria, para que serve,
dependências, desde quando existe). O estado (ligado/desligado) é a chave `boteco_flag_<chave>` da empresa.
Assim, um sistema próprio no futuro lê os mesmos arquivos e as mesmas chaves; e um recurso novo que chega pelo
GitHub ("Atualizar sistema") aparece sozinho na vitrine, desligado e com o selo NOVO.
"""

import json
import logging
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.modules.module import get_module_path

_logger = logging.getLogger(__name__)

DIAS_NOVO = 30
ORDEM_CATEGORIAS = ["Salão e pedidos", "Cozinha e bar", "Clientes", "Compras", "Produção e venda a bares",
                    "Equipe", "Financeiro e caixa", "Sistema"]


class BotecoRecurso(models.AbstractModel):
    _name = "boteco.recurso"
    _description = "Vitrine de Recursos"

    # ------------------------------------------------------------------ catálogo
    @api.model
    def _catalogo(self):
        """Junta os recursos.json dos módulos boteco_* instalados. {chave: item}."""
        modulos = self.env["ir.module.module"].sudo().search([("state", "=", "installed"), ("name", "=like", "boteco_%")])
        catalogo = {}
        for modulo in modulos.sorted("name"):
            pasta = get_module_path(modulo.name, display_warning=False)
            if not pasta:
                continue
            try:
                with open("%s/recursos.json" % pasta, encoding="utf-8") as arquivo:
                    dados = json.load(arquivo)
            except FileNotFoundError:
                continue
            except (OSError, ValueError):
                _logger.warning("recursos.json inválido em %s", modulo.name, exc_info=True)
                continue
            for item in dados.get("recursos", []):
                chave = item.get("chave")
                if chave and "boteco_flag_%s" % chave in self.env["res.company"]._fields:
                    catalogo[chave] = dict(item, modulo=modulo.name)
        return catalogo

    @api.model
    def _exigir_dono(self):
        if not (self.env.is_superuser() or self.env.user.has_group("boteco_base.group_dono")):
            raise UserError(_("Só o dono liga e desliga recursos."))

    @api.model
    def vitrine(self):
        """Dados da tela: categorias e recursos com o estado atual."""
        company = self.env.company.sudo()
        catalogo = self._catalogo()
        hoje = fields.Date.context_today(self)
        recursos = []
        for chave, item in catalogo.items():
            try:
                desde = fields.Date.to_date(item.get("desde"))
            except ValueError:
                desde = None
            recursos.append({
                "chave": chave,
                "nome": item.get("nome") or chave,
                "categoria": item.get("categoria") or "Sistema",
                "quem_usa": item.get("quem_usa") or "",
                "para_que_serve": item.get("para_que_serve") or "",
                "ao_ligar": item.get("ao_ligar") or "",
                "depende": [catalogo[d]["nome"] for d in item.get("depende", []) if d in catalogo],
                "depende_chaves": [d for d in item.get("depende", []) if d in catalogo],
                "ajuda": item.get("ajuda") or "",
                "em_breve": bool(item.get("em_breve")),
                "novo": bool(desde and desde >= hoje - timedelta(days=DIAS_NOVO)),
                "ligado": bool(company["boteco_flag_%s" % chave]),
            })
        recursos.sort(key=lambda r: (not r["novo"], r["em_breve"], r["nome"]))
        categorias = [c for c in ORDEM_CATEGORIAS if any(r["categoria"] == c for r in recursos)]
        categorias += sorted({r["categoria"] for r in recursos} - set(categorias))
        return {
            "categorias": categorias,
            "recursos": recursos,
            "ligados": sum(1 for r in recursos if r["ligado"]),
            "total": len(recursos),
            "pode_mudar": self.env.user.has_group("boteco_base.group_dono"),
        }

    # ------------------------------------------------------------------ liga / desliga
    @api.model
    def alternar(self, chave, ligar):
        """Liga ou desliga um recurso. Ligar liga junto o que ele precisa; desligar desliga junto o que depende dele.

        Devolve {"vitrine": ..., "aviso": texto}."""
        self._exigir_dono()
        catalogo = self._catalogo()
        if chave not in catalogo:
            raise UserError(_("Recurso desconhecido: %s", chave))
        item = catalogo[chave]
        if ligar and item.get("em_breve"):
            raise UserError(_("\"%s\" ainda está em construção.", item.get("nome")))
        company = self.env.company.sudo()
        mudar = {chave: bool(ligar)}
        if ligar:
            pendentes = list(item.get("depende", []))
            while pendentes:
                dep = pendentes.pop()
                if dep in catalogo and dep not in mudar and not company["boteco_flag_%s" % dep]:
                    mudar[dep] = True
                    pendentes += catalogo[dep].get("depende", [])
        else:
            pendentes = [chave]
            while pendentes:
                atual = pendentes.pop()
                for outra, dados in catalogo.items():
                    if atual in dados.get("depende", []) and outra not in mudar and company["boteco_flag_%s" % outra]:
                        mudar[outra] = False
                        pendentes.append(outra)
        company.write({"boteco_flag_%s" % c: v for c, v in mudar.items()})
        nomes_extra = [catalogo[c]["nome"] for c in mudar if c != chave]
        for c, valor in mudar.items():
            self.env["boteco.auditoria"].registrar(
                "recurso", descricao=_("%(acao)s: %(nome)s", acao=_("Ligou") if valor else _("Desligou"),
                                       nome=catalogo[c].get("nome")),
                valor_antigo="ligado" if not valor else "desligado", valor_novo="ligado" if valor else "desligado")
        aviso = (_("Ligado: %s.", item.get("nome")) if ligar else _("Desligado: %s.", item.get("nome")))
        if nomes_extra:
            aviso += " " + (_("Ligado junto: %s.") if ligar else _("Desligado junto: %s.")) % ", ".join(nomes_extra)
        return {"vitrine": self.vitrine(), "aviso": aviso}
