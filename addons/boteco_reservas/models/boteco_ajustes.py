"""Ajustes do Bar: reservas e sinal Pix (só com as reservas ligadas)."""

from odoo import api, models

SECOES = [   {   'aba': 'salao_pdv',
        'codigo': 'salao_reservas',
        'titulo': 'Reservas',
        'descricao': 'Página /reservar, tempo de mesa e tolerância.',
        'requer': 'reservas_mesas',
        'atalhos': [{'rotulo': 'Reservas', 'acao': 'boteco_reservas.action_boteco_reservas'}],
        'palavras': 'reservar agenda espera'},
    {   'aba': 'salao_pdv',
        'codigo': 'salao_reserva_sinal',
        'titulo': 'Sinal da reserva (Pix)',
        'descricao': 'Grupos grandes pagam um sinal para segurar a mesa.',
        'requer': 'reserva_sinal',
        'atalhos': [],
        'palavras': 'pix sinal grupo'}]

CAMPOS = [   {   'secao': 'salao_reservas',
        'chave': 'reserva_faixas',
        'alvo': 'empresa',
        'campo': 'boteco_reserva_faixas',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'salao_reservas',
        'chave': 'reserva_max',
        'alvo': 'empresa',
        'campo': 'boteco_reserva_max_pessoas',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'salao_reservas',
        'chave': 'reserva_permanencia',
        'alvo': 'empresa',
        'campo': 'boteco_reserva_permanencia_min',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'salao_reservas',
        'chave': 'reserva_tolerancia',
        'alvo': 'empresa',
        'campo': 'boteco_reserva_tolerancia_min',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'salao_reservas',
        'chave': 'reserva_politica',
        'alvo': 'empresa',
        'campo': 'boteco_reserva_politica',
        'avancado': True,
        'requer': False,
        'palavras': ''},
    {   'secao': 'salao_reserva_sinal',
        'chave': 'sinal_pix',
        'alvo': 'empresa',
        'campo': 'boteco_reserva_pix_chave',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'salao_reserva_sinal',
        'chave': 'sinal_min',
        'alvo': 'empresa',
        'campo': 'boteco_reserva_sinal_min_pessoas',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'salao_reserva_sinal',
        'chave': 'sinal_valor',
        'alvo': 'empresa',
        'campo': 'boteco_reserva_sinal_por_pessoa',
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
