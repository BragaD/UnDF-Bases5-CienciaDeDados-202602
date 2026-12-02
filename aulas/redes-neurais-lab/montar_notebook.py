"""Monta `redes_neurais_lab.ipynb`, o notebook da aula de laboratório.

A fonte é este arquivo: cada chamada a `texto(...)` vira uma célula de markdown
e cada chamada a `codigo(...)` vira uma célula de código, na ordem em que
aparecem. O notebook é gravado sem saídas; quem executa é a turma, no Colab.

Editou o `.ipynb` direto? Traga a mudança para cá antes de rodar este script,
senão ela se perde.

Uso:  python aulas/redes-neurais-lab/montar_notebook.py
"""

from pathlib import Path

import nbformat

AQUI = Path(__file__).parent
CELULAS = []


def texto(fonte):
    CELULAS.append(nbformat.v4.new_markdown_cell(fonte.strip()))


def codigo(fonte):
    CELULAS.append(nbformat.v4.new_code_cell(fonte.strip()))


texto(r"""
# Laboratório: redes neurais

Três problemas, do menor para o maior.

1. **Três ilhas.** Duas entradas, duas classes. Quantos neurônios a camada oculta precisa ter? E se forem duas ou três camadas mais estreitas?
2. **Três entradas.** A rede decora o ruído dos dados. As regularizações L2 e L1 seguram isso, cada uma do seu jeito.
3. **Dígitos escritos à mão.** Redes densas com 1, 2 e 3 camadas ocultas contra uma rede convolucional: quantos parâmetros cada uma usa e quanto acerta.

Execute as células na ordem (`Shift+Enter`). Cada problema termina com um bloco **Sua vez**, com mudanças para fazer no código.

Os pesos iniciais de toda rede são sorteados. As sementes estão fixas, mas os números podem mudar um pouco de uma máquina para outra.
""")

codigo(r"""
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier

import keras
from keras import layers, regularizers

warnings.filterwarnings("ignore", category=ConvergenceWarning)

AZUL, CEU, NAVY, LARANJA, CINZA = "#2264AF", "#8FCEF1", "#27316E", "#D9480F", "#8A99A5"

plt.rcParams.update(
    {
        "figure.dpi": 100,
        "font.size": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)
pd.set_option("display.precision", 3)
""")


# --------------------------------------------------------------------------
# Problema 1: três ilhas
# --------------------------------------------------------------------------

texto(r"""
## Problema 1: três ilhas

### Os dados

1.500 pontos num quadrado, com duas entradas, `x1` e `x2`. A classe 1 ocupa três áreas que não se tocam: um disco de borda ondulada, uma elipse inclinada e um disco pequeno. O resto do quadrado é classe 0.
""")

codigo(r"""
rng = np.random.default_rng(3)
X = rng.uniform(low=-3, high=3, size=(1500, 2))
x1 = X[:, 0]
x2 = X[:, 1]

# Ilha 1: disco de borda ondulada, com centro em (-1,4; 1,3).
angulo = np.arctan2(x2 - 1.3, x1 + 1.4)
distancia = np.hypot(x1 + 1.4, x2 - 1.3)
ilha_1 = distancia < 1.0 + 0.3 * np.sin(3 * angulo)

# Ilha 2: elipse inclinada, com centro em (1,3; -1,4).
u = (x1 - 1.3) * np.cos(0.7) + (x2 + 1.4) * np.sin(0.7)
v = -(x1 - 1.3) * np.sin(0.7) + (x2 + 1.4) * np.cos(0.7)
ilha_2 = (u / 1.2) ** 2 + (v / 0.6) ** 2 < 1

# Ilha 3: disco de raio 0,7, com centro em (1,8; 1,8).
ilha_3 = (x1 - 1.8) ** 2 + (x2 - 1.8) ** 2 < 0.49

y = (ilha_1 | ilha_2 | ilha_3).astype(int)

X_treino, X_teste, y_treino, y_teste = train_test_split(
    X, y, test_size=0.3, random_state=0, stratify=y
)

pd.DataFrame(
    {
        "pontos": [len(y_treino), len(y_teste)],
        "da classe 1": [int(y_treino.sum()), int(y_teste.sum())],
        "proporção da classe 1": [y_treino.mean(), y_teste.mean()],
    },
    index=["treino", "teste"],
)
""")

codigo(r"""
def desenhar_pontos(ax, X, y):
    ax.scatter(
        X[y == 0, 0],
        X[y == 0, 1],
        s=14,
        facecolor="white",
        edgecolor=NAVY,
        linewidth=0.8,
        label="classe 0",
    )
    ax.scatter(X[y == 1, 0], X[y == 1, 1], s=14, color=NAVY, label="classe 1")
    ax.set(xlim=(-3, 3), ylim=(-3, 3), xlabel="x1", ylabel="x2", aspect="equal")


def desenhar_regiao(ax, rede, titulo):
    # Azul: onde a rede responde 1. Laranja: a fronteira. Pontos: os de treino.
    eixo = np.linspace(-3, 3, 300)
    G1, G2 = np.meshgrid(eixo, eixo)
    grade = np.column_stack([G1.ravel(), G2.ravel()])
    P = rede.predict_proba(grade)[:, 1].reshape(G1.shape)
    ax.contourf(G1, G2, P, levels=[0.5, 1.01], colors=[CEU], alpha=0.6)
    if P.min() < 0.5 < P.max():
        ax.contour(G1, G2, P, levels=[0.5], colors=[LARANJA], linewidths=2)
    desenhar_pontos(ax, X_treino, y_treino)
    ax.set_title(titulo)


fig, ax = plt.subplots(figsize=(6, 6))
desenhar_pontos(ax, X_treino, y_treino)
ax.set_title("Pontos de treino")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, frameon=False)
plt.show()
""")

