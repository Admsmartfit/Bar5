# pyright: reportUndefinedVariable=false
# Simulação completa do Boteco (odoo shell): roda DEPOIS do dados_exemplo.py e deixa o sistema "em uso"
# para testar tudo: empresa, rede, impressoras, mesas, pagamentos, todos os recursos ligados, fornecedores,
# cotações, compras recebidas, estoque, clientes, reservas, fidelidade e 14 dias de vendas.
#
#   bash scripts/simular.sh          (roda dados_exemplo.py + este arquivo)
#
# Idempotente (procura antes de criar). Cada parte roda separada: se uma falhar, as outras continuam.
# NÃO rode no banco de produção depois da inauguração: as vendas simuladas entram no faturamento.
import datetime as dt
import random
import traceback

from odoo import Command, fields

random.seed(42)
company = env.company
hoje = fields.Date.context_today(env["res.partner"])
agora = fields.Datetime.now()
resumo = []


def log(msg):
    print("[simulação] " + msg, flush=True)


def parte(nome):
    """Decorador: roda a parte num savepoint; erro vira aviso e a simulação segue."""
    def deco(fn):
        try:
            with env.cr.savepoint():
                r = fn()
            resumo.append("OK    %s%s" % (nome, (" — %s" % r) if r else ""))
        except Exception as erro:  # noqa: BLE001
            resumo.append("FALHOU %s — %s" % (nome, str(erro).splitlines()[0][:150]))
            traceback.print_exc()
        return fn
    return deco


def ref(xmlid):
    return env.ref(xmlid, raise_if_not_found=False)


def tem(modelo, campo=None):
    return modelo in env and (campo is None or campo in env[modelo]._fields)


Produto = env["product.template"]
PP = env["product.product"]
Parceiro = env["res.partner"]
config = env["pos.config"].search([("module_pos_restaurant", "=", True)], limit=1)


# ---------------------------------------------------------------- empresa
@parte("Empresa (CNPJ, endereço, telefone)")
def _():
    es = env["res.country.state"].search([("code", "=", "ES"), ("country_id.code", "=", "BR")], limit=1)
    vals = {"name": "Boteco Raiz", "vat": "23620822000170", "street": "Av. Beira Mar, 1200", "street2": "Praia do Canto",
            "zip": "29055000", "city": "Vitória", "state_id": es.id, "country_id": ref("base.br").id,
            "phone": "(27) 98801-0899", "email": "contato@botecoraiz.exemplo"}
    if tem("res.company", "boteco_razao_social"):
        vals["boteco_razao_social"] = "Boteco Raiz Bar e Restaurante Ltda"
    company.write(vals)
    company.partner_id.tz = "America/Sao_Paulo"
    return company.name


@parte("Rede (Wi-Fi dos clientes e do sistema)")
def _():
    company.write({"boteco_rede_clientes": "192.168.20.0/24", "boteco_rede_sistema": "192.168.15.0/24"})


# ---------------------------------------------------------------- recursos
@parte("Central de Recursos: tudo ligado")
def _():
    flags = {nome: True for nome, campo in company._fields.items()
             if nome.startswith("boteco_flag_") and campo.type == "boolean"}
    # Estes ficam como na instalação real
    for nome in ("boteco_flag_assistente_implantacao", "boteco_flag_salao_juncao_mesas",
                 "boteco_flag_tablet_chamada_qualificada", "boteco_flag_delivery_roteirizacao_motoboy",
                 "boteco_flag_crm_whatsapp_ia", "boteco_flag_financeiro_pix_rateio", "boteco_flag_portaria_validador_saida"):
        flags.pop(nome, None)
    company.write(flags)
    return "%s recursos" % len(flags)


# ---------------------------------------------------------------- impressoras (simuladas)
@parte("Impressoras do Bar e da Chapa")
def _():
    Imp = env["boteco.impressora"]
    n = 0
    for i, setor in enumerate(env["boteco.setor"].search([("company_id", "in", [company.id, False])])):
        ip = "192.168.15.%s" % (50 + i)
        imp = Imp.search([("ip", "=", ip)], limit=1) or Imp.create(
            {"name": "Impressora %s" % setor.name, "ip": ip, "linguagem": "escpos"})
        imp.write({"estado": "ok"})  # simulação: sem impressora física, marca o teste como feito
        setor.impressora_id = imp
        n += 1
    return "%s setores" % n


