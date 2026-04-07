# Importando o Cenario 3D no Unreal Engine

## Pre-requisitos
- Unreal Engine 5.1 ou superior
- Template **First Person** (incluido no Unreal)

## Passo a Passo

### 1. Criar Projeto

1. Abra o **Unreal Engine**
2. Crie um novo projeto usando o template **First Person**
3. Isso ja inclui um personagem com controles WASD + mouse

### 2. Importar o Modelo 3D

1. No **Content Browser**, clique com o botao direito
2. Selecione **Import to /Game/...**
3. Navegue ate o arquivo `.glb`, `.obj` ou `.fbx` gerado
4. Na janela de importacao:
   - **Import Mesh**: marcado
   - **Auto Generate Collision**: marcado
   - **Generate Lightmap UVs**: marcado
5. Clique em **Import**

### 3. Posicionar no Level

1. Arraste o **Static Mesh** importado do Content Browser para o **Viewport**
2. Posicione na origem ou onde desejar
3. Ajuste a **Scale** se necessario (tipicamente `(1, 1, 1)` ou `(100, 100, 100)` dependendo das unidades)

### 4. Configurar Colisao

1. Abra o Static Mesh com duplo-clique
2. No menu **Collision**, selecione **Auto Convex Collision** ou **Use Complex Collision As Simple**
3. **Use Complex Collision As Simple** da colisao mais precisa para paredes

### 5. Iluminacao

1. Adicione uma **Directional Light** como luz solar
2. Adicione **Point Lights** ou **Spot Lights** nos comodos
3. Adicione um **Sky Light** para iluminacao ambiente
4. Va em **Build > Build Lighting Only** para bake

### 6. Player Start

1. Mova o **Player Start** (seta na cena) para dentro do cenario
2. Posicione-o acima do piso, dentro de um comodo
3. Pressione **Play** para testar (Alt+P)

### 7. Testar

- **WASD**: mover
- **Mouse**: olhar
- **Space**: pular
- **ESC**: sair do modo play

## Importacao via glTF (Recomendado)

O Unreal Engine 5 suporta glTF nativamente via o plugin **glTF Importer**:

1. Va em **Edit > Plugins**
2. Procure e ative **glTF Importer** (se nao estiver ativo)
3. Reinicie o editor
4. Agora voce pode importar `.glb` e `.gltf` diretamente

## Dicas

- Use `.glb` para manter materiais e cores
- Para modelos grandes, considere subdividir por comodos antes de importar
- Habilite **Nanite** para meshes com muitos triangulos (UE5+)
- Se as normais parecerem invertidas, selecione o mesh e use **Flip Normals**
- Para walkthrough mais realista, adicione **Post Process Volume** com ambient occlusion e auto-exposure

## Formato Recomendado

| Formato | Cores | Nanite | Plugin Necessario |
|---------|-------|--------|-------------------|
| GLB     | Sim   | Sim    | glTF Importer     |
| OBJ     | Nao   | Sim    | Nenhum            |
| FBX     | Sim   | Sim    | Nenhum            |
