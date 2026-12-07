from odoo.tests import tagged

from .common import BotecoCase


@tagged("post_install", "-at_install", "boteco")
class TestAjustesMenu(BotecoCase):
    """Etapa 1: um só lugar para configurar ("Ajustes do Bar"); "Configurações" nativo só em modo desenvolvedor."""

    def _visiveis(self, usuario, debug=False):
        Menu = self.env["ir.ui.menu"].with_user(usuario)
        Menu.clear_caches() if hasattr(Menu, "clear_caches") else self.env.registry.clear_cache()
        return set(Menu._visible_menu_ids(debug))

    def test_dono_ve_ajustes_e_nao_ve_configuracoes_nativas(self):
        dono = self.env.ref("base.user_admin")
        visiveis = self._visiveis(dono)
        self.assertIn(self.env.ref("boteco_base.menu_boteco_ajustes").id, visiveis)
        self.assertNotIn(self.env.ref("base.menu_administration").id, visiveis)
        self.assertNotIn(self.env.ref("base.menu_management").id, visiveis)

    def test_suporte_em_modo_desenvolvedor_ve_tudo(self):
        dono = self.env.ref("base.user_admin")
        self.assertIn(self.env.ref("base.menu_administration").id, self._visiveis(dono, debug=True))

    def test_gerente_ve_ajustes_garcom_nao(self):
        self.assertIn(self.env.ref("boteco_base.menu_boteco_ajustes").id, self._visiveis(self.gerente))
        self.assertNotIn(self.env.ref("boteco_base.menu_boteco_ajustes").id, self._visiveis(self.garcom))