texto(r"""
### Uma rede com 2 neurônios ocultos, passo a passo

Montar, ajustar no treino, prever no teste, contar os acertos.
""")

codigo(r"""
# 1. Montar a rede: uma camada oculta com 2 neurônios.
rede_2 = MLPClassifier(
    hidden_layer_sizes=(2,),
    activation="tanh",
    solver="lbfgs",
    max_iter=3000,
    random_state=0,
)

# 2. Ajustar aos pontos de treino.
rede_2.fit(X_treino, y_treino)

# 3. Prever a classe dos pontos de teste.
previsao_teste = rede_2.predict(X_teste)

# 4. Contar os acertos.
acertos = int((previsao_teste == y_teste).sum())
print("pontos de teste:", len(y_teste))
print("acertos no teste:", acertos)
print("acurácia no teste:", round(acertos / len(y_teste), 3))
print("proporção da classe 0 no teste:", round(1 - y_teste.mean(), 3))

fig, ax = plt.subplots(figsize=(6, 6))
desenhar_regiao(ax, rede_2, "2 neurônios ocultos")
plt.show()
""")

texto(r"""
Compare a acurácia com a proporção da classe 0: é o que acertaria quem respondesse 0 para todo ponto.

### Cinco partidas para cada rede

O ajuste parte de pesos sorteados, e partidas diferentes chegam a redes diferentes. Para a comparação não depender da sorte de uma partida, `ajustar` faz cinco, com cinco sementes, e fica com a rede de **menor perda no treino**.
""")

codigo(r"""
def ajustar(camadas):
    melhor = None
    for semente in range(5):
        rede = MLPClassifier(
            hidden_layer_sizes=camadas,
            activation="tanh",
            solver="lbfgs",
            max_iter=3000,
            random_state=semente,
        )
        rede.fit(X_treino, y_treino)
        if melhor is None or rede.loss_ < melhor.loss_:
            melhor = rede
    return melhor


def contar_parametros(rede):
    total = 0
    for pesos, vieses in zip(rede.coefs_, rede.intercepts_):
        total = total + pesos.size + vieses.size
    return total


def medir(rede):
    return {
        "parâmetros": contar_parametros(rede),
        "acurácia no treino": rede.score(X_treino, y_treino),
        "acurácia no teste": rede.score(X_teste, y_teste),
        "erros no teste": int((rede.predict(X_teste) != y_teste).sum()),
    }
""")

texto(r"""
### Aumentando a camada oculta

A mesma conta para cada tamanho de camada. Leva cerca de um minuto.
""")

codigo(r"""
tamanhos = [1, 2, 3, 4, 6, 8, 12, 16]
redes_por_tamanho = {}
linhas = []

for n_ocultos in tamanhos:
    rede = ajustar((n_ocultos,))
    redes_por_tamanho[n_ocultos] = rede
    linha = {"neurônios ocultos": n_ocultos}
    linha.update(medir(rede))
    linhas.append(linha)

resultado_tamanhos = pd.DataFrame(linhas).set_index("neurônios ocultos")
resultado_tamanhos
""")

codigo(r"""
fig, eixos = plt.subplots(2, 4, figsize=(18, 9.5))

for ax, n_ocultos in zip(eixos.ravel(), tamanhos):
    erros = resultado_tamanhos.loc[n_ocultos, "erros no teste"]
    desenhar_regiao(
        ax,
        redes_por_tamanho[n_ocultos],
        str(n_ocultos) + " na camada oculta: " + str(erros) + " erros no teste",
    )

plt.tight_layout()
plt.show()
""")

codigo(r"""
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.plot(
    tamanhos,
    1 - resultado_tamanhos["acurácia no treino"],
    marker="o",
    color=CINZA,
    label="treino",
)
ax.plot(
    tamanhos,
    1 - resultado_tamanhos["acurácia no teste"],
    marker="o",
    color=LARANJA,
    label="teste",
)
ax.set(
    xticks=tamanhos,
    xlabel="neurônios na camada oculta",
    ylabel="proporção de erros",
    title="Erro por tamanho da camada oculta",
)
ax.legend(frameon=False)
plt.show()
""")

texto(r"""
A partir de quantos neurônios as três ilhas aparecem separadas? O que as redes menores desenham no lugar?

### As retas da camada oculta

Cada neurônio oculto calcula $z = w_1 x_1 + w_2 x_2 + b$, e os pontos em que $z = 0$ formam uma reta. A rede só consegue dobrar a fronteira perto dessas retas. Abaixo, as 8 retas da rede de 8 neurônios.
""")

codigo(r"""
rede_8 = redes_por_tamanho[8]
# 2 linhas (x1, x2) e 8 colunas (um neurônio por coluna)
pesos_ocultos = rede_8.coefs_[0]
vieses_ocultos = rede_8.intercepts_[0]

eixo = np.linspace(-3, 3, 300)
G1, G2 = np.meshgrid(eixo, eixo)

fig, ax = plt.subplots(figsize=(6.5, 6.5))
desenhar_regiao(ax, rede_8, "As 8 retas da camada oculta")
for j in range(8):
    Z = pesos_ocultos[0, j] * G1 + pesos_ocultos[1, j] * G2 + vieses_ocultos[j]
    ax.contour(
        G1, G2, Z, levels=[0], colors=["#2B8A3E"], linewidths=1.5, linestyles="--"
    )
plt.show()
""")

texto(r"""
### Mais camadas, menos neurônios em cada uma

Agora muda o formato: uma camada larga contra duas ou três mais estreitas. Olhe a coluna de parâmetros junto com a de erros.
""")

