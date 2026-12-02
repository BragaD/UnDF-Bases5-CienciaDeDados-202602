# Aula de laboratório: redes neurais

Um notebook para a turma executar e modificar no Colab, com pouco texto e três
problemas:

1. **Três ilhas** (2 entradas, `MLPClassifier`): quantos neurônios a camada
   oculta precisa ter, e o que muda com duas ou três camadas mais estreitas.
2. **Três entradas com ruído** (Keras): as regiões de decisão em três cortes de
   duas variáveis, sem regularização, com L2 e com L1.
3. **MNIST** (Keras): redes densas com 1, 2 e 3 camadas ocultas contra uma rede
   convolucional, em parâmetros e em erros no teste.

## Arquivos

| arquivo | o que é |
|---|---|
| `montar_notebook.py` | a fonte: cada `texto(...)` e `codigo(...)` vira uma célula |
| | (editou o `.ipynb` direto? traga a mudança para o script antes de rodá-lo) |
| `redes_neurais_lab.ipynb` | o notebook derivado, gravado sem saídas |

Mudou a aula? Edite `montar_notebook.py` e rode, da raiz:

```bash
.venv/bin/python aulas/redes-neurais-lab/montar_notebook.py
```

## Keras: no `.venv`, fora do container

Os problemas 2 e 3 usam o Keras (com TensorFlow), que o Colab já traz. No
repositório ele é o grupo de dependências `aulas` do `pyproject.toml`, que o
container do livro não instala:

```bash
uv sync --group aulas
```

Um `uv sync` sem o `--group` tira o Keras do `.venv` de novo. Nenhum chunk de
`content/` pode importar `keras` nem `tensorflow`.

O problema 2 é ajustado com gradiente descendente (`SGD`, taxa 0,1, 1.000
épocas), e traz uma rede sem regularização ajustada com o Adam (taxa 0,001)
para comparar os dois; o problema 3 usa `adam`.

## O que foi medido ao desenhar os problemas

Os valores abaixo saíram de uma execução completa no `.venv` (117 s num Mac,
sem GPU) e mudam um pouco de máquina para máquina; por isso o notebook não cita
nenhum.

- **Problema 1**, melhor de cinco partidas, erros nos 450 pontos de teste:
  6 neurônios, 32; 8 neurônios, 7; 16 neurônios, 6. `(8,)` tem 33 parâmetros
  e 7 erros; `(4, 4)` tem 37 e 24 erros; `(4, 4, 4)` tem 57 e 20 erros;
  `(6, 6)` tem 67 e 4 erros.
- **Problema 2**, acurácia de treino e de teste: sem regularização, 0,957 e
  0,834; L2 com λ = 0,003, 0,910 e 0,845; L1 com λ = 0,001, 0,903 e 0,847.
  Pesos com |w| > 0,01: 4.217, 2.149 e 184, de 4.352. Com 300 épocas em vez de
  1.000, a rede sem regularização ainda não decorou (0,913 e 0,852).
  Com o Adam, sem regularização: perda no treino de 0,020 contra 0,105 do
  gradiente descendente, acurácia de 1,000 no treino e 0,826 no teste.
- **Problema 3**, parâmetros e erros nas 10.000 imagens de teste: densas com
  101.770, 109.386 e 111.146 parâmetros, 266, 286 e 317 erros; convolucional
  com 14.410 parâmetros, 168 erros.

Mexeu nos dados, nas sementes ou nos λ? Execute tudo de novo e confira se as
perguntas do notebook ainda fazem sentido.
