# Importando o Cenario 3D no Unity

## Pre-requisitos
- Unity 2021.3 LTS ou superior
- Pacote "Starter Assets - First Person" (gratuito na Asset Store)

## Passo a Passo

### 1. Importar o Modelo 3D

1. Abra seu projeto Unity
2. Na janela **Project**, navegue ate a pasta `Assets`
3. Arraste o arquivo `.glb` (ou `.obj`) gerado para dentro da pasta `Assets`
4. O Unity importara o modelo automaticamente

### 2. Configurar a Importacao

1. Selecione o arquivo importado no painel **Project**
2. No painel **Inspector**, verifique as configuracoes:
   - **Scale Factor**: ajuste se o modelo estiver muito grande ou pequeno (tente `1` ou `0.01`)
   - **Generate Colliders**: **MARQUE** esta opcao -- essencial para colisao durante o walkthrough
3. Clique em **Apply**

### 3. Adicionar ao Cenario

1. Arraste o modelo importado do painel **Project** para a **Hierarchy** ou diretamente para a **Scene View**
2. Posicione o modelo na origem (0, 0, 0) ou onde desejar

### 4. Configurar o First Person Controller

1. Va em **Window > Package Manager**
2. Procure e instale **Starter Assets - First Person** (gratuito)
3. Apos instalacao, encontre o prefab `PlayerCapsule` em `Assets/StarterAssets/FirstPersonController/`
4. Arraste o prefab para a cena e posicione-o **dentro** do cenario (acima do piso)
5. **Delete** a camera `Main Camera` padrao (o controller ja inclui sua propria camera)

### 5. Iluminacao

1. Va em **Window > Rendering > Lighting**
2. Clique em **Generate Lighting** para bake das luzes
3. Ou adicione luzes em tempo real:
   - **Directional Light**: luz solar geral
   - **Point Light**: luzes pontuais dentro dos comodos

### 6. Testar

1. Pressione **Play**
2. Use **WASD** para mover, **Mouse** para olhar, **Space** para pular
3. Ajuste a posicao inicial do player se necessario

## Dicas

- Se o modelo parecer escuro, adicione mais luzes ou ajuste a **Ambient Intensity** em Lighting Settings
- Para paredes transparentes/faltando, verifique o **Normal Direction** do mesh (pode precisar inverter normais)
- Para melhor performance com modelos grandes, use **Mesh Collider** em vez de colliders convexos
- Exporte como `.glb` para manter cores/materiais; `.obj` perde informacoes de cor

## Formato Recomendado

| Formato | Cores | Colisao | Compatibilidade |
|---------|-------|---------|-----------------|
| GLB     | Sim   | Sim     | Unity 2020+     |
| OBJ     | Nao   | Sim     | Todas versoes   |
| FBX     | Sim   | Sim     | Todas versoes   |
