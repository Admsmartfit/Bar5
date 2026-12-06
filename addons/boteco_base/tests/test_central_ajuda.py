from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install", "boteco")
class TestCentralAjuda(TransactionCase):
    """Central de ajuda: visualizações, atalhos (chips), pergunta ao assistente e Primeiros passos no índice."""

    def setUp(self):
        super().setUp()
        self.A = self.env["boteco.ajuda.artigo"]
        self.artigo = self.A.create({"codigo": "teste_central", "titulo": "Fechar o caixa de teste",
                                     "resumo": "No fim da noite", "sinonimos": "sangria"})

    def test_visualizar_conta(self):
        self.A.visualizar(self.artigo.id)
        self.A.visualizar(self.artigo.id)
        self.assertEqual(self.artigo.visualizacoes, 2)

    def test_chips_vem_das_buscas_que_acharam(self):
        Busca = self.env["boteco.ajuda.busca"]
        for _i in range(3):
            Busca.create({"termo": "Sangria", "achou": True})
        Busca.create({"termo": "nada a ver", "achou": False})
        chips = self.A.indice()["chips"]
        self.assertEqual(chips[0], "sangria")
        self.assertNotIn("nada a ver", chips)

    def test_perguntar_vai_para_a_fila_do_dono(self):
        self.assertTrue(self.A.perguntar("Como divido a conta entre 3 cartões?", "pos.order", "dividir conta"))
        pergunta = self.env["boteco.ajuda.busca"].search([("pergunta", "=", True)], limit=1)
        self.assertEqual(pergunta.tela, "pos.order")
        self.assertIn("3 cartões", pergunta.detalhe)
        donos = self.env.ref("boteco_base.group_dono").users.filtered(lambda u: not u.share and u.active)
        if donos:
            self.assertTrue(pergunta.activity_ids)

    def test_indice_tem_indicador_de_implantacao(self):
        self.assertIn("implantacao", self.A.indice())
