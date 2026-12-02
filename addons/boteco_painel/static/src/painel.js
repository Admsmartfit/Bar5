/** @odoo-module */
// Painel do dono: a noite em tempo real (atualiza sozinho a cada 30 s), metas do plano e alertas.
import { Component, onMounted, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { rpc } from "@web/core/network/rpc";

const ATUALIZAR_MS = 30000;

export class PainelDono extends Component {
    static template = "boteco_painel.PainelDono";
    static props = ["*"];

    setup() {
        this.action = useService("action");
        this.state = useState({ d: null, erro: null, carregando: true, em: null, agora: Date.now(), todosAlertas: false });
        onWillStart(() => this.carregar());
        let timer = null;
        let relogio = null;
        onMounted(() => {
            timer = setInterval(() => this.carregar(), ATUALIZAR_MS);
            relogio = setInterval(() => (this.state.agora = Date.now()), 5000); // "há 10 s"
        });
        onWillUnmount(() => {
            clearInterval(timer);
            clearInterval(relogio);
        });
    }

    async carregar() {
        try {
            const dados = await rpc("/boteco/painel/dados", {}, { silent: true });
            if (dados.erro) {
                this.state.erro = dados.erro;
            } else {
                this.state.d = dados;
                this.state.erro = null;
                this.state.em = Date.now();
            }
        } catch {
            this.state.erro = "Sem conexão com o servidor – tentando de novo.";
        } finally {
            this.state.carregando = false;
        }
    }

    async atualizar() {
        this.state.carregando = true;
        await this.carregar();
    }

    get atualizadoHa() {
        if (!this.state.em) {
            return "carregando…";
        }
        const s = Math.max(0, Math.round((this.state.agora - this.state.em) / 1000));
        return s < 10 ? "agora" : s < 60 ? `há ${s} s` : `há ${Math.round(s / 60)} min`;
    }

    /** Variação vs. semana passada como chip colorido (verde subiu, vermelho caiu). */
    tendencia(v) {
        if (v === null || v === undefined) {
            return null;
        }
        const seta = v > 0 ? "▲" : v < 0 ? "▼" : "=";
        return { cor: v > 0 ? "bom" : v < 0 ? "ruim" : "neutro",
                 texto: `${seta} ${Math.abs(v).toLocaleString("pt-BR")}% vs. semana passada` };
    }

    /** Minigráfico de linha em SVG puro (sem biblioteca): caminho da linha e da área, numa caixa 100 x 32. */
    sparkline(valores) {
        const v = valores || [];
        if (v.length < 2) {
            return { linha: "", area: "", ultimo: null };
        }
        const max = Math.max(...v, 1);
        const pontos = v.map((y, i) => [((i * 100) / (v.length - 1)).toFixed(1), (30 - (y * 28) / max).toFixed(1)]);
        const linha = "M" + pontos.map((p) => p.join(",")).join(" L");
        return { linha, area: `${linha} L100,32 L0,32 Z`, ultimo: pontos[pontos.length - 1] };
    }

    /** Cores fixas por canal (legenda e barra empilhada). */
    corCanal(i) {
        return ["var(--bt-ui-info)", "var(--bt-ui-bom)", "var(--bt-ui-atencao)", "var(--bt-ui-conta)"][i % 4];
    }

    pctRanking(item, lista) {
        const maior = Math.max(...lista.map((i) => i.quantidade || 0), 1);
        return Math.round(((item.quantidade || 0) * 100) / maior);
    }

    reais(valor) {
        return (valor || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
    }

    variacao(v) {
        if (v === null || v === undefined) {
            return "";
        }
        return `${v > 0 ? "▲" : v < 0 ? "▼" : "="} ${Math.abs(v).toLocaleString("pt-BR")}% vs. semana passada`;
    }

    pctMeta(meta) {
        return meta.meta ? Math.min(100, Math.round((meta.valor * 100) / meta.meta)) : 0;
    }

    abrir(xmlid) {
        this.action.doAction(xmlid);
    }
}

registry.category("actions").add("boteco_painel.painel", PainelDono);
