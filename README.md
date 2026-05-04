# Projeto 2 — Computação Gráfica (SCC0250)

Cenário 3D interativo desenvolvido em Python com OpenGL 3.3+ (pipeline moderno com shaders GLSL).

## Alunos
- Ayrton da Costa Ganem Filho - 14560190
- Pedro Henrique Ferreira Silva - 14677526

## Descrição da Cena

A cena representa uma **sala de aula durante uma greve universitária**, com dois ambientes conectados:

**Ambiente interno — Sala de aula:**
- Professor na frente da sala usando chapéu, com mesa
- 6 alunos sentados em mesas assistindo à aula

**Ambiente externo — Greve:**
- 8 grevistas do lado de fora olhando para a sala
- Cadeiras empilhadas bloqueando a entrada (barricada)
- Caixa de som perto dos grevistas
- Guarda na porta olhando para os grevistas
- Skybox com textura de céu

## Modelos 3D Utilizados

| #  | Modelo          | Localização | Arquivo .obj                                         |
|----|-----------------|-------------|------------------------------------------------------|
| 1  | Mesa            | Interior    | `obj_files/mesa/`                                    |
| 2  | Cadeira         | Barricada   | `obj_files/cadeira/`                                 |
| 3  | Professor       | Interior    | `obj_files/professor/`                               |
| 4  | Chapéu          | Interior    | `obj_files/chapeu/`                                  |
| 5  | Aluno           | Interior    | `obj_files/aluno/`                                   |
| 6  | Grevista Tipo 1 | Exterior    | `obj_files/grevista/tipo1/`                          |
| 7  | Grevista Tipo 2 | Exterior    | `obj_files/grevista/tipo2/`                          |
| 8  | Caixa de Som    | Exterior    | `obj_files/caixa_som/`                               |
| 9  | Guarda          | Porta       | `obj_files/guarda/`                                  |
| 10 | Porta           | Entrada     | `obj_files/porta/`                                   |

## Pré-requisitos

- Python 3.x
- Bibliotecas: `PyOpenGL`, `glfw`, `Pillow`, `PyGLM`, `numpy`

## Como Executar

```bash
# Criar e ativar ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# Instalar dependências
pip install PyOpenGL glfw Pillow PyGLM numpy

# Executar
python main.py
```

## Controles

| Tecla           | Ação                                    |
|-----------------|-----------------------------------------|
| W / A / S / D   | Movimentar câmera                       |
| Q / E           | Descer / Subir câmera                   |
| Setas ← → ↑ ↓   | Rotacionar câmera                       |
| 1 / 2           | Diminuir / Aumentar escala do chapéu    |
| 3 / 4           | Mover professor para esquerda / direita |
| 5 / 6           | Fechar / Abrir a porta                  |
| P               | Alternar wireframe / sólido             |
| ESC             | Sair                                    |

## Estrutura do Projeto

```
projeto2/
├── main.py                 # Código principal — inicialização, layout e loop de renderização
├── load_utils.py           # Parser de arquivos Wavefront (.obj)
├── shader_s.py             # Classe utilitária para compilar e gerenciar shaders GLSL
├── vertex_shader.vs        # Vertex shader (transformações MVP)
├── fragment_shader.fs      # Fragment shader (textura ou cor sólida)
├── primitive_cube.obj      # Primitiva: cubo unitário (paredes)
├── primitive_plane.obj     # Primitiva: plano unitário (pisos, teto)
├── primitive_sphere.obj    # Primitiva: esfera (skybox)
├── obj_files/              # Modelos 3D (.obj) e texturas
│   ├── aluno/
│   ├── cadeira/
│   ├── caixa_som/
│   ├── chapeu/
│   ├── grevista/
│   │   ├── tipo1/
│   │   └── tipo2/
│   ├── guarda/
│   ├── mesa/
│   ├── porta/
│   ├── professor/
│   └── skybox/
└── README.md
```# computacao-grafica-projeto2