# ---------------------------------------------------------------- salão
@parte("Salão: 3 ambientes e 24 mesas")
def _():
    if not config:
        return "sem PDV de restaurante"
    Planta = env["restaurant.floor"]
    Mesa = env["restaurant.table"]
    total = 0
    for nome, qtd, lugares in (("Salão", 12, 4), ("Varanda", 8, 4), ("Balcão", 4, 2)):
        planta = Planta.search([("name", "=", nome), ("pos_config_ids", "in", config.id)], limit=1) or Planta.create(
            {"name": nome, "pos_config_ids": [Command.link(config.id)]})
        existentes = len(planta.table_ids)
        for i in range(existentes, qtd):
            Mesa.create({"floor_id": planta.id, "table_number": len(Mesa.search([])) + 1, "seats": lugares,
                         "position_h": 40 + (i % 6) * 120, "position_v": 40 + (i // 6) * 120,
                         "width": 90, "height": 90, "shape": "square"})
        total += qtd
    return "%s mesas" % total


# ---------------------------------------------------------------- pagamentos
@parte("Formas de pagamento (dinheiro, Pix, crédito, débito)")
def _():
    if not config:
        return "sem PDV"
    Metodo = env["pos.payment.method"]
    diario = env["account.journal"].search([("type", "=", "bank"), ("company_id", "=", company.id)], limit=1)
    criados = []
    for nome in ("Pix", "Cartão de crédito", "Cartão de débito"):
        m = Metodo.search([("name", "=", nome)], limit=1)
        if not m:
            vals = {"name": nome, "company_id": company.id}
            if diario:
                vals["journal_id"] = diario.id
            m = Metodo.create(vals)
        criados.append(m)
    novos = [m for m in criados if m not in config.payment_method_ids]
    if novos and not env["pos.session"].search_count([("config_id", "=", config.id), ("state", "!=", "closed")]):
        config.write({"payment_method_ids": [Command.link(m.id) for m in novos]})
    elif novos:
        return "caixa aberto: feche o caixa e rode de novo para ligar Pix e cartões"
    return ", ".join(config.payment_method_ids.mapped("name"))


# ---------------------------------------------------------------- happy hour
@parte("Happy hour (seg a sex, 17h às 19h)")
def _():
    if not tem("boteco.happy.hour"):
        return "módulo sem happy hour"
    HH = env["boteco.happy.hour"]
    if HH.search_count([]):
        return "já existia"
    campos = HH._fields
    vals = {"name": "Happy hour"} if "name" in campos else {}
    for c, v in (("hora_inicio", 17.0), ("hora_fim", 19.0), ("ativo", True), ("active", True)):
        if c in campos:
            vals[c] = v
    HH.create(vals)


# ---------------------------------------------------------------- fornecedores
FORNECEDORES = [
    # nome, id no serviço de cotações, celular (WhatsApp), cidade
    ("Atacadão Vitória", "atacadao", "(27) 99811-2001", "Vitória"),
    ("SempreTem Superatacado", "sempretem", "(28) 99922-3002", "Cachoeiro de Itapemirim"),
    ("Supermercados Perim", "perim", "(28) 99933-4003", "Cachoeiro de Itapemirim"),
    ("Casagrande Supermercados", "casagrande", "(28) 99944-5004", "Cachoeiro de Itapemirim"),
    ("Frigo Lima", "frigolima", "(28) 99955-6005", "Cachoeiro de Itapemirim"),
    ("Distribuidora de Bebidas Capixaba", "bebidas_capixaba", "(27) 99966-7006", "Serra"),
    ("Hortifruti Bom Preço", "hortifruti", "(27) 99977-8007", "Cariacica"),
]
fornecedores = {}


@parte("Fornecedores com WhatsApp e ID de cotação")
def _():
    for nome, ident, cel, cidade in FORNECEDORES:
        p = Parceiro.search([("name", "=", nome)], limit=1)
        vals = {"name": nome, "is_company": True, "supplier_rank": 1, "mobile": cel, "phone": cel, "city": cidade}
        if tem("res.partner", "boteco_id_externo"):
            outro = Parceiro.search([("boteco_id_externo", "=", ident), ("id", "!=", p.id)], limit=1)
            if not outro:
                vals["boteco_id_externo"] = ident
                vals["boteco_cotacao_confiavel"] = True
        if p:
            p.write(vals)
        else:
            p = Parceiro.create(vals)
        fornecedores[ident] = p
    return "%s fornecedores" % len(fornecedores)


# ---------------------------------------------------------------- insumos e fichas técnicas
un = ref("uom.product_uom_unit")
kg = ref("uom.product_uom_kgm")
lt = ref("uom.product_uom_litre")
INSUMOS = [
    # nome, código, unidade, custo, estoque inicial, mín, máx, fornecedor, chave
    ("Chope Pilsen (barril 50 L)", "CHOPE-L", lt, 12.0, 100, 50, 200, "bebidas_capixaba", True),
    ("Cerveja long neck", "LN-355", un, 4.80, 96, 48, 240, "atacadao", True),
    ("Cerveja 600 ml (garrafa)", "CERV-600", un, 7.50, 72, 48, 192, "atacadao", True),
    ("Refrigerante lata 350 ml", "REFRI-LT", un, 2.60, 96, 48, 192, "atacadao", False),
    ("Água mineral 500 ml", "AGUA-500", un, 1.20, 120, 48, 240, "sempretem", False),
    ("Cachaça (litro)", "CACHACA", lt, 18.0, 6, 3, 12, "perim", False),
    ("Gin (litro)", "GIN", lt, 75.0, 4, 2, 8, "bebidas_capixaba", False),
    ("Limão tahiti", "LIMAO", kg, 6.0, 8, 4, 20, "hortifruti", False),
    ("Açúcar", "ACUCAR", kg, 4.5, 10, 5, 25, "perim", False),
    ("Batata congelada palito", "BATATA-CG", kg, 14.0, 20, 10, 50, "sempretem", True),
    ("Óleo de soja", "OLEO", lt, 8.5, 18, 9, 36, "casagrande", False),
    ("Calabresa", "CALABRESA", kg, 24.0, 8, 4, 20, "frigolima", True),
    ("Cebola", "CEB", kg, 4.0, 10, 5, 25, "hortifruti", False),
    ("Picanha", "PICANHA", kg, 79.0, 6, 3, 15, "frigolima", True),
    ("Pão de hambúrguer", "PAO-HB", un, 1.80, 40, 20, 100, "casagrande", False),
    ("Carne moída (blend)", "BLEND", kg, 38.0, 6, 3, 15, "frigolima", False),
    ("Torresmo (barriga suína)", "BARRIGA", kg, 26.0, 8, 4, 20, "frigolima", False),
]
insumos = {}


@parte("Insumos com estoque, mínimo/máximo e preço do fornecedor")
def _():
    for nome, codigo, uom, custo, qtd, minimo, maximo, forn, chave in INSUMOS:
        p = PP.search([("default_code", "=", codigo)], limit=1)
        vals = {"name": nome, "default_code": codigo, "is_storable": True, "purchase_ok": True, "sale_ok": False,
                "uom_id": uom.id, "uom_po_id": uom.id, "standard_price": custo}
        if tem("product.template", "boteco_insumo_chave"):
            vals["boteco_insumo_chave"] = chave
        if p:
            p.write({k: v for k, v in vals.items() if k not in ("uom_id", "uom_po_id")})
        else:
            p = PP.create(vals)
        insumos[codigo] = p
        if forn in fornecedores and not env["product.supplierinfo"].search_count(
                [("product_tmpl_id", "=", p.product_tmpl_id.id), ("partner_id", "=", fornecedores[forn].id)]):
            env["product.supplierinfo"].create({"product_tmpl_id": p.product_tmpl_id.id, "partner_id": fornecedores[forn].id,
                                                "price": custo})
        if not env["stock.warehouse.orderpoint"].search_count([("product_id", "=", p.id)]):
            env["stock.warehouse.orderpoint"].create({"product_id": p.id, "product_min_qty": minimo, "product_max_qty": maximo})
        if p.qty_available < qtd:
            local = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1).lot_stock_id
            env["stock.quant"]._update_available_quantity(p, local, qtd - p.qty_available)
    return "%s insumos" % len(insumos)


