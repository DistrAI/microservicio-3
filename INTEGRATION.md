# 🔗 Guía de Integración - VisionIA

Cómo integrar VisionIA con los otros microservicios de DistribuyoIA.

## Arquitectura de Integración

```
┌─────────────────┐
│   GestorAPI     │ ──→ Envía IDs de entregas y productos
│  (Java/GraphQL) │
└────────┬────────┘
         │
         ↓
┌─────────────────┐
│    VisionIA     │ ──→ Procesa imágenes y textos
│  (Python/REST)  │
└────────┬────────┘
         │
         ↓
┌─────────────────┐
│   AnaliticaIA   │ ←── Recibe métricas de satisfacción
│  (Python/REST)  │
└─────────────────┘
```

## 1. Integración con GestorAPI (Microservicio-1)

### Verificar Entrega desde GestorAPI

```python
import httpx

async def verify_delivery_from_gestor(delivery_id: str, image_data: str, expected_products: list):
    """
    Llamar a VisionIA desde GestorAPI para verificar una entrega
    """
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8002/api/v1/vision/verify-delivery",
            json={
                "delivery_id": delivery_id,
                "image_base64": image_data,
                "expected_products": expected_products
            },
            timeout=30.0
        )
        return response.json()
```

### GraphQL Mutation en GestorAPI

```graphql
mutation VerifyDeliveryWithPhoto {
  verifyDelivery(input: {
    deliveryId: "DEL123"
    photoBase64: "data:image/jpeg;base64,..."
    expectedProducts: ["Producto A", "Producto B"]
  }) {
    success
    verificationScore
    detectedProducts
    isValid
  }
}
```

### Implementación en Java (GestorAPI)

```java
@Service
public class VisionIAService {
    
    @Value("${visionia.api.url}")
    private String visioniaUrl;
    
    private final RestTemplate restTemplate;
    
    public DeliveryVerificationResponse verifyDelivery(
        String deliveryId, 
        String imageBase64, 
        List<String> expectedProducts
    ) {
        String url = visioniaUrl + "/api/v1/vision/verify-delivery";
        
        Map<String, Object> request = new HashMap<>();
        request.put("delivery_id", deliveryId);
        request.put("image_base64", imageBase64);
        request.put("expected_products", expectedProducts);
        
        ResponseEntity<DeliveryVerificationResponse> response = 
            restTemplate.postForEntity(url, request, DeliveryVerificationResponse.class);
        
        return response.getBody();
    }
}
```

## 2. Integración con AnaliticaIA (Microservicio-2)

### Enviar Métricas de Sentimiento

```python
import httpx

async def send_sentiment_to_analitica(sentiment_data: dict):
    """
    Enviar resultados de análisis de sentimiento a AnaliticaIA
    """
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/api/v1/metrics/sentiment",
            json={
                "customer_id": sentiment_data["customer_id"],
                "sentiment": sentiment_data["sentiment"],
                "confidence": sentiment_data["confidence"],
                "is_complaint": sentiment_data["is_complaint"],
                "timestamp": sentiment_data["timestamp"]
            }
        )
        return response.json()
```

### Webhook al detectar quejas

```python
# En app/api/nlp.py, después de guardar análisis

if analysis.is_complaint and analysis.urgency_level == "alta":
    # Notificar a AnaliticaIA
    await notify_analitica_complaint(analysis)
    
    # Notificar a ConectorIA (enviar alerta)
    await notify_conector_complaint(analysis)

async def notify_analitica_complaint(analysis):
    async with httpx.AsyncClient() as client:
        await client.post(
            f"{settings.analitica_api_url}/api/v1/alerts/complaint",
            json={
                "customer_id": analysis.customer_id,
                "text": analysis.text,
                "urgency": analysis.urgency_level,
                "categories": analysis.complaint_categories
            }
        )
```

## 3. Integración con ConectorIA (Microservicio-4)

### Enviar Alertas Automáticas

```python
async def send_alert_to_conector(alert_data: dict):
    """
    Enviar alerta a ConectorIA para notificación automática
    """
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8003/api/v1/automation/alert",
            json={
                "type": "complaint",
                "priority": "high",
                "customer_id": alert_data["customer_id"],
                "message": alert_data["message"],
                "channels": ["email", "whatsapp"]
            }
        )
        return response.json()
```

## 4. Integración con DashboardApp (Microservicio-5)

### Consumir API desde React/Next.js

```typescript
// lib/visionia-client.ts
import axios from 'axios';

const visioniaClient = axios.create({
  baseURL: process.env.NEXT_PUBLIC_VISIONIA_API_URL || 'http://localhost:8002',
  timeout: 30000,
});

export const visioniaApi = {
  // Verificar entrega
  verifyDelivery: async (data: {
    deliveryId: string;
    imageBase64: string;
    expectedProducts: string[];
  }) => {
    const response = await visioniaClient.post('/api/v1/vision/verify-delivery', data);
    return response.data;
  },

  // Analizar sentimiento
  analyzeSentiment: async (text: string, customerId?: string) => {
    const response = await visioniaClient.post('/api/v1/nlp/analyze-sentiment', {
      text,
      customer_id: customerId,
    });
    return response.data;
  },

  // Obtener estadísticas
  getSentimentStats: async () => {
    const response = await visioniaClient.get('/api/v1/nlp/sentiment-stats');
    return response.data;
  },

  // Obtener quejas
  getComplaints: async (limit = 50) => {
    const response = await visioniaClient.get(`/api/v1/nlp/complaints?limit=${limit}`);
    return response.data;
  },
};
```

