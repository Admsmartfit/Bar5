/** @odoo-module **/
// Ajuda rápida (Etapa 26): botão ?, F1 e Ctrl+K abrem um painel de busca ao lado da tela atual.
// A busca roda aqui no navegador (índice carregado uma vez): responde na hora, mesmo com Wi-Fi ruim.

import { Component, markup, reactive, useEffect, useRef, useState, onWillUnmount } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { session } from "@web/session";
import { useService } from "@web/core/utils/hooks";
import { rpc } from "@web/core/network/rpc";

const PALAVRAS_VAZIAS = new Set([
    "como", "faco", "fazer", "de", "do", "da", "dos", "das", "o", "a", "os", "as", "um", "uma", "e", "para",
    "pra", "no", "na", "nos", "nas", "eu", "meu", "minha", "que", "onde", "fica", "com", "em", "por", "qual",
]);

export function normalizar(texto) {
    return (texto || "")
        .normalize("NFD")
        .replace(/[̀-ͯ]/g, "")
        .toLowerCase();
}

export function palavras(texto) {
    return normalizar(texto)
        .split(/[^a-z0-9]+/)
        .filter((p) => p && !PALAVRAS_VAZIAS.has(p));
}

/**
 * Glossário do dia a dia de bar: a palavra que a equipe usa -> palavras que aparecem nos artigos.
 * Ex.: "sangria" acha "Fechar caixa"; "furo no caixa" acha "Auditoria" e "Fechamento".
 */
export const GLOSSARIO_BAR = {
    sangria: ["caixa", "retirada", "fechar", "fechamento"],
    suprimento: ["caixa", "abrir", "troco"],
    furo: ["auditoria", "diferenca", "fechamento", "caixa"],
    quebra: ["diferenca", "auditoria", "perda"],
    comanda: ["conta", "mesa", "pedido"],
    "86": ["acabou", "esgotado", "indisponivel", "estoque"],
    esgotou: ["esgotado", "indisponivel", "estoque"],
    acabou: ["esgotado", "indisponivel", "estoque"],
    chapa: ["cozinha", "kds", "impressora"],
    ticket: ["impressora", "comanda", "kds"],
    bobina: ["impressora", "papel"],
    zap: ["whatsapp"],
    wpp: ["whatsapp"],
    maquininha: ["cartao", "pagamento", "conciliacao"],
    taxa: ["servico", "gorjeta", "couvert"],
    gorjeta: ["servico", "taxa", "rateio"],
    "10%": ["servico", "taxa"],
    nota: ["fiscal", "nfe", "nfce"],
    cupom: ["fiscal", "nota", "fidelidade"],
    fiado: ["conta", "receber", "cliente"],
    pendura: ["conta", "receber", "cliente"],
    funcionario: ["equipe", "pessoa", "consumo"],
    garcom: ["equipe", "pessoa", "pin"],
    senha: ["pin", "acesso"],
    preco: ["cardapio", "cotacao", "custo"],
    promocao: ["oferta", "happy", "hour"],
    happy: ["happy", "hour", "promocao"],
    inventario: ["contagem", "estoque"],
    perda: ["quebra", "estoque", "descarte"],
    reserva: ["reservar", "mesa", "espera"],
};

/** Palavras buscadas, cada uma com as alternativas do glossário: [["sangria","caixa","retirada",…], …]. */
export function alternativas(consulta) {
    return palavras(consulta).map((p) => [p, ...(GLOSSARIO_BAR[p] || [])]);
}

/** Distância de edição limitada (erro de digitação leve: "whatapp" ~ "whatsapp"). */
export function parecido(a, b) {
    if (Math.abs(a.length - b.length) > 1) {
        return false;
    }
    let i = 0;
    let j = 0;
    let erros = 0;
    while (i < a.length && j < b.length) {
        if (a[i] === b[j]) {
            i++;
            j++;
            continue;
        }
        if (++erros > 1) {
            return false;
        }
        if (a.length > b.length) {
            i++;
        } else if (a.length < b.length) {
            j++;
        } else {
            i++;
            j++;
        }
    }
    return erros + (a.length - i) + (b.length - j) <= 1;
}

function bate(token, listaPalavras) {
    return listaPalavras.some(
        (p) => p === token || (token.length >= 3 && p.startsWith(token)) || (token.length >= 5 && parecido(token, p))
    );
}

