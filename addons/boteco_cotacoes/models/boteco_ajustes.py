"""Ajustes do Bar: compras inteligentes e cotações."""

from odoo import api, models

SECOES = [   {   'aba': 'operacao',
        'codigo': 'op_compras',
        'titulo': 'Compras e cotações',
        'descricao': 'Quando um preço vira oportunidade e quanto comprar.',
        'requer': False,
        'atalhos': [   {   'rotulo': 'Integração de cotações (endereço e token)',
                           'acao': 'boteco_cotacoes.action_boteco_cotacoes_config'},
                       {'rotulo': 'Sinônimos de produtos', 'acao': 'boteco_cotacoes.action_boteco_cotacao_sinonimo'}],
        'palavras': 'fornecedor preco radar oportunidade whatsapp'}]

CAMPOS = [   {   'secao': 'op_compras',
        'chave': 'radar_queda',
        'alvo': 'empresa',
        'campo': 'boteco_radar_queda_pct',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'op_compras',
        'chave': 'radar_chave',
        'alvo': 'empresa',
        'campo': 'boteco_radar_so_chave',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'op_compras',
        'chave': 'dias_cobertura',
        'alvo': 'empresa',
        'campo': 'boteco_estoque_dias_cobertura',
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
