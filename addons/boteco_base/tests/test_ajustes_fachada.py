from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import BotecoCase


@tagged("post_install", "-at_install", "boteco")
class TestAjustesFachada(BotecoCase):
    """Etapa 3: a fachada grava na empresa e em TODOS os PDVs ativos, com permissão e auditoria."""

    def setUp(self):
        super().setUp()
        self.Aj = self.env["boteco.ajustes"]

    def _campo(self, dados, chave):
        return next((c for c in dados["campos"] if c["chave"] == chave), None)

    def test_ler_traz_campos_da_empresa(self):
        dados = self.Aj.ler()
        c = self._campo(dados, "hora_virada")
        self.assertIsNotNone(c)
        self.assertEqual(c["valor"], self.env.company.boteco_hora_virada)
        self.assertTrue(any(s["aba"] == "negocio" for s in dados["secoes"]))

    def test_salvar_grava_empresa_e_auditoria(self):
        self.Aj.salvar({"hora_virada": 5.5, "rede_clientes": "192.168.20.0/24"})
        self.assertEqual(self.env.company.boteco_hora_virada, 5.5)
        self.assertEqual(self.env.company.boteco_rede_clientes, "192.168.20.0/24")
        self.assertTrue(self.env["boteco.auditoria"].search([("acao", "=", "ajuste")]))

    def test_salvar_grava_em_todos_os_pdvs(self):
        if "boteco_taxa_servico_pct" not in self.env["pos.config"]._fields:
            self.skipTest("boteco_pos não instalado")
        pdvs = self.env["pos.config"].search([("company_id", "=", self.env.company.id), ("active", "=", True)])
        while len(pdvs) < 2:
            pdvs |= self.env["pos.config"].create({"name": "PDV de teste %s" % len(pdvs), "company_id": self.env.company.id})
        self.Aj.salvar({"taxa_pct": 12.0})
        self.assertEqual(set(pdvs.mapped("boteco_taxa_servico_pct")), {12.0})

    def test_ajuste_desconhecido_e_permissao(self):
        with self.assertRaises(UserError):
            self.Aj.salvar({"nao_existe": 1})
        with self.assertRaises(UserError):
            self.Aj.with_user(self.garcom).salvar({"hora_virada": 4})

    def test_toda_secao_e_campo_validos(self):
        dados = self.Aj.ler()
        abas = {a["codigo"] for a in dados["abas"]}
        secoes = {s["codigo"] for s in dados["secoes"]}
        self.assertTrue(all(s["aba"] in abas for s in dados["secoes"]))
        self.assertTrue(all(c["secao"] in secoes for c in dados["campos"]))
        for s in dados["secoes"]:
            for atalho in s["atalhos"]:
                self.assertTrue(self.env.ref(atalho["acao"], raise_if_not_found=False), atalho["acao"])