codigo(r"""
arquiteturas = [(8,), (8, 8), (6, 6), (4, 4), (5, 5, 5), (4, 4, 4)]
redes_por_arquitetura = {}
linhas = []

for camadas in arquiteturas:
    rede = ajustar(camadas)
    redes_por_arquitetura[camadas] = rede
    linha = {"camadas ocultas": str(camadas)}
    linha.update(medir(rede))
    linhas.append(linha)

resultado_arquiteturas = pd.DataFrame(linhas).set_index("camadas ocultas")
resultado_arquiteturas
""")

codigo(r"""
fig, eixos = plt.subplots(2, 3, figsize=(15, 10.5))

for ax, camadas in zip(eixos.ravel(), arquiteturas):
    parametros = resultado_arquiteturas.loc[str(camadas), "parâmetros"]
    erros = resultado_arquiteturas.loc[str(camadas), "erros no teste"]
    desenhar_regiao(
        ax,
        redes_por_arquitetura[camadas],
        str(camadas) + ": " + str(parametros) + " parâmetros, " + str(erros) + " erros",
    )

plt.tight_layout()
plt.show()
""")

texto(r"""
Compare `(8,)` com `(4, 4)`: quantos parâmetros tem cada uma, e quantos erros? E `(4, 4, 4)`, com mais parâmetros que `(8,)`, resolve?

A primeira camada oculta continua traçando retas no plano de `x1` e `x2`. As camadas seguintes combinam o que a primeira entrega; se ela tem retas de menos, não há o que combinar.

### Sua vez

1. Ajuste `(3, 3, 3, 3)` e `(8, 4)` com `ajustar`, meça com `medir` e desenhe com `desenhar_regiao`.
2. Em `ajustar`, troque `activation="tanh"` por `"relu"` e rode de novo o laço dos tamanhos. O que muda no contorno das ilhas?
3. Troque `range(5)` por `range(1)` em `ajustar`: uma partida só. A rede de 8 neurônios ainda resolve?
4. Mude os dados: acrescente uma quarta ilha à classe 1. Quantos neurônios passam a ser necessários?
""")


# --------------------------------------------------------------------------
# Problema 2: três entradas, com ruído
# --------------------------------------------------------------------------

texto(r"""
## Problema 2: três entradas, com ruído

### Os dados

Três entradas, `x1`, `x2` e `x3`, cada uma entre −2 e 2. A regra é uma tigela: um ponto é da classe 1 quando está **acima** dela, isto é, quando $x_3 > x_1^2 + x_2^2 - 1$. Depois, **10% dos rótulos são trocados** ao acaso: é o ruído.

O treino tem só 300 pontos; o teste, 3.000.
""")

codigo(r"""
def regra(X):
    return (X[:, 2] > X[:, 0] ** 2 + X[:, 1] ** 2 - 1).astype(int)


def gerar(n, semente):
    rng = np.random.default_rng(semente)
    X = rng.uniform(low=-2, high=2, size=(n, 3))
    y_sem_ruido = regra(X)
    trocado = rng.random(n) < 0.10
    y = np.where(trocado, 1 - y_sem_ruido, y_sem_ruido)
    return X, y


X3_treino, y3_treino = gerar(300, semente=1)
X3_teste, y3_teste = gerar(3000, semente=2)

pd.DataFrame(
    {
        "pontos": [len(y3_treino), len(y3_teste)],
        "proporção da classe 1": [y3_treino.mean(), y3_teste.mean()],
        "rótulos que seguem a regra": [
            (y3_treino == regra(X3_treino)).mean(),
            (y3_teste == regra(X3_teste)).mean(),
        ],
    },
    index=["treino", "teste"],
)
""")

texto(r"""
Com 10% de rótulos trocados, nenhuma rede deveria passar de uns 90% de acurácia no teste. Uma rede que acerta bem mais que isso no treino decorou o ruído.

### Três visões

Com três entradas não dá para pintar a região num gráfico só. A saída é cortar: fixa-se uma entrada em 0 e olham-se as outras duas. São três cortes: `x1` × `x2`, `x1` × `x3` e `x2` × `x3`. Em cada painel aparecem só os pontos de treino **próximos do corte** (a entrada fixada entre −0,4 e 0,4), e a linha tracejada é a regra verdadeira.
""")

codigo(r"""
NOMES = ["x1", "x2", "x3"]
# (eixo horizontal, eixo vertical, entrada fixada em 0)
CORTES = [(0, 1, 2), (0, 2, 1), (1, 2, 0)]


def desenhar_corte(ax, rede, horizontal, vertical, fixada):
    eixo = np.linspace(-2, 2, 200)
    G1, G2 = np.meshgrid(eixo, eixo)
    grade = np.zeros((G1.size, 3))
    grade[:, horizontal] = G1.ravel()
    grade[:, vertical] = G2.ravel()

    if rede is not None:
        P = rede.predict(grade, verbose=0).reshape(G1.shape)
        ax.contourf(G1, G2, P, levels=[0.5, 1.01], colors=[CEU], alpha=0.6)
        if P.min() < 0.5 < P.max():
            ax.contour(G1, G2, P, levels=[0.5], colors=[LARANJA], linewidths=2)

    verdade = regra(grade).reshape(G1.shape)
    ax.contour(
        G1, G2, verdade, levels=[0.5], colors=[CINZA], linewidths=1.5, linestyles="--"
    )

    perto = np.abs(X3_treino[:, fixada]) < 0.4
    Xp = X3_treino[perto]
    yp = y3_treino[perto]
    ax.scatter(
        Xp[yp == 0, horizontal],
        Xp[yp == 0, vertical],
        s=22,
        facecolor="white",
        edgecolor=NAVY,
        linewidth=0.9,
    )
    ax.scatter(Xp[yp == 1, horizontal], Xp[yp == 1, vertical], s=22, color=NAVY)
    ax.set(
        xlim=(-2, 2),
        ylim=(-2, 2),
        xlabel=NOMES[horizontal],
        ylabel=NOMES[vertical],
        aspect="equal",
    )
    ax.set_title(
        NOMES[horizontal] + " × " + NOMES[vertical] + "   (" + NOMES[fixada] + " = 0)"
    )


def tres_visoes(rede, titulo):
    fig, eixos = plt.subplots(1, 3, figsize=(15, 5))
    for ax, (horizontal, vertical, fixada) in zip(eixos, CORTES):
        desenhar_corte(ax, rede, horizontal, vertical, fixada)
    fig.suptitle(titulo, fontsize=14)
    plt.tight_layout()
    plt.show()


tres_visoes(
    None, "Pontos de treino perto de cada corte, e a regra verdadeira (tracejada)"
)
""")