FICHAS = {
    # item do cardápio: [(insumo, quantidade por porção)]
    "Chope Pilsen 300 ml": [("CHOPE-L", 0.3)],
    "Chope Pilsen 500 ml": [("CHOPE-L", 0.5)],
    "Long neck": [("LN-355", 1)],
    "Cerveja 600 ml": [("CERV-600", 1)],
    "Refrigerante lata": [("REFRI-LT", 1)],
    "Água sem gás": [("AGUA-500", 1)],
    "Caipirinha de limão": [("CACHACA", 0.06), ("LIMAO", 0.12), ("ACUCAR", 0.03)],
    "Gin tônica": [("GIN", 0.05), ("LIMAO", 0.02)],
    "Batata frita": [("BATATA-CG", 0.4), ("OLEO", 0.05)],
    "Calabresa acebolada": [("CALABRESA", 0.4), ("CEB", 0.15), ("OLEO", 0.02)],
    "Torresmo": [("BARRIGA", 0.5), ("OLEO", 0.05)],
    "Picanha na chapa (serve 2)": [("PICANHA", 0.5), ("CEB", 0.1)],
    "Hambúrguer artesanal": [("PAO-HB", 1), ("BLEND", 0.18), ("CEB", 0.03)],
}


@parte("Fichas técnicas (baixa de insumo na venda)")
def _():
    n = 0
    for item, linhas in FICHAS.items():
        tmpl = Produto.search([("name", "=", item)], limit=1)
        if not tmpl or env["mrp.bom"].search_count([("product_tmpl_id", "=", tmpl.id)]):
            continue
        env["mrp.bom"].create({"product_tmpl_id": tmpl.id, "type": "phantom", "product_qty": 1, "bom_line_ids": [
            Command.create({"product_id": insumos[c].id, "product_qty": q}) for c, q in linhas if c in insumos]})
        n += 1
    return "%s fichas novas" % n


