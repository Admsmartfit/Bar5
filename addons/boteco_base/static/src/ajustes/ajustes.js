/** @odoo-module **/
// Ajustes do Bar: ponto único de configuração. Barra lateral com 6 áreas do negócio + busca instantânea.
// O conteúdo vem da fachada boteco.ajustes (ler/salvar), que sabe onde cada ajuste mora (empresa, PDVs, módulos).

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { VitrineRecursos } from "../vitrine/vitrine";

const semAcento = (t) => (t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

/** Componentes extras por aba (Equipe, Equipamentos…): outros arquivos registram aqui. */
export const abasExtras = registry.category("boteco_ajustes_abas");

export class AjustesBar extends Component {
    static template = "boteco_base.AjustesBar";
    static components = { VitrineRecursos };
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        const contexto = this.props.action?.context || {};
        const params = this.props.action?.params || {};
        this.state = useState({
            dados: null,
            aba: params.aba || contexto.aba || contexto.boteco_aba || "negocio",
            busca: "",
            alterados: {},
            salvando: false,
            avancado: {},
            destaque: null,
        });
        onWillStart(() => this.carregar());
    }

    async carregar() {
        this.state.dados = await this.orm.call("boteco.ajustes", "ler", []);
    }

    // ---------------------------------------------------------------- estrutura
    get abas() {
        return this.state.dados?.abas || [];
    }

    recursoLigado(chave) {
        return !chave || Boolean(this.state.dados?.recursos?.[chave]);
    }

    secoesDa(aba) {
        const d = this.state.dados;
        if (!d) {
            return [];
        }
        return d.secoes.filter((s) => s.aba === aba && this.recursoLigado(s.requer));
    }

    camposDa(secao, avancado) {
        return this.state.dados.campos.filter(
            (c) => c.secao === secao.codigo && Boolean(c.avancado) === avancado && this.recursoLigado(c.requer)
        );
    }

    get abaAtual() {
        return this.abas.find((a) => a.codigo === this.state.aba) || this.abas[0];
    }

    get componenteExtra() {
        return abasExtras.contains(this.state.aba) ? abasExtras.get(this.state.aba) : null;
    }

    // ---------------------------------------------------------------- busca instantânea
    get resultados() {
        const termo = semAcento(this.state.busca.trim());
        if (termo.length < 2 || !this.state.dados) {
            return [];
        }
        const d = this.state.dados;
        const nomeAba = (codigo) => this.abas.find((a) => a.codigo === codigo)?.nome || "";
        const achados = [];
        for (const s of d.secoes) {
            if (!this.recursoLigado(s.requer)) {
                continue;
            }
            const campos = d.campos.filter(
                (c) => c.secao === s.codigo && this.recursoLigado(c.requer) &&
                    semAcento(`${c.rotulo} ${c.ajuda} ${c.palavras}`).includes(termo)
            );
            const secaoBate = semAcento(`${s.titulo} ${s.descricao || ""} ${s.palavras || ""}`).includes(termo);
            if (secaoBate && !campos.length) {
                achados.push({ id: s.codigo, aba: s.aba, secao: s.codigo, titulo: s.titulo, onde: nomeAba(s.aba) });
            }
            for (const c of campos) {
                achados.push({ id: c.chave, aba: s.aba, secao: s.codigo, campo: c.chave, avancado: c.avancado,
                               titulo: c.rotulo, onde: `${nomeAba(s.aba)} › ${s.titulo}` });
            }
        }
        for (const a of this.abas) {
            if (semAcento(a.nome).includes(termo) && !achados.some((r) => r.aba === a.codigo)) {
                achados.push({ id: a.codigo, aba: a.codigo, titulo: a.nome, onde: "Área" });
            }
        }
        return achados.slice(0, 12);
    }

    irPara(r) {
        this.state.aba = r.aba;
        this.state.busca = "";
        if (r.avancado) {
            this.state.avancado[r.secao] = true;
        }
        this.state.destaque = r.campo || r.secao || null;
        setTimeout(() => {
            document.getElementById(`bt-ajuste-${this.state.destaque}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
        }, 80);
        setTimeout(() => (this.state.destaque = null), 2500);
    }

    // ---------------------------------------------------------------- edição
    valor(campo) {
        return campo.chave in this.state.alterados ? this.state.alterados[campo.chave] : campo.valor;
    }

    mudar(campo, valor) {
        if (campo.tipo === "integer") {
            valor = parseInt(valor || 0, 10);
        } else if (campo.tipo === "float" || campo.tipo === "monetary") {
            valor = parseFloat(String(valor || 0).replace(",", ".")) || 0;
        }
        if (valor === campo.valor) {
            delete this.state.alterados[campo.chave];
        } else {
            this.state.alterados[campo.chave] = valor;
        }
    }

    get qtdAlterados() {
        return Object.keys(this.state.alterados).length;
    }

    descartar() {
        this.state.alterados = {};
    }

    async salvar() {
        if (!this.qtdAlterados) {
            return;
        }
        this.state.salvando = true;
        try {
            this.state.dados = await this.orm.call("boteco.ajustes", "salvar", [this.state.alterados]);
            this.state.alterados = {};
            this.notification.add("Ajustes salvos.", { type: "success" });
        } catch (erro) {
            this.notification.add(erro?.data?.message || String(erro), { type: "danger" });
        } finally {
            this.state.salvando = false;
        }
    }

    abrir(acao) {
        this.action.doAction(acao);
    }

    /** A aba Recursos ligou/desligou algo: recarrega para mostrar ou esconder o que depende dele. */
    async recursosMudaram() {
        const atual = { ...this.state.alterados };
        await this.carregar();
        this.state.alterados = atual;
    }
}

registry.category("actions").add("boteco_base.ajustes", AjustesBar);