texto(r"""
### A primeira rede no Keras, passo a passo

O `MLPClassifier` só tem a penalidade L2. Para ter também a L1, a rede passa a ser montada no **Keras**, camada por camada. `Dense(64, activation="relu")` é uma camada de 64 neurônios, cada um ligado a todas as saídas da camada anterior.

O ajuste é por **gradiente descendente**. A cada lote de 32 pontos, calcula-se o gradiente $g$ da perda em relação a cada peso $w$, e o peso anda contra ele, com a taxa de aprendizado $\rho$:

$$w \leftarrow w - \rho \, g$$

No Keras, é o otimizador `SGD`.
""")

codigo(r"""
keras.utils.set_random_seed(0)

# 1. Montar a rede: 3 entradas, duas camadas ocultas de 64 neurônios, 1 saída.
rede_livre = keras.Sequential(
    [
        keras.Input(shape=(3,)),
        layers.Dense(64, activation="relu"),
        layers.Dense(64, activation="relu"),
        layers.Dense(1, activation="sigmoid"),
    ]
)

rede_livre.summary()
""")

codigo(r"""
# 2. Dizer como ela será ajustada: o otimizador (gradiente descendente, com taxa 0,1), a perda e o que medir.
rede_livre.compile(
    optimizer=keras.optimizers.SGD(learning_rate=0.1),
    loss="binary_crossentropy",
    metrics=["accuracy"],
)

# 3. Ajustar aos pontos de treino: 1.000 passadas pelos dados, em lotes de 32. Leva alguns segundos.
historico_sgd = rede_livre.fit(X3_treino, y3_treino, epochs=1000, batch_size=32, verbose=0)

# 4. Medir a acurácia no treino e no teste.
perda_treino, acuracia_treino = rede_livre.evaluate(X3_treino, y3_treino, verbose=0)
perda_teste, acuracia_teste = rede_livre.evaluate(X3_teste, y3_teste, verbose=0)
print("acurácia no treino:", round(acuracia_treino, 3))
print("acurácia no teste: ", round(acuracia_teste, 3))
""")

codigo(r"""
tres_visoes(rede_livre, "Sem regularização")
""")

texto(r"""
Compare a fronteira laranja com a tracejada. Onde a rede criou pedaços de região em volta de um ou dois pontos?

### Outro otimizador: o Adam

O gradiente descendente dá o passo $\rho \, g$: o mesmo $\rho$ para todos os pesos, e só o gradiente do lote atual. O **Adam** guarda, para cada peso, duas médias que ele atualiza a cada lote: a do gradiente, $m$, e a do gradiente ao quadrado, $v$.

$$m \leftarrow \beta_1 m + (1 - \beta_1)\, g \qquad\qquad v \leftarrow \beta_2 v + (1 - \beta_2)\, g^2$$

$$\hat{m} = \frac{m}{1 - \beta_1^t} \qquad\qquad \hat{v} = \frac{v}{1 - \beta_2^t}$$

$$w \leftarrow w - \rho \, \frac{\hat{m}}{\sqrt{\hat{v}} + \epsilon}$$

- $m$ é o gradiente com memória: lotes que puxam para lados opostos se cancelam, lotes que concordam se somam.
- Dividir por $\sqrt{\hat{v}}$ dá a cada peso o seu próprio tamanho de passo: peso de gradiente pequeno anda mais, peso de gradiente grande anda menos.
- $\hat{m}$ e $\hat{v}$ corrigem o começo, quando as médias ainda estão perto de zero; $t$ é o número do lote.

No Keras, $\beta_1 = 0{,}9$, $\beta_2 = 0{,}999$, $\epsilon = 10^{-7}$ e $\rho = 0{,}001$ são os valores padrão do `Adam`.

A mesma rede, os mesmos pesos iniciais, as mesmas 1.000 épocas. Só muda o otimizador.
""")

codigo(r"""
keras.utils.set_random_seed(0)

# 1. Montar a rede: a mesma de antes.
rede_adam = keras.Sequential(
    [
        keras.Input(shape=(3,)),
        layers.Dense(64, activation="relu"),
        layers.Dense(64, activation="relu"),
        layers.Dense(1, activation="sigmoid"),
    ]
)

# 2. Dizer como ela será ajustada: agora com o Adam.
rede_adam.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.001),
    loss="binary_crossentropy",
    metrics=["accuracy"],
)

# 3. Ajustar aos pontos de treino.
historico_adam = rede_adam.fit(X3_treino, y3_treino, epochs=1000, batch_size=32, verbose=0)

# 4. Medir a acurácia no treino e no teste, das duas redes.
linhas = []
for nome, rede in [("gradiente descendente (SGD)", rede_livre), ("Adam", rede_adam)]:
    perda_treino, acuracia_treino = rede.evaluate(X3_treino, y3_treino, verbose=0)
    perda_teste, acuracia_teste = rede.evaluate(X3_teste, y3_teste, verbose=0)
    linhas.append(
        {
            "otimizador": nome,
            "perda no treino": perda_treino,
            "acurácia no treino": acuracia_treino,
            "acurácia no teste": acuracia_teste,
        }
    )

pd.DataFrame(linhas).set_index("otimizador")
""")

