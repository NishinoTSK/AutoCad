# DXF Floor Plan to 3D Walkthrough Generator

Converte plantas baixas do AutoCAD (.dxf/.dwg) em cenarios 3D navegaveis, prontos para importar no **Unity** ou **Unreal Engine**.

100% gratuito e open source.

```
  Planta Baixa (.dxf)  -->  Parser  -->  Extrator  -->  Gerador 3D  -->  .glb/.obj
                                                                            |
                                                                     Unity / Unreal
                                                                      (walkthrough)
```

## Instalacao

### 1. Python

Instale o [Python 3.10+](https://www.python.org/downloads/).

### 2. Dependencias

```bash
cd AutoCad
pip install -r requirements.txt
```

### 3. (Opcional) Suporte a DWG

Para abrir arquivos `.dwg` (formato nativo do AutoCAD), instale o
[ODA File Converter](https://www.opendesign.com/guestfiles/oda_file_converter) (gratuito).

Se voce ja tem o arquivo como `.dxf`, nao precisa disso.

## Uso Rapido

### Converter planta para 3D

```bash
python main.py planta.dxf -o cenario.glb
```

### Ver layers do arquivo

```bash
python main.py planta.dxf --list-layers
```

Isso mostra os nomes das layers do seu DXF. Use essa informacao para configurar o `config.yaml`.

### Exemplos de uso

```bash
# Converter com configuracao custom
python main.py planta.dxf -o cenario.glb --config config.yaml

# Exportar como OBJ
python main.py planta.dxf -o cenario.obj -f obj

# DXF em milimetros (escalar para metros)
python main.py planta.dxf -o cenario.glb --scale 0.001

# Parede mais alta, sem teto
python main.py planta.dxf -o cenario.glb --wall-height 3.5 --no-ceiling

# Modo verbose para debug
python main.py planta.dxf -o cenario.glb -v
```

## Configuracao

Edite o arquivo `config.yaml` para mapear as layers do seu DXF:

```yaml
wall_height: 2.8          # altura das paredes (metros)
door_height: 2.1           # altura das portas
window_height: 1.2         # altura das janelas
window_sill_height: 0.9    # altura do peitoril
wall_thickness: 0.15       # espessura das paredes
scale_factor: 1.0          # fator de escala (0.001 para mm -> m)

layer_mapping:
  walls:                   # layers que contem paredes
    - "A-WALL"
    - "PAREDES"
    - "WALLS"
  doors:                   # layers que contem portas
    - "A-DOOR"
    - "PORTAS"
  windows:                 # layers que contem janelas
    - "A-GLAZ"
    - "JANELAS"
  floor:                   # layers que contem piso/perimetro
    - "A-FLOR"
    - "PISO"
```

### Como descobrir os nomes das layers?

```bash
python main.py seu_arquivo.dxf --list-layers
```

Copie os nomes relevantes para o `config.yaml`.

## Importar no Game Engine

### Unity

1. Arraste o `.glb` para `Assets/`
2. Selecione o modelo, marque **Generate Colliders** no Inspector
3. Instale o [Starter Assets - First Person](https://assetstore.unity.com/) (gratuito)
4. Arraste o prefab do controller para a cena
5. Play!

Guia completo: [docs/unity_setup.md](docs/unity_setup.md)

### Unreal Engine

1. Importe o `.glb` via Content Browser
2. Arraste para o Level
3. Use o template **First Person** (ja inclui controles)
4. Mova o Player Start para dentro do cenario
5. Play!

Guia completo: [docs/unreal_setup.md](docs/unreal_setup.md)

## Estrutura do Projeto

```
AutoCad/
  main.py                   # CLI principal
  config.yaml               # configuracao (layers, alturas, materiais)
  requirements.txt          # dependencias Python
  src/
    dxf_parser.py           # leitura de arquivos DXF/DWG
    geometry_extractor.py   # extrai paredes, portas, janelas
    model_generator.py      # gera malha 3D
    exporter.py             # exporta para glTF/OBJ/STL
    utils.py                # utilidades (config loader)
  docs/
    unity_setup.md          # guia Unity
    unreal_setup.md         # guia Unreal
```

## Formatos de Exportacao

| Formato | Extensao | Materiais/Cores | Recomendado Para     |
|---------|----------|-----------------|----------------------|
| GLB     | `.glb`   | Sim             | Unity, Unreal (best) |
| glTF    | `.gltf`  | Sim             | Web, visualizadores  |
| OBJ     | `.obj`   | Nao             | Compatibilidade      |
| STL     | `.stl`   | Nao             | Impressao 3D         |
| PLY     | `.ply`   | Nao             | Point clouds         |

## Como Funciona

1. **Parser**: Le o arquivo DXF com a biblioteca `ezdxf`, agrupa entidades por layer
2. **Extrator**: Identifica paredes (linhas/polilinhas), portas e janelas (blocos/linhas) baseado no mapeamento de layers
3. **Gerador 3D**: Extruda paredes 2D em 3D usando `trimesh`, cria aberturas para portas/janelas, adiciona piso e teto
4. **Exportador**: Salva a cena 3D em glTF/OBJ para uso em game engines

## Requisitos

- Python 3.10+
- Planta baixa em formato `.dxf` (ou `.dwg` com ODA File Converter instalado)
- Layers organizadas no DXF (paredes, portas, janelas em layers separadas)

## Limitacoes

- A qualidade depende da organizacao das layers no DXF original
- Entidades como hachuras, cotas e textos sao ignoradas
- Plantas muito complexas podem demorar mais na geracao
- Para resultados visuais avancados (texturas, mobilia), considere usar o [FloorplanToBlender3d](https://github.com/grebtsew/FloorplanToBlender3d)

## Licenca

MIT License - use, modifique e distribua livremente.
