DROP TABLE IF EXISTS pedidos, lojas, marcas, clientes CASCADE;

CREATE TABLE clientes (
    id_cliente bigint PRIMARY KEY
);

CREATE TABLE marcas (
    id_marca integer PRIMARY KEY,
    nome     text NOT NULL UNIQUE
);

CREATE TABLE lojas (
    id_loja  bigint PRIMARY KEY,
    nome     text NOT NULL UNIQUE,
    cidade   text NOT NULL,
    id_marca integer NOT NULL REFERENCES marcas (id_marca)
);

CREATE TABLE pedidos (
    id_pedido           bigint PRIMARY KEY,
    id_cliente          bigint NOT NULL REFERENCES clientes (id_cliente),
    id_loja             bigint NOT NULL REFERENCES lojas (id_loja),
    data                date NOT NULL,
    tempo_preparo       double precision,
    preparacao_atrasada boolean NOT NULL,
    nota                double precision CHECK (nota BETWEEN 1 AND 5)
);

CREATE INDEX idx_lojas_marca     ON lojas   (id_marca);
CREATE INDEX idx_pedidos_cliente ON pedidos (id_cliente);
CREATE INDEX idx_pedidos_loja    ON pedidos (id_loja);
CREATE INDEX idx_pedidos_data    ON pedidos (data);