codigo(r"""
epocas = range(1, 1001)

fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(epocas, historico_sgd.history["loss"], color=AZUL, linewidth=1.5, label="gradiente descendente (SGD)")
ax.plot(epocas, historico_adam.history["loss"], color=LARANJA, linewidth=1.5, label="Adam")
ax.set(
    yscale="log",
    xlabel="época",
    ylabel="perda no treino",
    title="Perda no treino a cada época",
)
ax.legend(frameon=False)
plt.show()
""")

codigo(r"""
tres_visoes(rede_adam, "Sem regularização, com o Adam")
""")

texto(r"""
Qual otimizador leva a perda no treino mais para baixo nas mesmas 1.000 épocas? E qual acerta mais no teste? Num treino com 10% de rótulos trocados, perda perto de zero quer dizer que a rede acertou também os rótulos errados.

As redes seguintes voltam ao gradiente descendente.

### A mesma rede com L2 e com L1

A regularização soma uma penalidade à perda, calculada sobre os pesos $w$ de cada camada:

- **L2:** $\lambda \sum w^2$. Pesos grandes custam caro.
- **L1:** $\lambda \sum |w|$. Todo peso diferente de zero custa.

No Keras, a penalidade entra em cada camada, pelo argumento `kernel_regularizer`. O resto não muda: mesmo otimizador, mesma taxa, mesmas 1.000 épocas.
""")

codigo(r"""
def criar_rede(regularizador):
    rede = keras.Sequential(
        [
            keras.Input(shape=(3,)),
            layers.Dense(64, activation="relu", kernel_regularizer=regularizador),
            layers.Dense(64, activation="relu", kernel_regularizer=regularizador),
            layers.Dense(1, activation="sigmoid"),
        ]
    )
    rede.compile(
        optimizer=keras.optimizers.SGD(learning_rate=0.1),
        loss="binary_crossentropy",
        metrics=["accuracy"],
    )
    return rede


# A rede com L2, pelos mesmos passos.
keras.utils.set_random_seed(0)
rede_l2 = criar_rede(regularizers.l2(0.003))
rede_l2.fit(X3_treino, y3_treino, epochs=1000, batch_size=32, verbose=0)

# A rede com L1.
keras.utils.set_random_seed(0)
rede_l1 = criar_rede(regularizers.l1(0.001))
rede_l1.fit(X3_treino, y3_treino, epochs=1000, batch_size=32, verbose=0)

redes_3 = {
    "sem regularização": rede_livre,
    "L2 (λ = 0,003)": rede_l2,
    "L1 (λ = 0,001)": rede_l1,
}
""")

codigo(r"""
linhas = []
for nome, rede in redes_3.items():
    previsao_treino = (rede.predict(X3_treino, verbose=0).ravel() > 0.5).astype(int)
    previsao_teste = (rede.predict(X3_teste, verbose=0).ravel() > 0.5).astype(int)
    linhas.append(
        {
            "rede": nome,
            "acurácia no treino": (previsao_treino == y3_treino).mean(),
            "acurácia no teste": (previsao_teste == y3_teste).mean(),
        }
    )

resultado_regularizacao = pd.DataFrame(linhas).set_index("rede")
resultado_regularizacao["treino − teste"] = (
    resultado_regularizacao["acurácia no treino"]
    - resultado_regularizacao["acurácia no teste"]
)
resultado_regularizacao
""")

codigo(r"""
fig, eixos = plt.subplots(3, 3, figsize=(15, 15.5))

for linha_de_eixos, (nome, rede) in zip(eixos, redes_3.items()):
    for ax, (horizontal, vertical, fixada) in zip(linha_de_eixos, CORTES):
        desenhar_corte(ax, rede, horizontal, vertical, fixada)
        ax.set_title(nome + "\n" + ax.get_title())

plt.tight_layout()
plt.show()
""")

texto(r"""
### O que cada penalidade faz com os pesos

As três redes têm a mesma quantidade de pesos. Um peso com $|w|$ abaixo de 0,01 quase não muda a resposta da rede; a tabela conta, em cada rede, quantos passam disso. O gráfico mostra os 1.000 maiores pesos de cada uma, em valor absoluto e em escala logarítmica.
""")

codigo(r"""
def todos_os_pesos(rede):
    # get_weights devolve pesos, vieses, pesos, vieses...: os pesos estão nas posições pares.
    matrizes = rede.get_weights()[0::2]
    return np.concatenate([matriz.ravel() for matriz in matrizes])


linhas = []
for nome, rede in redes_3.items():
    pesos = todos_os_pesos(rede)
    linhas.append(
        {
            "rede": nome,
            "pesos": len(pesos),
            "soma de |w|": np.abs(pesos).sum(),
            "maior |w|": np.abs(pesos).max(),
            "pesos com |w| > 0,01": int((np.abs(pesos) > 0.01).sum()),
            "proporção com |w| > 0,01": (np.abs(pesos) > 0.01).mean(),
        }
    )

pd.DataFrame(linhas).set_index("rede")
""")