# ---------------------------------------------------------------- compras (3 por insumo chave, recebidas)
@parte("Compras confirmadas e recebidas (base do preço médio)")
def _():
    if env["purchase.order"].search_count([("origin", "=", "SIMULAÇÃO")]):
        return "já existiam"
    n = 0
    for nome, codigo, _u, custo, _q, _mi, _ma, forn, chave in INSUMOS:
        if not chave or forn not in fornecedores:
            continue
        for semanas in (6, 4, 2):
            pedido = env["purchase.order"].create({
                "partner_id": fornecedores[forn].id, "origin": "SIMULAÇÃO",
                "date_order": agora - dt.timedelta(weeks=semanas),
                "order_line": [Command.create({"product_id": insumos[codigo].id, "product_qty": 24,
                                               "price_unit": round(custo * random.uniform(0.95, 1.08), 2)})]})
            pedido.button_confirm()
            for picking in pedido.picking_ids:
                for move in picking.move_ids:
                    move.quantity = move.product_uom_qty
                picking.button_validate()
            n += 1
    return "%s pedidos" % n


@parte("Pedido de cotação em aberto (para a API atualizar o preço)")
def _():
    if env["purchase.order"].search_count([("origin", "=", "SIMULAÇÃO-RFQ")]):
        return "já existia"
    env["purchase.order"].create({"partner_id": fornecedores["atacadao"].id, "origin": "SIMULAÇÃO-RFQ", "order_line": [
        Command.create({"product_id": insumos["CERV-600"].id, "product_qty": 96, "price_unit": 7.50}),
        Command.create({"product_id": insumos["LN-355"].id, "product_qty": 120, "price_unit": 4.80})]})


# ---------------------------------------------------------------- cotações pela API (como o n8n manda)
@parte("Cotações recebidas pela API (radar, revisão e oportunidade)")
def _():
    if not tem("boteco.cotacoes"):
        return "módulo de cotações não instalado"
    r = env["boteco.cotacoes"].receber({"cotacoes": [
        {"id_fornecedor": "atacadao", "id_produto_interno": "CERV-600", "unidade_medida": "cx", "quantidade_embalagem": 24,
         "preco_cotado": 158.40, "descricao": "Cerveja 600 ml cx c/24", "condicao_promocional": "acima de 5 cx",
         "link_comprovante": "https://exemplo.com/encarte-atacadao.jpg", "referencia": "whatsapp:simulacao-1"},
        {"telefone_origem": "5528999556005", "id_produto_interno": "PICANHA", "unidade_medida": "kg", "preco_cotado": 64.90,
         "descricao": "Picanha resfriada kg", "condicao_promocional": "só sexta e sábado"},
        {"id_fornecedor": "hortifruti", "produto_nome_bruto": "Limão Taiti Graúdo", "unidade_medida": "kg", "preco_cotado": 4.99},
        {"id_fornecedor": "sempretem", "produto_nome_bruto": "Batata Palito Pré-Frita 2kg", "unidade_medida": "pct",
         "quantidade_embalagem": 2, "preco_cotado": 25.90},
        {"id_fornecedor": "perim", "id_produto_interno": "ACUCAR", "unidade_medida": "kg", "preco_cotado": 4.39},
    ]})
    return ", ".join(x["status"] for x in r)


