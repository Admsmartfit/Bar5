# Padrão de escrita dos artigos da Central de Ajuda

Os artigos ficam em `data/boteco_ajuda_artigos.xml` de cada módulo (`boteco.ajuda.artigo`). Quem lê está
no meio do turno, com pressa, muitas vezes no tablet ou no celular. Escreva para essa pessoa.

## Regras

1. **O título é a tarefa**, com verbo, do jeito que a pessoa pensa: "Fechar o caixa", e não "Fechamento".
2. **O resumo diz quando usar**, numa frase: "No fim da noite, para conferir o dinheiro e imprimir o relatório."
3. **Passos numerados** (`<ol>`), um por ação, começando com o verbo: "Toque em…", "Escolha…", "Confira…".
   No máximo 7 passos. Se passar disso, divida em dois artigos.
4. **Nomes de tela e de botão em negrito**, exatamente como aparecem: `<b>Fechar caixa</b>`.
5. **Destaques**, só quando ajudam:
   - `<div class="bt-dica">…</div>`: um atalho ou um jeito mais rápido;
   - `<div class="bt-alerta">…</div>`: o que pode dar errado ou não tem volta.
6. **Sinônimos** com as palavras do dia a dia do bar, separados por vírgula ("sangria, retirada, furo").
   O glossário da busca (`GLOSSARIO_BAR` em `ajuda.js`) já cobre as gírias mais comuns.
7. **Telas** (`telas`): as ações (xmlid) ou os modelos onde o artigo deve aparecer em "Sugestões para esta tela".
8. **Relacionados**: o que a pessoa faz depois. Viram os "Próximos passos" no fim do artigo; sem eles, a ajuda
   sugere artigos da mesma tela. Nunca deixe um artigo sem saída.
9. **Foto** (opcional): `static/ajuda/<codigo>.png`, com a tela real e o ponto importante marcado. Ela amplia ao tocar.
10. **Sem jargão de sistema**: nada de "registro", "modelo", "salvar o formulário". Use "a conta", "o pedido", "confirmar".

## Modelo

```xml
<record id="ajuda_fechar_caixa" model="boteco.ajuda.artigo">
    <field name="codigo">fechar_caixa</field>
    <field name="titulo">Fechar o caixa no fim da noite</field>
    <field name="resumo">Confere o dinheiro, o cartão e o Pix e imprime o relatório do dia.</field>
    <field name="sinonimos">sangria, fechamento, furo no caixa, conferir caixa, encerrar o dia</field>
    <field name="perfis">caixa,gerente</field>
    <field name="telas">point_of_sale.action_pos_config_kanban,pos.session</field>
    <field name="menu_id" ref="point_of_sale.menu_pos_dashboard"/>
    <field name="acao_xmlid">point_of_sale.action_pos_config_kanban</field>
    <field name="passos"><![CDATA[
<ol>
  <li>Feche todas as contas abertas: no mapa de mesas, nenhuma mesa pode ficar <b>ocupada</b>.</li>
  <li>Toque em <b>Fechar caixa</b> no menu do PDV.</li>
  <li>Conte o dinheiro da gaveta e digite o valor em <b>Dinheiro contado</b>.</li>
  <li>Confira os totais de <b>Cartão</b> e <b>Pix</b> com o resumo das maquininhas.</li>
  <li>Toque em <b>Fechar e imprimir</b>.</li>
</ol>
<div class="bt-dica">Fez sangria durante a noite? Ela já aparece descontada em <b>Dinheiro esperado</b>.</div>
<div class="bt-alerta">Diferença acima de R$ 20,00 pede o PIN do gerente e fica registrada na <b>Auditoria</b>.</div>
]]></field>
    <field name="relacionados_ids" eval="[(6, 0, [ref('ajuda_sangria'), ref('ajuda_auditoria')])]"/>
    <field name="sequencia">20</field>
    <field name="padrao" eval="True"/>
</record>
```

Os `ref` do modelo (menu, relacionados) são exemplos: use os xmlids que existem no seu módulo.

## Como saber o que escrever a seguir

Em **Configuração › Sistema › Ajuda: o que estão procurando**:
- **Sem resposta / não ajudou**: buscas sem resultado e artigos marcados com "Não".
- **Perguntas ao assistente**: dúvidas enviadas pelo botão "Perguntar ao Assistente do Bar5", com a tela de onde vieram.
  Marque **Respondida** quando o artigo novo estiver publicado.

Na lista de artigos, as colunas **Vezes aberto**, 👍 e 👎 mostram o que mais usam e o que precisa melhorar.