codigo(r"""
cores = {"sem regularização": CINZA, "L2 (λ = 0,003)": AZUL, "L1 (λ = 0,001)": LARANJA}

fig, ax = plt.subplots(figsize=(8, 4.5))
for nome, rede in redes_3.items():
    tamanhos_dos_pesos = np.sort(np.abs(todos_os_pesos(rede)))[::-1][:1000]
    ax.plot(
        range(1, len(tamanhos_dos_pesos) + 1),
        tamanhos_dos_pesos,
        color=cores[nome],
        linewidth=2,
        label=nome,
    )
ax.axhline(0.01, color=NAVY, linewidth=1, linestyle=":")
ax.set(
    yscale="log",
    ylim=(1e-4, 10),
    xlabel="pesos, do maior para o menor",
    ylabel="|w|",
    title="Os 1.000 maiores pesos de cada rede",
)
ax.legend(frameon=False)
plt.show()
""")

texto(r"""
Quantos pesos cada rede usa de fato? Com qual penalidade a rede resolve o problema com menos pesos?

### Sua vez

1. Multiplique o λ da L2 por 10 (`regularizers.l2(0.03)`) e depois divida por 10. O que acontece com a acurácia no treino e no teste, e com as três visões?
2. Faça o mesmo com a L1.
3. Use as duas juntas: `regularizers.l1_l2(l1=0.001, l2=0.003)`.
4. Sem regularização, troque as camadas de 64 por camadas de 4 neurônios. Rede pequena também é um jeito de não decorar o ruído?
5. Gere um treino com 3.000 pontos (`gerar(3000, semente=1)`) e ajuste a rede sem regularização. Ela ainda decora?
6. Sem regularização, ajuste por 100 épocas em vez de 1.000. Parar cedo também segura a rede?
7. Ajuste as redes com L2 e com L1 usando o Adam no lugar do `SGD` (em `criar_rede`). A contagem de pesos com $|w| > 0{,}01$ muda?
""")


# --------------------------------------------------------------------------
# Problema 3: dígitos escritos à mão
# --------------------------------------------------------------------------

texto(r"""
## Problema 3: dígitos escritos à mão

### Os dados

O MNIST: 60.000 imagens de treino e 10.000 de teste, cada uma com 28 × 28 pixels em tons de cinza e o dígito (0 a 9) que ela mostra. Os pixels vêm de 0 a 255 e são divididos por 255, para ficarem entre 0 e 1.
""")

codigo(r"""
(imagens_treino, digitos_treino), (imagens_teste, digitos_teste) = (
    keras.datasets.mnist.load_data()
)

imagens_treino = imagens_treino / 255.0
imagens_teste = imagens_teste / 255.0

print("imagens de treino:", imagens_treino.shape)
print("imagens de teste: ", imagens_teste.shape)

fig, eixos = plt.subplots(1, 10, figsize=(14, 1.8))
for ax, imagem, digito in zip(eixos, imagens_treino, digitos_treino):
    ax.imshow(imagem, cmap="gray_r")
    ax.set_title(str(digito))
    ax.axis("off")
plt.show()
""")

texto(r"""
### Rede densa com 1 camada oculta, passo a passo

`Flatten` desmancha a imagem numa fila de 784 pixels. A camada oculta tem 128 neurônios, e a saída tem 10, um por dígito, com a `softmax`.
""")

codigo(r"""
keras.utils.set_random_seed(0)

# 1. Montar a rede.
densa_1 = keras.Sequential(
    [
        keras.Input(shape=(28, 28)),
        layers.Flatten(),
        layers.Dense(128, activation="relu"),
        layers.Dense(10, activation="softmax"),
    ]
)

densa_1.summary()
""")

texto(r"""
Confira a coluna `Param #` na mão: cada um dos 128 neurônios tem 784 pesos e 1 viés, $128 \times 785 = 100.480$; cada uma das 10 saídas tem 128 pesos e 1 viés, $10 \times 129 = 1.290$.
""")

codigo(r"""
# 2. Dizer como ela será ajustada.
densa_1.compile(
    optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"]
)

# 3. Ajustar: 5 passadas pelas 60.000 imagens, em lotes de 128.
densa_1.fit(imagens_treino, digitos_treino, epochs=5, batch_size=128, verbose=2)

# 4. Medir a acurácia nas 10.000 imagens de teste.
perda_teste, acuracia_teste = densa_1.evaluate(imagens_teste, digitos_teste, verbose=0)
print()
print("parâmetros:", densa_1.count_params())
print("acurácia no teste:", round(acuracia_teste, 4))
print("imagens de teste erradas:", round((1 - acuracia_teste) * len(digitos_teste)))
""")

texto(r"""
### Duas e três camadas ocultas

Os mesmos passos, numa função: recebe a lista de camadas do meio, monta a rede, ajusta e mede.
""")

codigo(r"""
def ajustar_e_medir(nome, camadas):
    keras.utils.set_random_seed(0)
    rede = keras.Sequential(
        [keras.Input(shape=(28, 28))]
        + camadas
        + [layers.Dense(10, activation="softmax")]
    )
    rede.compile(
        optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"]
    )
    rede.fit(imagens_treino, digitos_treino, epochs=5, batch_size=128, verbose=0)
    perda_teste, acuracia_teste = rede.evaluate(imagens_teste, digitos_teste, verbose=0)
    linha = {
        "rede": nome,
        "parâmetros": rede.count_params(),
        "acurácia no teste": acuracia_teste,
        "imagens de teste erradas": round((1 - acuracia_teste) * len(digitos_teste)),
    }
    return rede, linha


linhas_mnist = [
    {
        "rede": "densa, 1 camada (128)",
        "parâmetros": densa_1.count_params(),
        "acurácia no teste": acuracia_teste,
        "imagens de teste erradas": round((1 - acuracia_teste) * len(digitos_teste)),
    }
]

densa_2, linha = ajustar_e_medir(
    "densa, 2 camadas (128, 64)",
    [
        layers.Flatten(),
        layers.Dense(128, activation="relu"),
        layers.Dense(64, activation="relu"),
    ],
)
linhas_mnist.append(linha)

densa_3, linha = ajustar_e_medir(
    "densa, 3 camadas (128, 64, 32)",
    [
        layers.Flatten(),
        layers.Dense(128, activation="relu"),
        layers.Dense(64, activation="relu"),
        layers.Dense(32, activation="relu"),
    ],
)
linhas_mnist.append(linha)

pd.DataFrame(linhas_mnist).set_index("rede")
""")