# ---------------------------------------------------------------- clientes
CLIENTES = [
    ("Marina Souza", "(27) 99123-4501", 1), ("Rafael Lima", "(27) 99123-4502", 6), ("Juliana Rocha", "(27) 99123-4503", 12),
    ("Pedro Alves", "(27) 99123-4504", 3), ("Camila Torres", "(27) 99123-4505", 8), ("Lucas Martins", "(27) 99123-4506", 4),
    ("Fernanda Dias", "(27) 99123-4507", 11), ("Thiago Nunes", "(27) 99123-4508", 7), ("Beatriz Melo", "(27) 99123-4509", 2),
    ("Gustavo Reis", "(27) 99123-4510", 9),
]
clientes = []


@parte("Clientes (com celular e aniversário)")
def _():
    for nome, cel, mes in CLIENTES:
        p = Parceiro.search([("name", "=", nome)], limit=1)
        vals = {"name": nome, "mobile": cel, "phone": cel, "customer_rank": 1, "city": "Vitória"}
        if tem("res.partner", "birthdate_date"):
            vals["birthdate_date"] = dt.date(1990, mes, 15)
        if p:
            p.write(vals)
        else:
            p = Parceiro.create(vals)
        clientes.append(p)
    return "%s clientes" % len(clientes)


# ---------------------------------------------------------------- reservas e fila
@parte("Reservas (hoje e próximos dias) e fila de espera")
def _():
    if not tem("boteco.reserva"):
        return "módulo de reservas não instalado"
    Reserva = env["boteco.reserva"]
    if Reserva.search_count([("observacao", "like", "[simulação]")]):
        return "já existiam"
    mesas = env["restaurant.table"].search([("seats", ">=", 4)], limit=6)
    base = dt.datetime.combine(hoje, dt.time(22, 0))  # 19h em Brasília (UTC-3)
    for i, cli in enumerate(clientes[:6]):
        Reserva.create({"cliente_nome": cli.name, "celular": cli.mobile, "partner_id": cli.id, "pessoas": 2 + i % 5,
                        "data_hora": base + dt.timedelta(days=i // 2, minutes=30 * (i % 2)),
                        "mesa_ids": [Command.set(mesas[i:i + 1].ids)] if len(mesas) > i else False,
                        "observacao": "[simulação] " + ("aniversário" if i == 0 else "")})
    if tem("boteco.espera"):
        Espera = env["boteco.espera"]
        for cli in clientes[6:8]:
            campos = Espera._fields
            vals = {k: v for k, v in (("cliente_nome", cli.name), ("nome", cli.name), ("celular", cli.mobile),
                                      ("pessoas", 4)) if k in campos}
            Espera.create(vals)
    return "6 reservas"


# ---------------------------------------------------------------- fidelidade
@parte("Fidelidade (cartão do chope e aniversário)")
def _():
    if not tem("loyalty.program", "boteco_auto_resgate") and not hasattr(env["loyalty.program"], "_boteco_criar_modelos"):
        return "módulo de fidelidade não instalado"
    programas = env["loyalty.program"].with_context(active_test=False).search([("name", "ilike", "chope")])
    if not programas and hasattr(env["loyalty.program"], "_boteco_criar_modelos"):
        env["loyalty.program"]._boteco_criar_modelos()
        programas = env["loyalty.program"].with_context(active_test=False).search([])
    env["loyalty.program"].with_context(active_test=False).search([]).write({"active": True})
    if config:
        config.write({"module_pos_loyalty": True} if "module_pos_loyalty" in config._fields else {})
    return "%s programa(s) ativos" % env["loyalty.program"].search_count([])


# ---------------------------------------------------------------- checklists e escala
@parte("Checklists (abrir/fechar a casa) ativos")
def _():
    if not tem("boteco.checklist.modelo"):
        return "módulo de checklists não instalado"
    modelos = env["boteco.checklist.modelo"].with_context(active_test=False).search([])
    modelos.write({"active": True})
    return "%s modelos" % len(modelos)


@parte("Escala da semana")
def _():
    if not tem("boteco.escala.semana"):
        return "módulo de escala não instalado"
    Semana = env["boteco.escala.semana"]
    segunda = hoje - dt.timedelta(days=hoje.weekday())
    campos = Semana._fields
    campo_data = next((c for c in ("data_inicio", "inicio", "segunda", "data") if c in campos), None)
    if campo_data and not Semana.search_count([(campo_data, "=", segunda)]):
        Semana.create({campo_data: segunda})
    return "semana de %s" % segunda.strftime("%d/%m")


# ---------------------------------------------------------------- vendas de 14 dias
@parte("14 dias de vendas no PDV (painel, CMV, ranking, conciliação)")
def _():
    if not config:
        return "sem PDV"
    Pedido = env["pos.order"]
    Param = env["ir.config_parameter"].sudo()
    if Param.get_param("boteco.simulacao_vendas"):
        return "já existiam"
    sessao = env["pos.session"].search([("config_id", "=", config.id), ("state", "!=", "closed")], limit=1)
    if not sessao:
        sessao = env["pos.session"].create({"config_id": config.id, "user_id": env.uid})
    itens = PP.search([("available_in_pos", "=", True), ("sale_ok", "=", True), ("list_price", ">", 0)])
    bebidas = itens.filtered(lambda p: p.boteco_setor_id and p.boteco_setor_id.name.lower().startswith("bar")) or itens
    comidas = (itens - bebidas) or itens
    metodos = config.payment_method_ids
    mesas = env["restaurant.table"].search([("floor_id.pos_config_ids", "in", config.id)])
    garcons = env["res.users"].search([("boteco_perfil_id.codigo", "=", "garcom")]) or env.user
    total_pedidos = 0
    for dias in range(14, 0, -1):
        dia = hoje - dt.timedelta(days=dias)
        movimento = 6 if dia.weekday() < 3 else (12 if dia.weekday() < 5 else 18)  # sex/sáb/dom mais cheios
        for _n in range(movimento):
            linhas = []
            for prod in random.sample(list(bebidas), min(3, len(bebidas))):
                linhas.append((prod, random.randint(1, 4)))
            for prod in random.sample(list(comidas), min(random.randint(0, 2), len(comidas))):
                linhas.append((prod, 1))
            total = round(sum(p.lst_price * q for p, q in linhas), 2)
            hora = dt.datetime.combine(dia, dt.time(random.randint(20, 23), random.randint(0, 59)))  # 17h-20h59 local
            vals = {
                "session_id": sessao.id, "company_id": company.id,
                "partner_id": random.choice(clientes).id if clientes and random.random() < 0.3 else False,
                "user_id": random.choice(garcons).id, "date_order": hora,
                "lines": [Command.create({"product_id": p.id, "qty": q, "price_unit": p.lst_price, "discount": 0,
                                          "price_subtotal": round(p.lst_price * q, 2),
                                          "price_subtotal_incl": round(p.lst_price * q, 2)}) for p, q in linhas],
                "amount_total": total, "amount_tax": 0, "amount_paid": 0, "amount_return": 0,
            }
            if mesas and "table_id" in Pedido._fields:
                vals["table_id"] = random.choice(mesas).id
            pedido = Pedido.create(vals)
            metodo = random.choice(metodos)
            env["pos.make.payment"].with_context(active_id=pedido.id, active_ids=pedido.ids).create(
                {"amount": total, "payment_method_id": metodo.id}).check()
            total_pedidos += 1
    Param.set_param("boteco.simulacao_vendas", fields.Datetime.to_string(agora))
    return "%s pedidos pagos (sessão %s aberta)" % (total_pedidos, sessao.name)


# ---------------------------------------------------------------- implantação
@parte("Primeiros passos: assistente visto")
def _():
    vals = {}
    for c, v in (("boteco_assistente_visto", True),):
        if c in company._fields:
            vals[c] = v
    company.write(vals)
    if tem("boteco.implantacao"):
        d = env["boteco.implantacao"].estado()
        return "%s de %s obrigatórios feitos" % (d["feitos"], d["total"])


env.cr.commit()
print("\n========== RESUMO DA SIMULAÇÃO ==========")
for linha in resumo:
    print(linha)
print("==========================================")