/** Pontua um item: cada campo tem peso; exige que a maioria das palavras buscadas apareça. */
export function pontuar(tokens, campos) {
    if (!tokens.length) {
        return 0;
    }
    let pontos = 0;
    let achadas = 0;
    const listas = campos.map(([texto, peso]) => [palavras(texto), peso]);
    for (const token of tokens) {
        // Cada palavra buscada vale se ela OU uma alternativa do glossário aparece (alternativa vale um pouco menos)
        const opcoes = Array.isArray(token) ? token : [token];
        let melhor = 0;
        opcoes.forEach((opcao, i) => {
            for (const [lista, peso] of listas) {
                if (bate(opcao, lista)) {
                    melhor = Math.max(melhor, i === 0 ? peso : peso * 0.8);
                }
            }
        });
        if (melhor) {
            achadas++;
            pontos += melhor;
        }
    }
    const cobertura = achadas / tokens.length;
    return cobertura >= 0.5 ? cobertura * 100 + pontos : 0;
}

/** Se algum resultado bate com todas as palavras, os que batem só com parte delas saem da lista. */
function soOsMelhores(lista) {
    const completos = lista.filter((r) => r.pontos >= 100);
    return completos.length ? completos : lista;
}

export function buscar(indice, consulta) {
    const tokens = alternativas(consulta);
    const textoPassos = (html) => (html || "").replace(/<[^>]+>/g, " ");
    const artigos = indice.artigos
        .map((a) => ({
            item: a,
            pontos: pontuar(tokens, [
                [a.titulo, 4],
                [a.sinonimos, 4],
                [a.resumo, 2],
                [a.caminho || "", 1],
                [textoPassos(a.passos), 1],
            ]),
        }))
        .filter((r) => r.pontos > 0)
        .sort((x, y) => y.pontos - x.pontos);
    const telas = indice.telas
        .map((t) => ({ item: t, pontos: pontuar(tokens, [[t.nome, 3], [t.caminho, 1]]) }))
        .filter((r) => r.pontos > 0)
        .sort((x, y) => y.pontos - x.pontos);
    const chaves = indice.chaves
        .map((c) => ({ item: c, pontos: pontuar(tokens, [[c.nome, 2]]) }))
        .filter((r) => r.pontos > 0);
    const item = (r) => r.item;
    return {
        artigos: soOsMelhores(artigos).slice(0, 8).map(item),
        telas: soOsMelhores(telas).slice(0, 6).map(item),
        chaves: soOsMelhores(chaves).slice(0, 5).map(item),
    };
}

