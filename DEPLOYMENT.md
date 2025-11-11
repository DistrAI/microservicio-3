# 🚀 Guía de Despliegue - VisionIA en Azure

## Despliegue en Microsoft Azure

Según la arquitectura de DistribuyoIA, VisionIA debe desplegarse en **Azure** con capacidades de GPU para Deep Learning.

## Opción 1: Azure Container Instances (ACI) con GPU

### 1. Preparar imagen Docker

```bash
# Login a Azure Container Registry
az acr login --name distribuyoia

# Build y push imagen
docker build -t distribuyoia.azurecr.io/visionia:latest .
docker push distribuyoia.azurecr.io/visionia:latest
```

### 2. Crear Container Instance con GPU

```bash
az container create \
  --resource-group distribuyoia-rg \
  --name visionia-api \
  --image distribuyoia.azurecr.io/visionia:latest \
  --cpu 4 \
  --memory 8 \
  --gpu-count 1 \
  --gpu-sku K80 \
  --ports 8002 \
  --dns-name-label visionia-api \
  --environment-variables \
    MONGODB_URL=$MONGODB_URL \
    DATABASE_NAME=visionia_db \
    PORT=8002
```

## Opción 2: Azure Kubernetes Service (AKS) - Recomendado para Producción

### 1. Crear cluster AKS con GPU nodes

```bash
az aks create \
  --resource-group distribuyoia-rg \
  --name distribuyoia-aks \
  --node-count 3 \
  --node-vm-size Standard_NC6 \
  --enable-addons monitoring \
  --generate-ssh-keys
```

### 2. Deployment Kubernetes

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: visionia-api
spec:
  replicas: 2
  selector:
    matchLabels:
      app: visionia-api
  template:
    metadata:
      labels:
        app: visionia-api
    spec:
      containers:
      - name: visionia-api
        image: distribuyoia.azurecr.io/visionia:latest
        ports:
        - containerPort: 8002
        resources:
          limits:
            nvidia.com/gpu: 1
          requests:
            memory: "8Gi"
            cpu: "2"
        env:
        - name: MONGODB_URL
          valueFrom:
            secretKeyRef:
              name: visionia-secrets
              key: mongodb-url
        - name: PORT
          value: "8002"
---
apiVersion: v1
kind: Service
metadata:
  name: visionia-service
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 8002
  selector:
    app: visionia-api
```

### 3. Aplicar configuración

```bash
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml

# Verificar pods
kubectl get pods -l app=visionia-api

# Ver logs
kubectl logs -f deployment/visionia-api
```

## Opción 3: Azure App Service con Container

```bash
az webapp create \
  --resource-group distribuyoia-rg \
  --plan visionia-plan \
  --name visionia-api \
  --deployment-container-image-name distribuyoia.azurecr.io/visionia:latest
```

## MongoDB en Azure

### Opción A: MongoDB Atlas (Recomendado)

```bash
# Connection string desde MongoDB Atlas
MONGODB_URL="mongodb+srv://user:password@cluster.mongodb.net/visionia_db?retryWrites=true&w=majority"
```

### Opción B: Azure Cosmos DB con MongoDB API

```bash
az cosmosdb create \
  --name visionia-cosmosdb \
  --resource-group distribuyoia-rg \
  --kind MongoDB \
  --default-consistency-level Session

# Obtener connection string
az cosmosdb keys list \
  --name visionia-cosmosdb \
  --resource-group distribuyoia-rg \
  --type connection-strings
```

## Azure Cognitive Services (Opcional)

### Computer Vision API

```bash
az cognitiveservices account create \
  --name visionia-vision \
  --resource-group distribuyoia-rg \
  --kind ComputerVision \
  --sku S1 \
  --location eastus

# Obtener keys
az cognitiveservices account keys list \
  --name visionia-vision \
  --resource-group distribuyoia-rg
```

### Text Analytics API (para NLP)

```bash
az cognitiveservices account create \
  --name visionia-text \
  --resource-group distribuyoia-rg \
  --kind TextAnalytics \
  --sku S \
  --location eastus
```

## Azure Storage para Imágenes

```bash
# Crear Storage Account
az storage account create \
  --name visioniastorage \
  --resource-group distribuyoia-rg \
  --location eastus \
  --sku Standard_LRS

# Crear container
az storage container create \
  --name delivery-images \
  --account-name visioniastorage

# Obtener connection string
az storage account show-connection-string \
  --name visioniastorage \
  --resource-group distribuyoia-rg
```

## Variables de Entorno en Azure

```bash
# Configurar secrets en Key Vault
az keyvault create \
  --name visionia-vault \
  --resource-group distribuyoia-rg \
  --location eastus

# Guardar secrets
az keyvault secret set \
  --vault-name visionia-vault \
  --name mongodb-url \
  --value $MONGODB_URL

az keyvault secret set \
  --vault-name visionia-vault \
  --name azure-storage-key \
  --value $STORAGE_KEY
```

## CI/CD con GitHub Actions

```yaml
# .github/workflows/deploy-azure.yml
name: Deploy VisionIA to Azure

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

