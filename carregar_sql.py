import os
from pathlib import Path

from sqlalchemy import create_engine

from tratamento import carregar_dados, tratar_pedidos, criar_features

PG = dict(host=os.environ.get("PGHOST", "localhost"), port=os.environ.get("PGPORT", "5432"),
          user=os.environ.get("PGUSER", "postgres"), password=os.environ.get("PGPASSWORD", "aula2026"))
URL = f"postgresql+psycopg2://{PG['user']}:{PG['password']}@{PG['host']}:{PG['port']}/trabalho_final"
motor = create_engine(URL)

df = criar_features(tratar_pedidos(carregar_dados()))

marcas = (df[["marca"]].drop_duplicates().reset_index(drop=True)
          .rename(columns={"marca": "nome"}))
marcas.insert(0, "id_marca", marcas.index + 1)

clientes = (df[["ID do cliente que fez o pedido"]].drop_duplicates()
            .rename(columns={"ID do cliente que fez o pedido": "id_cliente"}))

lojas = (df[["ID do loja", "Nome do estabelecimento", "Cidade", "marca"]].drop_duplicates()
         .merge(marcas.rename(columns={"nome": "marca"}), on="marca")
         [["ID do loja", "Nome do estabelecimento", "Cidade", "id_marca"]]
         .rename(columns={"ID do loja": "id_loja", "Nome do estabelecimento": "nome",
                          "Cidade": "cidade"}))

pedidos = df[["ID do pedido", "ID do cliente que fez o pedido", "ID do loja", "Data",
              "Tempo de preparo (minutos)", "Preparação atrasada?", "nota"]].rename(columns={
    "ID do pedido": "id_pedido",
    "ID do cliente que fez o pedido": "id_cliente",
    "ID do loja": "id_loja",
    "Data": "data",
    "Tempo de preparo (minutos)": "tempo_preparo",
    "Preparação atrasada?": "preparacao_atrasada",
    "nota": "nota",
})

tabelas = {
    "marcas": (marcas, ["id_marca"]),
    "clientes": (clientes, ["id_cliente"]),
    "lojas": (lojas, ["id_loja"]),
    "pedidos": (pedidos, ["id_pedido"]),
}
for nome, (tabela, chave) in tabelas.items():
    repetidas = tabela[tabela.duplicated(subset=chave, keep=False)]
    if not repetidas.empty:
        raise ValueError(f"{nome}: a mesma chave aparece com valores diferentes:\n{repetidas}")

with motor.begin() as con:
    con.connection.cursor().execute(Path("schema.sql").read_text(encoding="utf-8"))
    for nome, (tabela, _) in tabelas.items():
        tabela.to_sql(nome, con, if_exists="append", index=False)
        print(f"{nome}: {len(tabela)} linhas")
