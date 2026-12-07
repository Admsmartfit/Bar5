"""Ajustes do Bar, Etapa 4: abas Equipe (pessoas e PIN) e Equipamentos (impressoras, setores, saúde).

Só leitura e atalhos para o que já existe: criar pessoa e PIN usam boteco.implantacao.criar_equipe; teste de
impressora usa boteco.implantacao.testar_impressora; desbloqueio usa res.users.action_boteco_desbloquear_pin.
Módulos acrescentam equipamentos (ex.: tablets) em `_equipamentos_extra()` com super().
"""

from odoo import _, api, models
from odoo.exceptions import UserError


class BotecoAjustes(models.AbstractModel):
    _inherit = "boteco.ajustes"

    @api.model
    def _exigir_dono(self):
        if not (self.env.is_superuser() or self.env.user.has_group("boteco_base.group_dono")):
            raise UserError(_("Só o dono cadastra pessoas e muda PIN e impressoras."))

    # ------------------------------------------------------------------ aba Equipe
    @api.model
    def equipe(self):
        Tentativa = self.env["boteco.pin.tentativa"].sudo()
        pessoas = self.env["res.users"].sudo().search(
            [("share", "=", False), ("active", "=", True), ("boteco_perfil_id", "!=", False)], order="name")
        perfis = self.env["boteco.perfil"].sudo().search([], order="sequence")
        return {
            "pessoas": [{
                "id": u.id, "nome": u.name, "login": u.login,
                "perfil": u.boteco_perfil_id.name, "perfil_codigo": u.boteco_perfil_id.codigo or "",
                "tem_pin": bool(u.boteco_tem_pin),
                "bloqueado": bool(Tentativa._bloqueado(u.id, "login")),
                "entra_por_pin": bool(u.boteco_perfil_id.permite_login_pin),
            } for u in pessoas],
            "perfis": [{"codigo": p.codigo, "nome": p.name} for p in perfis if p.codigo],
            "pode_editar": self.env.is_superuser() or self.env.user.has_group("boteco_base.group_dono"),
        }

    @api.model
    def nova_pessoa(self, nome, perfil, pin):
        self._exigir_dono()
        r = self.env["boteco.implantacao"].criar_equipe([{"nome": nome, "perfil": perfil, "pin": pin}])
        if r.get("erros"):
            raise UserError(r["erros"][0]["erro"])
        return self.equipe()

    @api.model
    def trocar_pin(self, user_id, pin):
        self._exigir_dono()
        pessoa = self.env["res.users"].sudo().browse(int(user_id)).exists()
        if not pessoa:
            raise UserError(_("Pessoa não encontrada."))
        pessoa._boteco_definir_pin(str(pin or ""))
        return self.equipe()

    @api.model
    def desbloquear(self, user_id):
        if not self._pode_editar():
            raise UserError(_("Só o dono ou o gerente desbloqueiam."))
        pessoa = self.env["res.users"].sudo().browse(int(user_id)).exists()
        if pessoa:
            pessoa.action_boteco_desbloquear_pin()
        return self.equipe()

    # ------------------------------------------------------------------ aba Equipamentos
    @api.model
    def _equipamentos_extra(self):
        """{"dispositivos": {...}} etc. — módulos acrescentam."""
        return {}

    @api.model
    def equipamentos(self):
        company = self.env.company
        setores = self.env["boteco.setor"].sudo().search([("company_id", "in", [company.id, False])])

        def impressora(imp):
            return {"id": imp.id, "nome": imp.name, "ip": imp.ip, "porta": imp.porta, "estado": imp.estado or "",
                    "erro": imp.ultimo_erro or ""} if imp else False

        com_setor = setores.impressora_id
        soltas = self.env["boteco.impressora"].sudo().search([("id", "not in", com_setor.ids)])
        saude = []
        try:
            for item in self.env["boteco.saude"].sudo().verificar()["itens"]:
                saude.append({"nome": item.get("nome") or item.get("titulo") or "", "estado": item.get("estado"),
                              "detalhe": item.get("detalhe") or item.get("mensagem") or ""})
        except Exception:  # noqa: BLE001 — o resumo de saúde nunca derruba a tela
            saude = []
        return {
            "setores": [{"id": s.id, "nome": s.name, "impressora": impressora(s.impressora_id)} for s in setores],
            "soltas": [impressora(i) for i in soltas],
            "saude": saude,
            "pode_editar": self.env.is_superuser() or self.env.user.has_group("boteco_base.group_dono"),
            **self._equipamentos_extra(),
        }

    @api.model
    def salvar_impressora(self, setor_id, ip):
        self._exigir_dono()
        self.env["boteco.implantacao"].salvar_impressora(setor_id, ip)
        return self.equipamentos()

    @api.model
    def testar_impressora(self, impressora_id):
        self._exigir_dono()
        return {"teste": self.env["boteco.implantacao"].testar_impressora(impressora_id),
                "equipamentos": self.equipamentos()}