texto(r"""
Quase todos os parâmetros das três redes estão no mesmo lugar: na primeira camada, que liga cada um dos 784 pixels a cada um dos 128 neurônios.

### Uma rede convolucional no início

Uma camada **convolucional** troca essa ligação de todos com todos por **filtros** pequenos. Um filtro é uma grade de pesos, por exemplo de 3 × 3, que transforma uma imagem em outra. À esquerda, uma foto; à direita, a mesma foto depois de um filtro que responde forte onde há uma borda e fica perto de zero onde a imagem é lisa.

<img src="https://raw.githubusercontent.com/BragaD/UnDF-Bases5-CienciaDeDados-202602/main/aulas/redes-neurais-lab/imagens/valvula-original.png" width="360"> <img src="https://raw.githubusercontent.com/BragaD/UnDF-Bases5-CienciaDeDados-202602/main/aulas/redes-neurais-lab/imagens/valvula-sobel.png" width="360">

<sub>Fotos: Simpsons contributor, <a href="https://commons.wikimedia.org/wiki/File:Valve_original_(1).PNG">Wikimedia Commons</a>, CC BY-SA 3.0.</sub>

A conta é sempre a mesma. O filtro pousa sobre um quadrado de 3 × 3 da imagem, multiplica cada pixel pelo peso que está em cima dele e soma tudo: esse número é um pixel da saída. Depois anda uma posição e repete, até cobrir a imagem.

<img src="https://raw.githubusercontent.com/BragaD/UnDF-Bases5-CienciaDeDados-202602/main/aulas/redes-neurais-lab/imagens/convolucao-com-numeros.gif" width="420">

<sub>Animação: Michael Plotke, <a href="https://commons.wikimedia.org/wiki/File:2D_Convolution_Animation.gif">Wikimedia Commons</a>, CC BY-SA 3.0.</sub>

Um filtro de 3 × 3 tem 9 pesos e 1 viés, e os mesmos 10 números são usados em todas as posições da imagem. Na foto acima, os pesos do filtro foram escolhidos à mão. Numa rede convolucional, eles são **aprendidos**, como qualquer outro peso.
""")

texto(r"""
As duas camadas novas:

- `Conv2D(8, 3)`: 8 filtros de 3 × 3. A saída são 8 imagens, uma por filtro.
- `MaxPooling2D(2)`: fica com o maior valor de cada quadrado de 2 × 2, o que reduz a imagem à metade em cada lado.

<img src="https://raw.githubusercontent.com/BragaD/UnDF-Bases5-CienciaDeDados-202602/main/aulas/redes-neurais-lab/imagens/max-pooling-2x2.png" width="380">

<sub>Figura: Aphex34, <a href="https://commons.wikimedia.org/wiki/File:Max_pooling.png">Wikimedia Commons</a>, CC BY-SA 4.0.</sub>

Depois de duas rodadas de filtro e redução, o que sobra é pequeno, e só então entram as camadas densas. A figura abaixo é a LeNet-5, uma rede desse mesmo formato: em `6@28x28`, leia 6 imagens de 28 × 28, uma por filtro. A rede da próxima célula tem a mesma sequência de camadas, com outros tamanhos.

<img src="https://raw.githubusercontent.com/BragaD/UnDF-Bases5-CienciaDeDados-202602/main/aulas/redes-neurais-lab/imagens/lenet5-arquitetura.png" width="900">

<sub>Figura: Zhang, Lipton, Li e Smola, <a href="https://github.com/d2l-ai/d2l-en/blob/master/img/lenet.svg">Dive into Deep Learning</a>, CC BY-SA 4.0.</sub>
""")

codigo(r"""
keras.utils.set_random_seed(0)

convolucional = keras.Sequential(
    [
        keras.Input(shape=(28, 28)),
        layers.Reshape((28, 28, 1)),  # a imagem com 1 canal (tons de cinza)
        layers.Conv2D(8, 3, activation="relu"),
        layers.MaxPooling2D(2),
        layers.Conv2D(16, 3, activation="relu"),
        layers.MaxPooling2D(2),
        layers.Flatten(),
        layers.Dense(32, activation="relu"),
        layers.Dense(10, activation="softmax"),
    ]
)

convolucional.summary()
""")

texto(r"""
Veja em `Output Shape` a imagem encolhendo de camada em camada, e em `Param #` quanto custa cada camada convolucional. Onde está a maior parte dos parâmetros desta rede?
""")

codigo(r"""
convolucional.compile(
    optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"]
)
convolucional.fit(imagens_treino, digitos_treino, epochs=5, batch_size=128, verbose=2)

perda_teste_conv, acuracia_teste_conv = convolucional.evaluate(
    imagens_teste, digitos_teste, verbose=0
)

linhas_mnist.append(
    {
        "rede": "convolucional (8, 16) + densa (32)",
        "parâmetros": convolucional.count_params(),
        "acurácia no teste": acuracia_teste_conv,
        "imagens de teste erradas": round(
            (1 - acuracia_teste_conv) * len(digitos_teste)
        ),
    }
)

resultado_mnist = pd.DataFrame(linhas_mnist).set_index("rede")
resultado_mnist
""")

