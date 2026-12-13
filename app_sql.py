import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text

from tratamento import criar_features, resumir_por_faixa, faixa_pedidos_dia

PG = dict(host=os.environ.get("PGHOST", "localhost"), port=os.environ.get("PGPORT", "5432"),
          user=os.environ.get("PGUSER", "postgres"), password=os.environ.get("PGPASSWORD", "aula2026"))
URL = f"postgresql+psycopg2://{PG['user']}:{PG['password']}@{PG['host']}:{PG['port']}/trabalho_final"

@st.cache_resource
def motor():
    return create_engine(URL)

@st.cache_data
def listar_meses():
    sql = text("SELECT DISTINCT CAST(EXTRACT(MONTH FROM data) AS integer) AS mes FROM pedidos ORDER BY mes")
    return pd.read_sql(sql, motor())["mes"].tolist()

@st.cache_data
def listar_cidades():
    sql = text("SELECT DISTINCT cidade FROM lojas ORDER BY cidade")
    return pd.read_sql(sql, motor())["cidade"].tolist()

@st.cache_data
def listar_marcas():
    sql = text("SELECT nome FROM marcas ORDER BY nome")
    return pd.read_sql(sql, motor())["nome"].tolist()

@st.cache_data
def carregar_pedidos(meses, cidades, marcas):
    sql = text("""
        SELECT p.id_pedido           AS "ID do pedido",
               p.data                AS "Data",
               p.tempo_preparo       AS "Tempo de preparo (minutos)",
               p.preparacao_atrasada AS "Preparação atrasada?",
               p.nota                AS "nota",
               l.nome                AS "Nome do estabelecimento",
               l.cidade              AS "Cidade"
        FROM pedidos p
        JOIN lojas  l ON l.id_loja  = p.id_loja
        JOIN marcas m ON m.id_marca = l.id_marca
        WHERE EXTRACT(MONTH FROM p.data) = ANY(:meses)
          AND l.cidade = ANY(:cidades)
          AND m.nome   = ANY(:marcas)
    """)
    df = pd.read_sql(sql, motor(), parse_dates=["Data"],
                     params={"meses": list(meses), "cidades": list(cidades), "marcas": list(marcas)})
    if df.empty:
        return df
    return criar_features(df)

opcoes_mes = listar_meses()
opcoes_cidades = listar_cidades()
opcoes_marcas = listar_marcas()

meses = st.sidebar.multiselect('Mês', opcoes_mes, default=opcoes_mes)
cidades = st.sidebar.multiselect('Cidade', opcoes_cidades, default=opcoes_cidades)
marcas = st.sidebar.multiselect('Marca', opcoes_marcas, default=opcoes_marcas)

df_filtrado = carregar_pedidos(meses, cidades, marcas)

if df_filtrado.empty:
    st.warning('Nenhum pedido com os filtros selecionados')
    st.stop()

st.title('Como o volume de pedidos e a performance de preparo influenciam a avaliação que as lojas recebem dos clientes?')

st.caption('Setembro/Outubro - 2026')

col1,col2,col3 = st.columns(3)

with col1:
    st.metric("Total de pedidos",f'{len(df_filtrado):,}')

with col2:
    st.metric("Nota média dos pedidos avaliados",f"{df_filtrado['nota'].mean():.2f}")

with col3:
    st.metric("Preparação atrasada",f'{df_filtrado["Preparação atrasada?"].mean():.1%}')

st.subheader('Quanto mais pedidos no dia, maior a chance de a loja ser avaliada?')

df_faixa = faixa_pedidos_dia(df_filtrado)
fig,ax = plt.subplots()

valores = ax.bar(df_faixa['faixa_pedidos'].astype(str),df_faixa['chance'] * 100)

ax.set_title('Chance de obter uma avaliação dentro de cada faixa de pedidos')

ax.set_xlabel('Faixa de pedidos da loja no dia')

