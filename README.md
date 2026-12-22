# Jogo de Adivinhação no Kubernetes (Trabalho Prático - Unidade 2)

Reimplementação, em Kubernetes (k3d), do trabalho de Docker Compose da Unidade 1.
A aplicação (React + Flask) é baseada em [fams/guess_game](https://github.com/fams/guess_game).
Todos os objetos Kubernetes estão em [`k8s/`](k8s/) e são instalados com Helm.
As imagens já estão publicadas no Docker Hub: **não é necessário construir nada**.

## Pré-requisitos

Docker, [k3d](https://k3d.io), [kubectl](https://kubernetes.io/docs/tasks/tools/) e [Helm 3](https://helm.sh/docs/intro/install/), com acesso à internet.

## Como executar

```bash
git clone https://github.com/nicksontome/guess_game_k8s.git guess-k8s
cd guess-k8s

# 1. Criar o cluster
k3d cluster create guess

# 2. Instalar a aplicação (a primeira vez baixa as imagens)
helm install guess k8s/guess-game -n guess-game --create-namespace --wait --timeout 5m

# 3. Conferir: todos os pods devem estar "Running"
kubectl get pods -n guess-game

# 4. Acessar o frontend (deixe o comando rodando)
kubectl port-forward -n guess-game svc/frontend 8080:80
```

Abra **http://localhost:8080**.

- Para criar um jogo, acesse **Maker**, digite uma senha e guarde o *Game ID*.
- Para adivinhar, acesse **Breaker** e informe o *Game ID* e o palpite.

Se a porta 8080 estiver ocupada, use outra, por exemplo `8081:80`.

## Componentes instalados

```
Navegador ──> Service frontend ──> Pods NGINX (2) ──/──> arquivos do React
                                        │
                                        └─/api/──> Service backend ──> Pods Flask (2 a 6, HPA)
                                                                              │
                                                   Service postgres ──> StatefulSet Postgres ──> PVC
```

| Objeto | Nome | Descrição |
|---|---|---|
| Deployment | `frontend` | 2 réplicas de NGINX que servem o React e fazem proxy reverso de `/api/` |
| Service (NodePort) | `frontend` | Ponto de entrada da aplicação (porta 80, NodePort 30080) |
| ConfigMap | `frontend-nginx` | Configuração do NGINX |
| Deployment | `backend` | API Flask com gunicorn, executada como usuário não-root |
| Service (ClusterIP) | `backend` | Balanceia as requisições entre os pods da API |
| HorizontalPodAutoscaler | `backend` | De 2 a 6 réplicas, com alvo de 60% de CPU |
| StatefulSet | `postgres` | Postgres 16 |
| Service (ClusterIP) | `postgres` | Acesso interno ao banco |
| PersistentVolumeClaim | `pgdata-postgres-0` | Volume de 1 GiB com os dados do banco |
| Secret | `postgres-credentials` | Usuário, senha e nome do banco |

O `metrics-server`, necessário para o HPA, já vem instalado no k3d.

### Decisões

- **Resiliência:** *readiness* e *liveness probes* em todos os componentes; um *initContainer* faz o backend esperar o Postgres.
- **Persistência:** os dados ficam no PVC e sobrevivem à recriação do pod do banco. O backend reabre a conexão sozinho.
- **Sem réplicas fixas no backend:** quem define a quantidade é o HPA, para o `helm upgrade` não desfazer o escalonamento.

## Testando o autoscaling

O HPA leva cerca de 1 minuto após a instalação para mostrar a métrica de CPU.

```bash
# Terminal 1: acompanhar
kubectl get hpa -n guess-game --watch

# Terminal 2: gerar carga
kubectl apply -n guess-game -f k8s/load-test.yaml

# Depois de observar o aumento de réplicas, remover a carga
kubectl delete -n guess-game -f k8s/load-test.yaml
```

A redução de réplicas acontece alguns minutos depois de a carga parar.
Em máquinas com pouca memória, o cluster pode ficar lento durante o teste; basta remover a carga.

## Testando a persistência

Crie um jogo, apague o pod do banco e tente o mesmo *Game ID* depois que ele voltar:

```bash
kubectl delete pod postgres-0 -n guess-game
kubectl wait --for=condition=ready pod/postgres-0 -n guess-game --timeout=2m
```

## Configuração

Os valores ficam em [`k8s/guess-game/values.yaml`](k8s/guess-game/values.yaml) (imagens, réplicas, limites do HPA, banco).
Exemplo de atualização:

```bash
helm upgrade guess k8s/guess-game -n guess-game --set backend.autoscaling.maxReplicas=8
```

A senha do banco no `values.yaml` serve apenas para estudo.

## Acesso alternativo por NodePort

Em vez do `port-forward`, crie o cluster publicando a porta do NodePort e acesse http://localhost:30080:

```bash
k3d cluster create guess -p "30080:30080@server:0"
```

## Remover tudo

```bash
k3d cluster delete guess
```