env:
  REGISTRY: distribuyoia.azurecr.io
  IMAGE_NAME: visionia

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    
    steps:
    - name: Checkout code
      uses: actions/checkout@v3
    
    - name: Login to Azure
      uses: azure/login@v1
      with:
        creds: ${{ secrets.AZURE_CREDENTIALS }}
    
    - name: Login to ACR
      uses: docker/login-action@v2
      with:
        registry: ${{ env.REGISTRY }}
        username: ${{ secrets.ACR_USERNAME }}
        password: ${{ secrets.ACR_PASSWORD }}
    
    - name: Build and push Docker image
      uses: docker/build-push-action@v4
      with:
        context: ./microservicio-3
        push: true
        tags: |
          ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:latest
          ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:${{ github.sha }}
    
    - name: Deploy to AKS
      run: |
        az aks get-credentials \
          --resource-group distribuyoia-rg \
          --name distribuyoia-aks
        
        kubectl set image deployment/visionia-api \
          visionia-api=${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:${{ github.sha }}
        
        kubectl rollout status deployment/visionia-api
```

## Monitoreo con Azure Monitor

### Application Insights

```bash
az monitor app-insights component create \
  --app visionia-insights \
  --location eastus \
  --resource-group distribuyoia-rg \
  --application-type web

# Obtener instrumentation key
az monitor app-insights component show \
  --app visionia-insights \
  --resource-group distribuyoia-rg \
  --query instrumentationKey
```

### Alertas

```bash
# Alerta de CPU
az monitor metrics alert create \
  --name visionia-cpu-alert \
  --resource-group distribuyoia-rg \
  --scopes /subscriptions/.../visionia-api \
  --condition "avg Percentage CPU > 80" \
  --description "CPU usage is above 80%" \
  --evaluation-frequency 5m \
  --window-size 15m

# Alerta de memoria
az monitor metrics alert create \
  --name visionia-memory-alert \
  --resource-group distribuyoia-rg \
  --scopes /subscriptions/.../visionia-api \
  --condition "avg Memory Usage > 85" \
  --description "Memory usage is above 85%"
```

## Auto-scaling

```yaml
# k8s/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: visionia-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: visionia-api
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

## Estimación de Costos (Azure)

### Configuración Desarrollo
- **ACI Basic**: ~$30-50/mes
- **MongoDB Atlas M0 (Free)**: $0
- **Storage 10GB**: ~$0.5/mes
- **Bandwidth**: ~$5/mes

**Total**: ~$35-55/mes

### Configuración Producción
- **AKS 3 nodes NC6 (GPU)**: ~$600-800/mes
- **MongoDB Atlas M30**: ~$258/mes
- **Storage 500GB**: ~$10/mes
- **Application Insights**: ~$20/mes
- **Bandwidth**: ~$50/mes

**Total**: ~$940-1140/mes

### Optimización de Costos

1. **Azure Spot VMs**: Hasta 90% descuento en GPU
2. **Reserved Instances**: 30-60% descuento con compromiso 1-3 años
3. **Auto-scaling**: Escalar a 0 en horarios sin uso
4. **Blob Storage Cool tier**: Para imágenes antiguas
5. **Azure Hybrid Benefit**: Si tienes licencias Windows Server

## Backup y Disaster Recovery

### MongoDB Backup

```bash
# Configurar backup automático en MongoDB Atlas
# - Backups continuos cada 6 horas
# - Retención: 7 días
# - Point-in-time restore

# Backup manual
mongodump --uri=$MONGODB_URL --out=/backup/$(date +%Y%m%d)
```

### Backup de Storage

```bash
# Habilitar soft delete
az storage account blob-service-properties update \
  --account-name visioniastorage \
  --enable-delete-retention true \
  --delete-retention-days 30
```

## SSL/TLS y Dominios

### Configurar dominio custom

```bash
# Añadir dominio
az webapp config hostname add \
  --webapp-name visionia-api \
  --resource-group distribuyoia-rg \
  --hostname visionia.distribuyoia.com

# Habilitar HTTPS
az webapp update \
  --name visionia-api \
  --resource-group distribuyoia-rg \
  --https-only true
```

### Certificado SSL gratuito

```bash
# App Service Managed Certificate (gratis)
az webapp config ssl create \
  --resource-group distribuyoia-rg \
  --name visionia-api \
  --hostname visionia.distribuyoia.com
```

## Testing en Producción

```bash
# Health check
curl https://visionia.distribuyoia.com/health

# Ejecutar tests
python scripts/test_api.py

# Load testing con Azure Load Testing
az load test create \
  --name visionia-load-test \
  --resource-group distribuyoia-rg \
  --test-plan ./tests/load-test.jmx
```

## Rollback en caso de problemas

```bash
# Ver historial de deployments
kubectl rollout history deployment/visionia-api

# Rollback a versión anterior
kubectl rollout undo deployment/visionia-api

# Rollback a versión específica
kubectl rollout undo deployment/visionia-api --to-revision=2
```

## Checklist de Despliegue

- [ ] Docker image construida y pusheada
- [ ] MongoDB configurado y accesible
- [ ] Variables de entorno configuradas
- [ ] Modelos de ML descargados
- [ ] Storage configurado para imágenes
- [ ] Health checks pasando
- [ ] Monitoreo configurado
- [ ] Alertas configuradas
- [ ] Backups programados
- [ ] SSL/TLS habilitado
- [ ] Auto-scaling configurado
- [ ] Tests de integración pasando
- [ ] Documentación actualizada

## Contactos de Soporte

- **Azure Support**: Portal Azure
- **MongoDB Atlas**: support.mongodb.com
- **Documentación**: `/docs` en la API
- **Issues**: GitHub Issues

## Próximos Pasos

1. **Configurar CDN** para imágenes estáticas
2. **Implementar Redis** para cache
3. **A/B Testing** de modelos
4. **Métricas avanzadas** con Prometheus/Grafana
5. **Rate limiting** y throttling