ax.set_ylabel('Chance de ter ao menos uma avaliação (%)')

ax.set_ylim(0,100)

ax.bar_label(valores, fmt = '%0.f%%')

st.pyplot(fig)

if len(df_faixa) > 1:
    primeira = df_faixa.iloc[0]
    ultima = df_faixa.iloc[-1]
    st.caption(
        f"Em dias com {primeira['faixa_pedidos']} pedidos, a chance de a loja receber "
        f"ao menos uma avaliação é de {primeira['chance']:.0%}; em dias com "
        f"{ultima['faixa_pedidos']} pedidos, passa a ser de {ultima['chance']:.0%}."
    )

st.subheader('Como se distribui o tempo de preparo dos pedidos?')

tempos = df_filtrado['Tempo de preparo (minutos)'].dropna()

if tempos.empty:
    st.info('Nenhum pedido com tempo de preparo medido nos filtros selecionados')
else:
    limite = np.percentile(tempos,99)
    mediana = tempos.median()

    fig,ax = plt.subplots()

    ax.hist(tempos[tempos <= limite],bins = range(0,int(limite) + 3,2),edgecolor = 'white')

    ax.axvline(mediana,color = 'red',linestyle = '--',label = f'Mediana: {mediana:.0f} min')

    ax.set_title('Distribuição do tempo de preparo dos pedidos')

    ax.set_xlabel('Tempo de preparo (minutos)')

    ax.set_ylabel('Número de pedidos')

    ax.legend()

    st.pyplot(fig)

    st.caption(
        f"A mediana do tempo de preparo é de {mediana:.0f} minutos e {(tempos <= 30).mean():.0%} "
        f"dos pedidos saem em até 30 minutos. O gráfico não mostra o 1% de pedidos acima de {limite:.0f} minutos."
    )

st.subheader('Quanto maior o tempo de preparo, menor a nota?')

df_resumido = resumir_por_faixa(df_filtrado)

fig, ax = plt.subplots()

valores_2 = ax.bar(df_resumido['faixa_preparo'].astype(str),df_resumido['nota_media'])

ax.set_title('Nota média por faixa de tempo de preparo')

ax.set_ylim(3,5)

ax.bar_label(valores_2,fmt = '%.2f')

ax.set_xlabel('Faixa de Tempo de Preparo em Minutos')

ax.set_ylabel('Nota média')

st.pyplot(fig)

if len(df_resumido) > 1:
    primeira = df_resumido.iloc[0]
    ultima = df_resumido.iloc[-1]
    st.caption(
        f"Pedidos preparados em {primeira['faixa_preparo']} minutos têm nota média de "
        f"{primeira['nota_media']:.2f}; nos pedidos com {ultima['faixa_preparo']} minutos, "
        f"a nota média passa a ser {ultima['nota_media']:.2f}."
    )

st.subheader('Em que faixa de tempo a preparação passa a ser considerada atrasada?')

fig,ax = plt.subplots()

ax.set_title('Taxa de preparação atrasada por faixa de tempo de preparo')

valores_3 = ax.bar(df_resumido['faixa_preparo'].astype(str),df_resumido['taxa_atraso'] * 100)

ax.bar_label(valores_3, fmt = '%.0f%%')

ax.set_ylim(0,110)

ax.set_xlabel('Faixa de Tempo de Preparo em Minutos')

ax.set_ylabel('Pedidos com preparação atrasada (%)')

st.pyplot(fig)

if len(df_resumido) > 1:
    primeira = df_resumido.iloc[0]
    ultima = df_resumido.iloc[-1]
    st.caption(
        f"Em pedidos preparados em {primeira['faixa_preparo']} minutos, "
        f"{primeira['taxa_atraso']:.0%} têm preparação atrasada; "
        f"nos pedidos com {ultima['faixa_preparo']} minutos, o atraso chega a {ultima['taxa_atraso']:.0%}."
    )
