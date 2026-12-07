from odoo import api, models, tools

# Menus nativos técnicos que só aparecem em modo desenvolvedor (suporte). O dono configura tudo em "Ajustes do Bar".
MENUS_TECNICOS = ("base.menu_administration", "base.menu_management")


class IrUiMenu(models.Model):
    _inherit = "ir.ui.menu"

    @api.model
    @tools.ormcache("frozenset(self.env.user.groups_id.ids)", "debug")
    def _visible_menu_ids(self, debug=False):
        """Esconde os menus que o perfil do boteco não usa ("uma tela, um trabalho").

        O cache é por conjunto de grupos; como cada perfil tem seu grupo, pessoas de
        perfis diferentes nunca compartilham o mesmo resultado.
        """
        visiveis = super()._visible_menu_ids(debug)
        if not debug and not self.env.user._is_superuser():
            visiveis = self._boteco_sem_menus_tecnicos(visiveis)
        perfil = self.env.user.boteco_perfil_id
        if not perfil or not perfil.menu_ids or self.env.user._is_superuser():
            return visiveis
        raizes = set(perfil.menu_ids.ids)
        menus = self.sudo().browse(visiveis)
        permitidos = set()
        for menu in menus:
            raiz = int((menu.parent_path or str(menu.id)).split("/")[0])
            if raiz in raizes:
                permitidos.add(menu.id)
        return frozenset(permitidos)

    @api.model
    def _boteco_sem_menus_tecnicos(self, visiveis):
        """Tira "Configurações" nativo do Odoo (e tudo abaixo dele) fora do modo desenvolvedor.

        Não mexe em grupos nem apaga nada: em modo desenvolvedor (?debug=1) o suporte continua vendo tudo."""
        raizes = [self.env.ref(x, raise_if_not_found=False) for x in MENUS_TECNICOS]
        bloqueados = {str(m.id) for m in raizes if m}
        if not bloqueados:
            return visiveis
        menus = self.sudo().browse(visiveis)
        return frozenset(m.id for m in menus if not (set((m.parent_path or "").split("/")) & bloqueados))