codigo(r"""
cores_das_redes = [AZUL, AZUL, AZUL, LARANJA]

fig, (ax_parametros, ax_erros) = plt.subplots(1, 2, figsize=(14, 3.8), sharey=True)

ax_parametros.barh(
    resultado_mnist.index, resultado_mnist["parâmetros"], color=cores_das_redes
)
for posicao, valor in enumerate(resultado_mnist["parâmetros"]):
    ax_parametros.annotate(
        f"{valor:,}".replace(",", "."),
        (valor, posicao),
        xytext=(4, 0),
        textcoords="offset points",
        va="center",
    )
ax_parametros.set(
    title="Parâmetros", xlim=(0, resultado_mnist["parâmetros"].max() * 1.18)
)
ax_parametros.invert_yaxis()

ax_erros.barh(
    resultado_mnist.index,
    resultado_mnist["imagens de teste erradas"],
    color=cores_das_redes,
)
for posicao, valor in enumerate(resultado_mnist["imagens de teste erradas"]):
    ax_erros.annotate(
        str(valor),
        (valor, posicao),
        xytext=(4, 0),
        textcoords="offset points",
        va="center",
    )
ax_erros.set(
    title="Imagens de teste erradas, de 10.000",
    xlim=(0, resultado_mnist["imagens de teste erradas"].max() * 1.12),
)

plt.tight_layout()
plt.show()
""")

texto(r"""
### O que os filtros enxergam

Cada filtro produz uma imagem, que mostra onde o padrão dele apareceu. A captura abaixo é de outra rede, parecida com a deste notebook, recebendo um 9 desenhado à mão: as 8 imagens que saem da primeira convolução (`conv1`), as mesmas depois da redução (`pool1`), as 16 da segunda convolução (`conv2`) e, na última linha, os 8 filtros aprendidos.

<img src="https://raw.githubusercontent.com/BragaD/UnDF-Bases5-CienciaDeDados-202602/main/aulas/redes-neurais-lab/imagens/mnist-digito-mapas-de-ativacao.png" width="800">

<sub>Captura de tela: makarov-mm, <a href="https://github.com/makarov-mm/cnn-digit-vis">cnn-digit-vis</a>, licença MIT.</sub>

Agora com a rede que você acabou de ajustar. Em cima, os 8 filtros de 3 × 3 que a primeira camada convolucional aprendeu (azul é peso positivo, vermelho é negativo). Embaixo, a resposta de cada filtro a uma imagem de teste: as 8 imagens que saem da primeira camada.
""")

codigo(r"""
primeira_convolucao = convolucional.layers[1]
# formato (3, 3, 1, 8): um filtro por posição do último eixo
filtros = primeira_convolucao.get_weights()[0]

# Uma rede só com o começo da convolucional, para ver o que sai da primeira camada.
ate_a_primeira_convolucao = keras.Sequential(
    [keras.Input(shape=(28, 28)), convolucional.layers[0], primeira_convolucao]
)
imagem = imagens_teste[0]
# formato (26, 26, 8)
respostas = ate_a_primeira_convolucao.predict(imagem.reshape(1, 28, 28), verbose=0)[0]

limite = np.abs(filtros).max()

fig, eixos = plt.subplots(2, 9, figsize=(16, 4))
eixos[0, 0].axis("off")
eixos[1, 0].imshow(imagem, cmap="gray_r")
eixos[1, 0].set_title("a imagem")
eixos[1, 0].axis("off")
for j in range(8):
    eixos[0, j + 1].imshow(filtros[:, :, 0, j], cmap="RdBu", vmin=-limite, vmax=limite)
    eixos[0, j + 1].set_title("filtro " + str(j + 1))
    eixos[0, j + 1].axis("off")
    eixos[1, j + 1].imshow(respostas[:, :, j], cmap="gray_r")
    eixos[1, j + 1].axis("off")
plt.tight_layout()
plt.show()
""")

texto(r"""
### Em redes maiores

Com dígitos de 28 × 28 e duas camadas convolucionais, os filtros não passam de traços e bordas. Em redes com dezenas de camadas, treinadas com fotos, cada camada combina o que a anterior detectou. A figura mostra o padrão que mais ativa alguns filtros de uma rede dessas, a GoogLeNet. Da esquerda para a direita, das primeiras camadas para as últimas: bordas, texturas, padrões, partes de objetos e objetos.

<img src="https://raw.githubusercontent.com/BragaD/UnDF-Bases5-CienciaDeDados-202602/main/aulas/redes-neurais-lab/imagens/distill-bordas-a-objetos.jpg" width="600">

<sub>Figura: Olah, Mordvintsev e Schubert, <a href="https://distill.pub/2017/feature-visualization/">Feature Visualization</a>, Distill, 2017, CC BY 4.0.</sub>
""")

texto(r"""
### Sua vez

1. Tire a camada `Dense(32)` da convolucional. Quantos parâmetros sobram, e quanto ela acerta?
2. Dobre os filtros: `Conv2D(16, 3)` e `Conv2D(32, 3)`. Compare parâmetros e erros com a tabela.
3. Monte uma rede densa com a mesma quantidade de parâmetros da convolucional (uma camada oculta de 18 neurônios chega perto). Quanto ela acerta?
4. Ache imagens de teste que a densa de 1 camada erra e a convolucional acerta, e desenhe algumas com `plt.imshow`.
5. Ajuste por 15 épocas em vez de 5, passando `validation_split=0.1` ao `fit`. A acurácia de validação continua subindo até o fim?
""")



def main():
    nb = nbformat.v4.new_notebook()
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    nb.metadata["colab"] = {"provenance": [], "toc_visible": True}
    nb.cells = CELULAS
    for i, celula in enumerate(nb.cells):
        celula["id"] = f"c{i:03d}"
    destino = AQUI / "redes_neurais_lab.ipynb"
    nbformat.write(nb, destino)
    print(f"{destino.name}: {len(nb.cells)} células")


if __name__ == "__main__":
    main()