/** Texto com as palavras buscadas marcadas em <mark> (o texto é escapado antes: seguro). */
export function realcar(texto, consulta) {
    const seguro = (texto || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
    const termos = palavras(consulta).filter((t) => t.length >= 3);
    if (!termos.length) {
        return markup(seguro);
    }
    const base = normalizar(seguro);
    const marcas = [];
    for (const termo of termos) {
        let i = base.indexOf(termo);
        while (i >= 0) {
            marcas.push([i, i + termo.length]);
            i = base.indexOf(termo, i + termo.length);
        }
    }
    marcas.sort((a, b) => a[0] - b[0]);
    let saida = "";
    let pos = 0;
    for (const [ini, fim] of marcas) {
        if (ini < pos) {
            continue;
        }
        saida += seguro.slice(pos, ini) + "<mark>" + seguro.slice(ini, fim) + "</mark>";
        pos = fim;
    }
    return markup(saida + seguro.slice(pos));
}

// ---------------------------------------------------------------- destaque do campo na tela aberta
function destacarCampo(nome) {
    if (!nome) {
        return;
    }
    const seletor = `.o_field_widget[name="${nome}"], div[name="${nome}"], [data-name="${nome}"]`;
    const aplicar = (el) => {
        el.classList.add("o_bt_destaque");
        el.scrollIntoView({ block: "center", behavior: "smooth" });
        setTimeout(() => el.classList.remove("o_bt_destaque"), 4000);
    };
    const ja = document.querySelector(seletor);
    if (ja) {
        aplicar(ja);
        return;
    }
    // A tela pode ser uma lista: destaca quando a pessoa abrir o registro (até 2 minutos)
    const observador = new MutationObserver(() => {
        const el = document.querySelector(seletor);
        if (el) {
            observador.disconnect();
            aplicar(el);
        }
    });
    observador.observe(document.body, { childList: true, subtree: true });
    setTimeout(() => observador.disconnect(), 120000);
}

// ---------------------------------------------------------------- serviço
export const ajudaService = {
    dependencies: ["action", "hotkey"],
    start(env, { action, hotkey }) {
        const estado = reactive({ aberto: false, indice: null, carregando: false, pedido: null });
        const ativo = Boolean(session.boteco_ajuda_rapida);

        async function carregar() {
            if (estado.indice || estado.carregando) {
                return;
            }
            estado.carregando = true;
            try {
                estado.indice = await rpc("/web/dataset/call_kw/boteco.ajuda.artigo/indice", {
                    model: "boteco.ajuda.artigo",
                    method: "indice",
                    args: [],
                    kwargs: {},
                });
            } finally {
                estado.carregando = false;
            }
        }

        const servico = {
            estado,
            ativo,
            abrir() {
                if (!ativo) {
                    window.open("/boteco/ajuda", "_blank", "noopener");
                    return;
                }
                estado.aberto = true;
                carregar();
            },
            fechar() {
                estado.aberto = false;
                estado.pedido = null;
            },
            /** Abre a ajuda já num artigo (ex.: botão "Ver ajuda" dos Primeiros passos). */
            abrirArtigo(codigo) {
                estado.pedido = codigo;
                servico.abrir();
            },
            alternar() {
                estado.aberto ? servico.fechar() : servico.abrir();
            },
            telaAtual() {
                const ctrl = action.currentController;
                return { xmlid: ctrl?.action?.xml_id || "", modelo: ctrl?.props?.resModel || ctrl?.action?.res_model || "" };
            },
            async abrirTela(alvo, campo) {
                servico.fechar();
                if (typeof alvo === "string" && alvo.includes(",") && !alvo.includes(".")) {
                    alvo = parseInt(alvo.split(",")[1], 10);
                }
                await action.doAction(alvo);
                destacarCampo(campo);
            },
            registrar(termo, achou, artigoId) {
                const { xmlid } = servico.telaAtual();
                rpc("/web/dataset/call_kw/boteco.ajuda.artigo/registrar_busca", {
                    model: "boteco.ajuda.artigo",
                    method: "registrar_busca",
                    args: [termo, achou, artigoId || false, xmlid],
                    kwargs: {},
                }).catch(() => {});
            },
            visualizar(artigoId) {
                rpc("/web/dataset/call_kw/boteco.ajuda.artigo/visualizar", {
                    model: "boteco.ajuda.artigo", method: "visualizar", args: [artigoId], kwargs: {},
                }).catch(() => {});
            },
            perguntar(pergunta, termo) {
                const { xmlid, modelo } = servico.telaAtual();
                return rpc("/web/dataset/call_kw/boteco.ajuda.artigo/perguntar", {
                    model: "boteco.ajuda.artigo", method: "perguntar",
                    args: [pergunta, [xmlid, modelo].filter(Boolean).join(" · "), termo], kwargs: {},
                });
            },
            abrirPrimeirosPassos() {
                servico.fechar();
                action.doAction("boteco_base.action_boteco_primeiros_passos");
            },
            avaliar(artigoId, util) {
                return rpc("/web/dataset/call_kw/boteco.ajuda.artigo/avaliar", {
                    model: "boteco.ajuda.artigo",
                    method: "avaliar",
                    args: [artigoId, util],
                    kwargs: {},
                });
            },
        };

        if (ativo) {
            // F1 não está na lista de teclas do serviço de atalhos do Odoo: ouvimos direto no navegador
            window.addEventListener(
                "keydown",
                (ev) => {
                    if (ev.key === "F1") {
                        ev.preventDefault();
                        servico.alternar();
                    }
                },
                true
            );
            // Registrado depois do da paleta nativa: o atalho Ctrl+K passa a abrir a ajuda (que também acha telas)
            hotkey.add("control+k", () => servico.alternar(), { bypassEditableProtection: true, global: true });
        }
        return servico;
    },
};
registry.category("services").add("boteco_ajuda", ajudaService);

// ---------------------------------------------------------------- painel
export class AjudaPainel extends Component {
    static template = "boteco_base.AjudaPainel";
    static props = {};

    setup() {
        this.ajuda = useService("boteco_ajuda");
        this.estado = useState(this.ajuda.estado);
        this.state = useState({
            consulta: "", artigoId: null, avaliado: {}, foto: null, largura: this.larguraSalva(),
            perguntando: false, pergunta: "", perguntou: false,
        });
        this.campo = useRef("busca");
        this._ultimaRegistrada = "";
        this._timer = null;
        useEffect(
            (aberto) => {
                if (aberto) {
                    this.focar();
                }
            },
            () => [this.estado.aberto]
        );
        onWillUnmount(() => clearTimeout(this._timer));
    }

    focar() {
        setTimeout(() => this.campo.el?.focus(), 50);
    }

    get indice() {
        return this.estado.indice || { artigos: [], telas: [], chaves: [] };
    }

    get artigo() {
        if (this.state.artigoId) {
            return this.indice.artigos.find((a) => a.id === this.state.artigoId);
        }
        return this.estado.pedido ? this.indice.artigos.find((a) => a.codigo === this.estado.pedido) : undefined;
    }

    get resultados() {
        return buscar(this.indice, this.state.consulta);
    }

    /** "Sugestões para esta tela": artigos ligados à ação ou ao modelo abertos agora. */
    get daTela() {
        const { xmlid, modelo } = this.ajuda.telaAtual();
        if (!xmlid && !modelo) {
            return [];
        }
        return this.indice.artigos
            .filter((a) => a.telas.some((t) => t === xmlid || t === modelo) || (xmlid && a.acao === xmlid))
            .slice(0, 4);
    }

    get chips() {
        return (this.indice.chips || []).slice(0, 6);
    }

    get implantacao() {
        return this.indice.implantacao || null;
    }

    /** Fim de todo artigo: relacionados; sem relacionados, outros da mesma tela (nunca um beco sem saída). */
    get proximos() {
        const atual = this.artigo;
        if (!atual) {
            return [];
        }
        let lista = this.relacionados;
        if (!lista.length) {
            lista = this.indice.artigos.filter((a) => a.id !== atual.id && a.telas.some((t) => atual.telas.includes(t)));
        }
        if (!lista.length) {
            lista = this.indice.artigos.filter((a) => a.id !== atual.id).slice(0, 3);
        }
        return lista.slice(0, 4);
    }

    realce(texto) {
        return realcar(texto, this.state.consulta);
    }

    usarChip(chip) {
        this.state.consulta = chip;
        this.state.artigoId = null;
        this.estado.pedido = null;
        this.focar();
    }

    // ---------------------------------------------------------- largura do painel (arrastar a borda)
    larguraSalva() {
        try {
            return parseInt(localStorage.getItem("boteco_ajuda_largura"), 10) || 460;
        } catch {
            return 460;
        }
    }

    iniciarRedimensionar(ev) {
        ev.preventDefault();
        const mover = (e) => {
            const x = e.touches ? e.touches[0].clientX : e.clientX;
            this.state.largura = Math.max(340, Math.min(window.innerWidth - 40, window.innerWidth - x));
        };
        const soltar = () => {
            window.removeEventListener("pointermove", mover);
            window.removeEventListener("pointerup", soltar);
            try {
                localStorage.setItem("boteco_ajuda_largura", String(this.state.largura));
            } catch {
                // sem armazenamento: só não lembra
            }
        };
        window.addEventListener("pointermove", mover);
        window.addEventListener("pointerup", soltar);
    }

    // ---------------------------------------------------------- foto ampliada (lightbox)
    aoClicarArtigo(ev) {
        const img = ev.target.closest("img");
        if (img) {
            this.state.foto = img.getAttribute("src");
        }
    }

    // ---------------------------------------------------------- pergunta ao assistente
    async enviarPergunta() {
        const texto = (this.state.pergunta || this.state.consulta).trim();
        if (!texto) {
            return;
        }
        await this.ajuda.perguntar(texto, this.state.consulta.trim());
        this.state.perguntou = true;
        this.state.perguntando = false;
    }

    get maisProcurados() {
        return this.indice.artigos.slice(0, 6);
    }

    get relacionados() {
        const ids = this.artigo?.relacionados || [];
        return this.indice.artigos.filter((a) => ids.includes(a.id));
    }

    passosHtml(artigo) {
        return markup(artigo.passos || "");
    }

    aoDigitar(ev) {
        this.state.consulta = ev.target.value;
        this.state.perguntou = false;
        this.state.artigoId = null;
        this.estado.pedido = null;
        clearTimeout(this._timer);
        // Registra a busca quando a pessoa para de digitar (para saber o que estão procurando)
        this._timer = setTimeout(() => {
            const termo = this.state.consulta.trim();
            if (termo.length >= 3 && termo !== this._ultimaRegistrada) {
                this._ultimaRegistrada = termo;
                const r = this.resultados;
                this.ajuda.registrar(termo, Boolean(r.artigos.length || r.telas.length), r.artigos[0]?.id);
            }
        }, 1500);
    }

    aoTeclar(ev) {
        if (ev.key === "Escape") {
            ev.preventDefault();
            if (this.state.foto) {
                this.state.foto = null;
            } else if (this.state.artigoId) {
                this.state.artigoId = null;
            } else {
                this.ajuda.fechar();
            }
        } else if (ev.key === "Enter") {
            const r = this.resultados;
            if (r.artigos.length) {
                this.abrirArtigo(r.artigos[0]);
            } else if (r.telas.length) {
                this.ajuda.abrirTela(r.telas[0].acao);
            }
        }
    }

    abrirArtigo(artigo) {
        this.state.artigoId = artigo.id;
        this.ajuda.visualizar(artigo.id);
        this.state.perguntou = false;
    }

    voltar() {
        this.state.artigoId = null;
        this.estado.pedido = null;
        this.focar();
    }

    async avaliar(util) {
        const id = this.artigo?.id;
        this.state.avaliado[id] = util ? "sim" : "nao";
        await this.ajuda.avaliar(id, util);
    }

    pedirAjuda() {
        const texto = encodeURIComponent(`Preciso de ajuda no sistema: ${this.state.consulta}`);
        window.open(`https://wa.me/?text=${texto}`, "_blank", "noopener");
    }
}

registry.category("main_components").add("boteco_base.AjudaPainel", { Component: AjudaPainel });