### Componente React para Análisis de Sentimiento

```tsx
// components/sentiment-analyzer.tsx
'use client';

import { useState } from 'react';
import { visioniaApi } from '@/lib/visionia-client';

export function SentimentAnalyzer() {
  const [text, setText] = useState('');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const handleAnalyze = async () => {
    setLoading(true);
    try {
      const data = await visioniaApi.analyzeSentiment(text);
      setResult(data);
    } catch (error) {
      console.error('Error:', error);
    }
    setLoading(false);
  };

  return (
    <div className="space-y-4">
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        className="w-full p-4 border rounded-lg"
        placeholder="Escribe un texto para analizar..."
        rows={4}
      />
      
      <button
        onClick={handleAnalyze}
        disabled={loading || !text}
        className="px-6 py-2 bg-blue-600 text-white rounded-lg"
      >
        {loading ? 'Analizando...' : 'Analizar Sentimiento'}
      </button>

      {result && (
        <div className="p-4 bg-gray-50 rounded-lg">
          <h3 className="font-bold">Resultado:</h3>
          <p>Sentimiento: {result.sentiment}</p>
          <p>Confianza: {(result.confidence * 100).toFixed(1)}%</p>
          {result.is_complaint && (
            <p className="text-red-600">⚠️ Queja detectada</p>
          )}
        </div>
      )}
    </div>
  );
}
```

## 5. Integración con App Móvil (Flutter)

### Cliente HTTP en Flutter

```dart
// lib/services/visionia_service.dart
import 'dart:convert';
import 'package:http/http.dart' as http;

class VisionIAService {
  final String baseUrl = 'http://localhost:8002';

  Future<Map<String, dynamic>> verifyDelivery({
    required String deliveryId,
    required String imageBase64,
    required List<String> expectedProducts,
    double? latitude,
    double? longitude,
  }) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/v1/vision/verify-delivery'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'delivery_id': deliveryId,
        'image_base64': imageBase64,
        'expected_products': expectedProducts,
        'latitude': latitude,
        'longitude': longitude,
      }),
    );

    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw Exception('Error verificando entrega');
    }
  }

  Future<Map<String, dynamic>> scanBarcode(String imageBase64) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/v1/vision/scan-barcode'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'image_base64': imageBase64}),
    );

    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw Exception('Error escaneando código');
    }
  }
}
```

## 6. Webhooks y Eventos

### Configurar Webhooks en VisionIA

```python
# app/utils/webhooks.py
import httpx
from loguru import logger

async def trigger_webhook(event_type: str, data: dict):
    """
    Disparar webhook a servicios suscritos
    """
    webhooks = {
        "delivery_verified": [
            f"{settings.gestor_api_url}/webhooks/delivery-verified",
            f"{settings.analitica_api_url}/webhooks/delivery-verified"
        ],
        "complaint_detected": [
            f"{settings.conector_api_url}/webhooks/complaint-detected"
        ]
    }
    
    urls = webhooks.get(event_type, [])
    
    async with httpx.AsyncClient() as client:
        for url in urls:
            try:
                await client.post(url, json=data, timeout=5.0)
                logger.info(f"✅ Webhook enviado: {url}")
            except Exception as e:
                logger.error(f"❌ Error enviando webhook: {e}")
```

## Variables de Entorno

### .env de VisionIA
```env
GESTOR_API_URL=http://localhost:8080
GESTOR_API_KEY=secret-key

ANALITICA_API_URL=http://localhost:8000
ANALITICA_API_KEY=secret-key

CONECTOR_API_URL=http://localhost:8003
CONECTOR_API_KEY=secret-key
```

## Docker Compose Completo

```yaml
version: '3.8'

services:
  gestor-api:
    image: gestor-api:latest
    ports:
      - "8080:8080"
    environment:
      - VISIONIA_API_URL=http://visionia-api:8002
    networks:
      - distribuyoia

  analitica-api:
    image: analitica-api:latest
    ports:
      - "8000:8000"
    networks:
      - distribuyoia

  visionia-api:
    build: ./microservicio-3
    ports:
      - "8002:8002"
    environment:
      - GESTOR_API_URL=http://gestor-api:8080
      - ANALITICA_API_URL=http://analitica-api:8000
    networks:
      - distribuyoia

networks:
  distribuyoia:
    driver: bridge
```

## Testing de Integración

```python
# tests/test_integration.py
import pytest
import httpx

@pytest.mark.asyncio
async def test_full_flow():
    """Test de flujo completo entre microservicios"""
    
    # 1. Crear entrega en GestorAPI
    # 2. Verificar con VisionIA
    # 3. Enviar métricas a AnaliticaIA
    # 4. Verificar webhook en ConectorIA
    
    async with httpx.AsyncClient() as client:
        # Verificar entrega
        response = await client.post(
            "http://localhost:8002/api/v1/vision/verify-delivery",
            json={...}
        )
        assert response.status_code == 200
        
        # Verificar que se envió a AnaliticaIA
        # ...
```

## Seguridad

### API Keys entre servicios

```python
# app/middleware/auth.py
from fastapi import Header, HTTPException

async def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key not in VALID_API_KEYS:
        raise HTTPException(status_code=401, detail="Invalid API Key")
```

## Monitoreo y Logs

Todos los servicios deben loggear las llamadas entre microservicios:

```python
logger.info(f"📤 Llamando a {service_name}: {endpoint}")
logger.info(f"📥 Respuesta de {service_name}: {status_code}")
```
