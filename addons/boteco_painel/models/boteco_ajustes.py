"""Ajustes do Bar: metas do painel, rateio da taxa e capacidade da cozinha central."""

from odoo import api, models

SECOES = [   {   'aba': 'negocio',
        'codigo': 'negocio_metas',
        'titulo': 'Metas do painel',
        'descricao': 'Aparecem como barras de progresso no Painel do dono.',
        'requer': False,
        'atalhos': [],
        'palavras': 'meta objetivo clientes'},
    {   'aba': 'salao_pdv',
        'codigo': 'salao_rateio',
        'titulo': 'Rateio da taxa de serviço',
        'descricao': 'Como os 10% são divididos.',
        'requer': 'financeiro_pix_rateio',
        'atalhos': [],
        'palavras': 'gorjeta dividir garcom cozinha'},
    {   'aba': 'operacao',
        'codigo': 'op_cozinha_central',
        'titulo': 'Cozinha central',
        'descricao': 'Quanto a cozinha produz e quanto cabe no freezer.',
        'requer': 'capacidade_finita_congelados',
        'atalhos': [{'rotulo': 'Plano de produção', 'acao': 'boteco_cozinha_central.action_boteco_plano_producao'}],
        'palavras': 'producao congelados freezer capacidade'},
    {   'aba': 'operacao',
        'codigo': 'op_b2b',
        'titulo': 'Venda para outros bares (B2B)',
        'descricao': 'Metas e contratos de assessoria.',
        'requer': 'vendas_b2b',
        'atalhos': [{'rotulo': 'Contratos de assessoria', 'acao': 'boteco_b2b.action_boteco_contrato'}],
        'palavras': 'bares atacado assessoria'}]

CAMPOS = [   {   'secao': 'negocio_metas',
        'chave': 'meta_clientes',
        'alvo': 'empresa',
        'campo': 'boteco_meta_clientes_noite',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'salao_rateio',
        'chave': 'rateio_garcom',
        'alvo': 'empresa',
        'campo': 'boteco_rateio_garcom_pct',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'salao_rateio',
        'chave': 'rateio_producao',
        'alvo': 'empresa',
        'campo': 'boteco_rateio_producao_pct',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'salao_rateio',
        'chave': 'rateio_casa',
        'alvo': 'empresa',
        'campo': 'boteco_rateio_casa_pct',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'op_cozinha_central',
        'chave': 'cc_producao',
        'alvo': 'cozinha',
        'campo': 'boteco_capacidade_prod_diaria_kg',
        'avancado': False,
        'requer': False,
        'palavras': '',
        'rotulo': 'Produção máxima por dia (kg)',
        'ajuda': ''},
    {   'secao': 'op_cozinha_central',
        'chave': 'cc_freezer',
        'alvo': 'cozinha',
        'campo': 'boteco_capacidade_freezer_litros',
        'avancado': False,
        'requer': False,
        'palavras': '',
        'rotulo': 'Espaço no freezer (litros)',
        'ajuda': ''},
    {   'secao': 'op_b2b',
        'chave': 'meta_kg_b2b',
        'alvo': 'empresa',
        'campo': 'boteco_meta_kg_b2b_mes',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'op_b2b',
        'chave': 'meta_bares',
        'alvo': 'empresa',
        'campo': 'boteco_meta_bares_assessoria',
        'avancado': False,
        'requer': False,
        'palavras': ''}]


class BotecoAjustes(models.AbstractModel):
    _inherit = "boteco.ajustes"

    @api.model
    def _secoes(self):
        return super()._secoes() + SECOES

    @api.model
    def _campos(self):
        return super()._campos() + CAMPOS

    @api.model
    def _alvos(self):
        alvos = super()._alvos()
        alvos["cozinha"] = self.env["stock.warehouse"].sudo().search(
            [("company_id", "=", self.env.company.id), ("boteco_tipo_unidade", "=", "cozinha_central")])
        return alvos
